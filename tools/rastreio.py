# -*- coding: utf-8 -*-
"""
Rastreio diário de preços do Carvalhoz Choice (roda no GitHub Actions).

Pergunta à API oficial do Mercado Livre o preço de hoje de cada produto do site,
guarda o histórico em dados/historico-precos.json e calcula a queda REAL:
preço de hoje contra o preço normal do próprio histórico (mediana dos últimos
30 dias), não contra o preço riscado do anúncio. Não mexe no index.html.

Modos:
  --sondar    sem token: só vê se a API do ML responde daqui (servidor do GitHub)
  --teste     5 produtos, mostra tudo, não grava histórico
  --completo  todos os produtos, grava histórico e dados/precos-hoje.json

Segredos do repositório (Settings > Secrets and variables > Actions):
  ML_APP_ID, ML_SECRET_KEY e, só na primeira vez, ML_REFRESH_TOKEN.
O refresh token do ML só vale uma vez; o novo fica criptografado com a
ML_SECRET_KEY em dados/ml-token.enc (o workflow faz isso).
"""
import datetime as dt
import json
import os
import statistics
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import confere as c  # noqa: E402

DADOS = os.path.join(RAIZ, "dados")
HIST = os.path.join(DADOS, "historico-precos.json")
HOJE_ARQ = os.path.join(DADOS, "precos-hoje.json")
LINKS = os.path.join(DADOS, "links-ml.json")
TRAB = os.path.join(os.environ.get("RUNNER_TEMP") or "/tmp", "rastreio")
DIAS_GUARDADOS = 60
JANELA_NORMAL = 30      # dias usados pro preço normal
MINIMO_DIAS = 7         # antes disso não dá queda real
RELAMPAGO_HORAS = 24    # promoção que acaba em até 24h conta como relâmpago
FUSO = dt.timezone(dt.timedelta(hours=-3))

RESUMO = []


def diz(*a):
    t = " ".join(str(x) for x in a)
    print(t, flush=True)
    RESUMO.append(t)


def fechar_resumo():
    arq = os.environ.get("GITHUB_STEP_SUMMARY")
    if arq:
        with open(arq, "a", encoding="utf-8") as f:
            f.write("```\n" + "\n".join(RESUMO) + "\n```\n")


def ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def gravar_json(caminho, dado):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dado, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        f.write("\n")


# ------------------------------------------------------------ sonda
def sondar():
    """Sem token: a API responde do servidor do GitHub ou nem deixa chegar?"""
    diz("Sonda da API do Mercado Livre a partir do GitHub (sem token)")
    for caminho in ("/sites/MLB", "/items/MLB4140909173", "/products/MLB49652036",
                    "/items/MLB4140909173/sale_price?context=channel_marketplace"):
        st, j, txt = c._json_req("GET", c.API + caminho)
        diz(f"  {st} {caminho} -> {' '.join((txt or '').split())[:200]}")
    diz("Leitura: 0 = nem conectou; 403 PolicyAgent ou 401 = a API respondeu e pede o app/token.")


# ------------------------------------------------------------ token
def abrir_sessao():
    """Monta config e token pro confere.py a partir dos segredos. Tenta o token guardado, depois o da primeira vez."""
    os.makedirs(TRAB, exist_ok=True)
    c.CONFIG = os.path.join(TRAB, "config-ml.txt")
    c.TOKEN = os.path.join(TRAB, "token-ml.json")
    with open(c.CONFIG, "w", encoding="utf-8") as f:
        f.write(f"APP_ID={os.environ['ML_APP_ID']}\nSECRET_KEY={os.environ['ML_SECRET_KEY']}\n"
                f"REDIRECT_URI={os.environ.get('ML_REDIRECT_URI') or c.SITE}\n")
    candidatos = []
    guardado = os.path.join(TRAB, "refresh.txt")
    if os.path.exists(guardado):
        with open(guardado, encoding="utf-8") as f:
            candidatos.append(("guardado", f.read().strip()))
    if os.environ.get("ML_REFRESH_TOKEN"):
        candidatos.append(("da primeira vez", os.environ["ML_REFRESH_TOKEN"].strip()))
    erro = "não tem refresh token: rode o autorizar no PC e cole o ML_REFRESH_TOKEN nos segredos"
    for nome, rt in candidatos:
        if not rt:
            continue
        c._salvar_token({"access_token": "", "refresh_token": rt, "expira": 0})
        try:
            s = c.SessaoML()
            s.renovar()
            diz(f"Acesso renovado com o token {nome}.")
            return s
        except c.ProblemaML as e:
            erro = f"token {nome}: {e}"
    raise c.ProblemaML(erro)


def guardar_refresh(sessao):
    """Deixa o refresh token novo pro workflow criptografar."""
    rt = (sessao.tok or {}).get("refresh_token") if sessao else None
    if rt:
        with open(os.path.join(TRAB, "refresh-novo.txt"), "w", encoding="utf-8") as f:
            f.write(rt)


# ------------------------------------------------------------ promoção com hora pra acabar
def _quando(t):
    try:
        return dt.datetime.fromisoformat(t.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def fim_da_promocao(sessao, iid, preco):
    """Pela lista de preços do anúncio: quando acaba a promoção que está valendo agora (ou None)."""
    st, j, _ = sessao.get(f"/items/{iid}/prices")
    if st != 200 or not isinstance(j, dict):
        return None
    agora = dt.datetime.now(dt.timezone.utc)
    melhor = None
    for p in j.get("prices") or []:
        cond = p.get("conditions") or {}
        restr = cond.get("context_restrictions") or []
        if restr and "channel_marketplace" not in restr:
            continue
        ini, fim = _quando(cond.get("start_time")), _quando(cond.get("end_time"))
        if not fim or (ini and ini > agora) or fim < agora:
            continue
        if p.get("amount") and abs(float(p["amount"]) - preco) < 0.02:
            melhor = fim if not melhor or fim < melhor else melhor
    return melhor


# ------------------------------------------------------------ conta
def preco_normal(dias, hoje):
    """Mediana dos últimos 30 dias, sem hoje. None se ainda tem pouco histórico."""
    limite = (dt.date.fromisoformat(hoje) - dt.timedelta(days=JANELA_NORMAL)).isoformat()
    vals = [v for d, v in dias.items() if limite <= d < hoje]
    return (round(statistics.median(vals), 2), len(vals)) if len(vals) >= MINIMO_DIAS else (None, len(vals))


def escolher_teste(produtos):
    escolha = []

    def pega(cond):
        for p in produtos:
            if cond(p) and p not in escolha:
                escolha.append(p)
                return
    pega(lambda p: "/p/" in (p.get("src") or ""))
    pega(lambda p: "produto.mercadolivre" in (p.get("src") or ""))
    pega(lambda p: "/up/" in (p.get("src") or ""))
    pega(lambda p: not p.get("src") and p.get("url"))
    pega(lambda p: bool(p.get("prev")))
    for p in produtos:
        if len(escolha) >= 5:
            break
        if p not in escolha:
            escolha.append(p)
    return escolha


def rastrear(teste):
    inicio = time.time()
    c.COMPARAR_MERCADO = False
    produtos = c.ler_produtos(os.path.join(RAIZ, "index.html"))
    if teste:
        produtos = escolher_teste(produtos)
        c.DEBUG = []
    sessao = abrir_sessao()
    try:
        links = ler_json(LINKS, {})
        srcs = c.achar_srcs(produtos, links)
        pares, res = [], {}
        for p in produtos:
            pid = str(p.get("id"))
            if pid not in srcs:
                res[pid] = c._r("erro", "não achei a página pelo meli.la")
                continue
            a = c.alvo(*srcs[pid])
            if a[0]:
                pares.append((pid, a))
            else:
                res[pid] = c._r("erro", a[1])
        diz(f"{len(produtos)} produtos, {len(pares)} com link do ML.")
        res.update(c.ler_todos(sessao, pares))
        # promoção que tem hora pra acabar
        com_promo = [(pid, r) for pid, r in res.items() if r["estado"] == "ok" and r.get("antigo") and r.get("item")]
        for pid, r in com_promo:
            fim = fim_da_promocao(sessao, r["item"], r["preco"])
            if fim:
                r["ate"] = fim.astimezone(FUSO).isoformat(timespec="minutes")
                r["relampago"] = (fim - dt.datetime.now(dt.timezone.utc)).total_seconds() <= RELAMPAGO_HORAS * 3600
    finally:
        guardar_refresh(sessao)

    hoje = dt.datetime.now(FUSO).date().isoformat()
    hist = ler_json(HIST, {})
    itens, quedas = {}, []
    for p in produtos:
        pid = str(p.get("id"))
        r = res.get(pid) or c._r("erro", "sem resposta")
        src, item = srcs.get(pid, (None, None))
        chave = f"{src}|{item or ''}"
        h = hist.get(pid)
        if not h or h.get("k") != chave:
            h = {"k": chave, "d": {}}
        if r["estado"] == "ok":
            h["d"][hoje] = r["preco"]
        corte = (dt.date.fromisoformat(hoje) - dt.timedelta(days=DIAS_GUARDADOS)).isoformat()
        h["d"] = {d: v for d, v in h["d"].items() if d >= corte}
        hist[pid] = h
        normal, n = preco_normal(h["d"], hoje)
        e = {"estado": r["estado"], "dias": n}
        if r["estado"] == "ok":
            e.update(preco=r["preco"], riscado=r.get("antigo"))
            if normal:
                e["normal"] = normal
                e["queda"] = round((normal - r["preco"]) / normal * 100, 1)
                if e["queda"] > 0:
                    quedas.append((e["queda"], normal - r["preco"], pid, p.get("name", "")))
            if r.get("ate"):
                e["ate"] = r["ate"]
                e["relampago"] = r["relampago"]
        else:
            e["obs"] = r.get("obs", "")
        itens[pid] = e
        if src:
            links[pid] = {"src": src, **({"item": item} if item else {})}

    ok = sum(1 for e in itens.values() if e["estado"] == "ok")
    tirar = sum(1 for e in itens.values() if e["estado"] in ("esgotado", "fora"))
    falhas = [(pid, e) for pid, e in itens.items() if e["estado"] in ("erro", "bloqueado")]
    diz(f"Leu {ok}, esgotado/fora do ar {tirar}, não deu pra ler {len(falhas)}, em {time.time() - inicio:.0f}s.")
    diz("Respostas da API (código: quantas): " + ", ".join(f"{k}: {v}" for k, v in sorted(sessao.contagem.items(), key=lambda x: str(x[0]))))
    relamp = [(pid, e) for pid, e in itens.items() if e.get("relampago")]
    if relamp:
        diz(f"Promoção que acaba em até {RELAMPAGO_HORAS}h: {len(relamp)}")
        for pid, e in relamp[:20]:
            diz(f"  [{pid}] {c.reais(e['preco'])} até {e['ate']}")
    if quedas:
        diz("Maiores quedas reais (contra o preço normal do histórico):")
        for q, rs, pid, nome in sorted(quedas, reverse=True)[:15]:
            diz(f"  [{pid}] -{q:.0f}% ({c.reais(rs)} abaixo do normal) {nome[:60]}")
    elif not teste:
        diz(f"Queda real ainda não: precisa de {MINIMO_DIAS} dias de histórico.")
    for pid, e in falhas[:15]:
        diz(f"  não leu [{pid}]: {e.get('obs')}")
    if teste:
        for p in produtos:
            pid = str(p.get("id"))
            diz(f"[{pid}] {p.get('name', '')[:60]} | site {c.reais(c.num(p.get('price')))} | {json.dumps(itens[pid], ensure_ascii=False)}")
        diz("Chamadas feitas:")
        for caminho, st, txt in c.DEBUG_API:
            diz(f"  {st} {caminho} -> {' '.join((txt or '').split())[:160]}")
        return
    gravar_json(HIST, hist)
    gravar_json(LINKS, links)
    gravar_json(HOJE_ARQ, {"data": hoje, "itens": itens})


def main():
    modo = next((a[2:] for a in sys.argv[1:] if a.startswith("--")), "teste")
    try:
        if modo == "sondar" or not os.environ.get("ML_APP_ID") or not os.environ.get("ML_SECRET_KEY"):
            if modo != "sondar":
                diz("Sem ML_APP_ID/ML_SECRET_KEY nos segredos do repositório: só a sonda.")
            sondar()
        else:
            rastrear(teste=(modo != "completo"))
    except c.ProblemaML as e:
        diz("Parou: " + str(e))
        fechar_resumo()
        raise SystemExit(1)
    fechar_resumo()


if __name__ == "__main__":
    main()
