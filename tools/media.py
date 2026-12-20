# -*- coding: utf-8 -*-
"""
Média de outras lojas, no automático (roda no GitHub Actions).

Pra cada produto do site (fora Shein e Kit de Raul) busca o mesmo produto no
Buscapé (Zoom se o Buscapé bloquear) e grava a média das outras lojas em
dados/medias.json, com histórico em dados/medias-historico.json e um relatório
em dados/relatorio-medias.md. O site lê dados/medias.json (via functions/_middleware.js).
Não tira nem muda produto nenhum no index.html.

Mesmo produto = as palavras do nome batem (60% ou mais) e modelo, tamanho,
quantidade e voltagem são iguais. Mercado Livre, Shopee e afins não contam.
Precisa de 3 ofertas iguais ou mais; senão, não grava média (fica sem).

Uso: python tools/media.py --teste 15 | --rodada | --todos
  --rodada: um quarto do catálogo (vai girando: 6h, 11h, 17h, 22h) + candidatos da vitrine
"""
import datetime as dt
import gzip
import json
import os
import random
import re
import statistics
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DADOS = os.path.join(RAIZ, "dados")
MEDIAS = os.path.join(DADOS, "medias.json")
HIST = os.path.join(DADOS, "medias-historico.json")
RELAT = os.path.join(DADOS, "relatorio-medias.md")
IGNORAR = os.path.join(RAIZ, "tools", "media-ignorar.txt")
FUSO = dt.timezone(dt.timedelta(hours=-3))
FONTES = [("Buscapé", "https://www.buscape.com.br/search?q={}"), ("Zoom", "https://www.zoom.com.br/search?q={}")]
MIN_OFERTAS = 3
PAUSA = (1.2, 2.5)            # segundos entre buscas, pra não pesar no Buscapé
LOJAS_IGNORADAS = ("mercado livre", "mercadolivre", "shopee", "aliexpress", "shein", "temu", "olx", "enjoei", "wish")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
CAB = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
       "Accept-Language": "pt-BR,pt;q=0.9", "Accept-Encoding": "gzip, deflate"}

# --------------------------------------------------------------- texto
STOP = set("""de da do das dos e com para pra em no na nos nas o a os as um uma
original novo nova lancamento promocao oferta envio imediato frete gratis cor
tamanho tam un unidade unidades pecas peca""".split())
# palavra que muda o produto: se a oferta tem e o nosso não, não é o mesmo
VARIANTE = set("""elixir intense extreme night nuit_out woman women feminino feminina masculino masculina
infantil kids kid junior juvenil baby bebe light lite mini pro max plus ultra refil refill
combo kit woman women femme her body splash desodorante creme locao oleo serum sabonete
capa case pelicula carregador cabo suporte replica similar usado recondicionado vitrine""".split())
CONCENTRACAO = {"edp", "edt", "parfum", "extrait", "cologne", "colonia"}
GENERO = {"masculino", "masculina", "feminino", "feminina", "infantil", "kids", "kid", "junior", "juvenil", "baby", "bebe"}
UNID = r"(gb|tb|ml|l|w|kg|g|mm|cm|m|pol|v|mah|hz|btu|lumens)"


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"eau\s+de\s+parfum", "edp", t)
    t = re.sub(r"eau\s+de\s+toilette", "edt", t)
    t = re.sub(r"eau\s+de\s+cologne", "cologne", t)
    t = re.sub(r"\biii\b", "3", t)
    t = re.sub(r"\bii\b", "2", t)
    t = re.sub(r"(?<=[a-z]{3} )i\b", "1", t)
    t = re.sub(r"(\d)[.,](\d)", r"\1\2", t)
    t = re.sub(r"[^a-z0-9&]+", " ", t)
    t = re.sub(r"\b(\d+)\s+" + UNID + r"\b", r"\1\2", t)
    return t.strip()


def tokens(t):
    return [w for w in norm(t).split() if w not in STOP and (len(w) > 1 or w.isdigit())]


def obrigatorios(toks):
    """modelo, capacidade, voltagem, quantidade: tem que bater."""
    return {w for w in toks
            if (re.search(r"\d", w) and re.search(r"[a-z]", w) and len(w) >= 2)
            or re.fullmatch(r"\d{1,5}", w)}


CONTAGEM = r"\b\d+\s*(pecas|peca|pcs)\b"


def parecido(nosso, outro, marca=""):
    a, b = tokens(nosso), set(tokens(outro))
    exig = obrigatorios(tokens(re.sub(CONTAGEM, " ", norm(nosso))))
    if not a or not b or not exig <= b:
        return 0.0
    if marca and not set(tokens(marca)) <= b:
        return 0.0
    sa = set(a)
    extra = (b - sa) & VARIANTE
    if extra - GENERO:
        return 0.0
    conc_a, conc_b = sa & CONCENTRACAO, b & CONCENTRACAO
    if conc_a and conc_b and not conc_a & conc_b:
        return 0.0
    if extra & GENERO and (sa & GENERO or extra & {"infantil", "kids", "kid", "junior", "juvenil", "baby", "bebe"}):
        return 0.0
    palavras = [w for w in a if not w.isdigit()][:10]
    return sum(1 for w in palavras if w in b) / len(palavras) if palavras else 0.0


def consulta(nome):
    return " ".join(tokens(nome.split(",")[0] if len(tokens(nome.split(",")[0])) >= 3 else nome)[:8])


def num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v).strip().replace("R$", "").replace(" ", "").replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def br(v):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


# --------------------------------------------------------------- rede
_bloqueios = {}


def baixar(url):
    req = urllib.request.Request(url, headers=CAB)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            d = r.read()
            e = (r.headers.get("Content-Encoding") or "").lower()
            if e == "gzip":
                d = gzip.decompress(d)
            elif e == "deflate":
                d = zlib.decompress(d)
            return r.status, d.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)


def buscar(q):
    """-> (fonte, hits) ou (None, motivo)"""
    for fonte, base in FONTES:
        if _bloqueios.get(fonte, 0) >= 6:
            continue
        st, pg = baixar(base.format(urllib.parse.quote(q)))
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', pg or "", re.S)
        if st == 200 and m:
            _bloqueios[fonte] = 0
            try:
                hits = json.loads(m.group(1))["props"]["initialReduxState"]["hits"]["hits"]
            except (KeyError, TypeError, ValueError):
                hits = []
            return fonte, hits
        _bloqueios[fonte] = _bloqueios.get(fonte, 0) + 1
    return None, "bloqueado" if all(_bloqueios.get(f, 0) >= 6 for f, _ in FONTES) else "não respondeu"


def loja(h):
    return (h.get("merchantName") or (h.get("bestOffer") or {}).get("merchantName")
            or ", ".join(m.get("name", "") for m in h.get("merchants") or []) or "?")


def media_de(prod, hits):
    """-> (vmed dict, ofertas usadas) ou (None, motivo)"""
    nome = prod["name"]
    preco = num(prod.get("price")) or 0
    marca = prod.get("brand") or ""
    corte = 0.75 if obrigatorios(tokens(nome)) else 0.85
    usadas = []
    for h in hits:
        p = num(h.get("price"))
        n = h.get("name") or ""
        lj = loja(h)
        if not p or h.get("marketplace") or any(x in norm(lj) for x in LOJAS_IGNORADAS):
            continue   # vendedor de marketplace (preço de terceiro, costuma inflar) não conta
        if preco and not (preco * 0.35 <= p <= preco * 3):
            continue
        s = parecido(nome, n, marca)
        if s >= corte:
            usadas.append((p, lj, n, round(s, 2)))
    if len(usadas) >= MIN_OFERTAS:   # tira oferta muito fora da curva (kit, outro tamanho que escapou)
        med = statistics.median(u[0] for u in usadas)
        usadas = [u for u in usadas if med * 0.55 <= u[0] <= med * 1.8]
    if len(usadas) < MIN_OFERTAS:
        return None, usadas
    if len({norm(u[1]) for u in usadas}) < 2:   # uma loja só (ou importado da Amazon) não é média de mercado
        return None, usadas
    vals = sorted(u[0] for u in usadas)
    if vals[-1] > vals[0] * 2.5:    # preços espalhados demais: provavelmente produtos diferentes
        return None, usadas
    # referência conservadora: 30% das ofertas iguais custam isso ou menos (evita média puxada por loja cara)
    k = (len(vals) - 1) * 0.3
    v = vals[int(k)] + (vals[min(int(k) + 1, len(vals) - 1)] - vals[int(k)]) * (k - int(k))
    return {"v": br(round(v, 2)), "f": f"auto: {len(vals)} ofertas iguais entre R$ {br(vals[0])} e R$ {br(vals[-1])}"}, usadas


# --------------------------------------------------------------- dados
def ler_produtos():
    s = open(os.path.join(RAIZ, "index.html"), encoding="utf-8").read()
    return json.loads(re.search(r"^const P=(\[.*\]);$", s, re.M).group(1))


def ler_json(c, padrao):
    try:
        with open(c, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def gravar_json(c, d):
    os.makedirs(os.path.dirname(c), exist_ok=True)
    with open(c, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        f.write("\n")


def ignorados():
    try:
        return {l.split("#")[0].strip() for l in open(IGNORAR, encoding="utf-8") if l.split("#")[0].strip()}
    except OSError:
        return set()


def elegiveis(P):
    ign = ignorados()
    # sem marca (genérico) não dá pra garantir o mesmo produto; mercado é comparado com os mercados da região, não com loja online
    return [p for p in P if p.get("store") != "Shein" and not p.get("raul") and not p.get("imp")
            and (p.get("brand") or "").strip() and p.get("area") != "mercado"
            and str(p["id"]) not in ign and num(p.get("price"))]


def idade(d, hoje):
    """'DD/MM' -> dias atrás (ano mais recente que não fica no futuro)."""
    try:
        dd, mm = map(int, d.split("/")[:2])
        x = dt.date(hoje.year, mm, dd)
        if x > hoje + dt.timedelta(days=1):
            x = dt.date(hoje.year - 1, mm, dd)
        return (hoje - x).days
    except (ValueError, AttributeError):
        return 999


def media_valendo(p, medias, hoje):
    """A média que o site vai usar: a mais nova entre a do index.html e a automática."""
    cand = [m for m in (p.get("vmed"), medias.get(str(p["id"]))) if m and m.get("v")]
    return min(cand, key=lambda m: idade(m.get("d", ""), hoje)) if cand else None


def queda(p, m):
    v, mv = num(p.get("price")), num(m["v"]) if m else None
    return (mv - v) / mv * 100 if v and mv else None


# --------------------------------------------------------------- rodada
def escolher(P, medias, modo, n_teste, hoje, agora):
    el = elegiveis(P)
    if modo == "teste" and "--ids" in sys.argv:
        ids = sys.argv[sys.argv.index("--ids") + 1].split(",")
        return [p for p in P if str(p["id"]) in ids]
    if modo == "teste":
        random.seed(hoje.isoformat())
        com_vmed = [p for p in el if p.get("vmed")][:n_teste // 3]
        resto = random.sample([p for p in el if p not in com_vmed], max(0, n_teste - len(com_vmed)))
        return com_vmed + resto
    if modo == "todos":
        return el
    parte = {6: 0, 11: 1, 17: 2, 22: 3}.get(agora.hour, agora.hour // 6 % 4)
    el.sort(key=lambda p: int(re.sub(r"\D", "", str(p["id"])) or 0))
    sel = [p for i, p in enumerate(el) if i % 4 == parte]
    vitrine = [p for p in el if p not in sel and (queda(p, media_valendo(p, medias, hoje)) or 0) >= 20]
    return sel + vitrine


def relatorio(P, medias, hoje, agora, feitos, sem_par, bloqueado):
    linhas = [f"# Média de outras lojas, {agora:%d/%m %H:%M}", "",
              f"Nesta rodada: {feitos} buscados, {sem_par} sem par igual (ficam sem média automática)."
              + (" Buscapé/Zoom bloquearam no meio, parei." if bloqueado else ""), "",
              "Média = a mais nova entre a do site (conferida à mão) e a automática. Só conta média de até 7 dias.", ""]
    acima, abaixo = [], []
    for p in elegiveis(P):
        m = media_valendo(p, medias, hoje)
        if not m or idade(m.get("d", ""), hoje) > 7:
            continue
        q = queda(p, m)
        lim = 15 if re.search(r"ra[cç][aã]o|areia", p["name"], re.I) else 3
        nome = p["name"][:70]
        if q is not None and q < -lim:
            acima.append((q, f"- [{p['id']}] {nome}: site R$ {p['price']}, média R$ {m['v']} ({m.get('f', '')}, {m.get('d')}), {abs(q):.0f}% acima"))
        elif q is not None and 25 <= q <= 60 and num(m["v"]) - num(p["price"]) >= 20:
            abaixo.append((q, f"- [{p['id']}] {nome}: site R$ {p['price']}, média R$ {m['v']} ({m.get('d')}), {q:.0f}% abaixo"))
    linhas += [f"## Acima da média, pra sair ({len(acima)})", "Ração e areia: só acima de 15%. Ninguém tira sozinho: confere e decide.", ""]
    linhas += [l for _, l in sorted(acima)] or ["Nenhum."]
    linhas += ["", f"## Bem abaixo da média, candidatos à vitrine ({len(abaixo)})", "25% a 60% abaixo e pelo menos R$ 20.", ""]
    linhas += [l for _, l in sorted(abaixo, reverse=True)] or ["Nenhum."]
    os.makedirs(DADOS, exist_ok=True)
    with open(RELAT, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    return len(acima), len(abaixo)


def resumo(txt):
    print(txt, flush=True)
    arq = os.environ.get("GITHUB_STEP_SUMMARY")
    if arq:
        with open(arq, "a", encoding="utf-8") as f:
            f.write(txt + "\n")


def main():
    modo = "teste" if "--teste" in sys.argv else "todos" if "--todos" in sys.argv else "rodada"
    n_teste = int(sys.argv[sys.argv.index("--teste") + 1]) if modo == "teste" and len(sys.argv) > sys.argv.index("--teste") + 1 else 15
    agora = dt.datetime.now(FUSO)
    hoje = agora.date()
    P = ler_produtos()
    medias = ler_json(MEDIAS, {})
    ok_ids = {str(p["id"]) for p in elegiveis(P)}
    medias = {k: v for k, v in medias.items() if k in ok_ids}   # produto que saiu ou deixou de entrar perde a média automática
    hist = ler_json(HIST, {})
    alvo = escolher(P, medias, modo, n_teste, hoje, agora)
    resumo(f"Modo {modo}: {len(alvo)} produtos")
    feitos = sem_par = 0
    bloqueado = False
    inicio = time.time()
    for i, p in enumerate(alvo):
        q = consulta(p["name"])
        fonte, hits = buscar(q)
        if fonte is None:
            bloqueado = hits == "bloqueado"
            resumo(f"[{p['id']}] busca falhou ({hits})")
            if bloqueado:
                break
            continue
        feitos += 1
        vmed, usadas = media_de(p, hits)
        pid = str(p["id"])
        if vmed:
            vmed["d"] = f"{hoje:%d/%m}"
            vmed["f"] = f"{fonte}, " + vmed["f"]
            medias[pid] = vmed
            hist.setdefault(pid, {})[hoje.isoformat()] = num(vmed["v"])
        else:
            sem_par += 1
        if modo == "teste":
            resumo(f"\n[{pid}] {p['name'][:80]} | site R$ {p['price']} | manual {(p.get('vmed') or {}).get('v', '-')} | busca '{q}' ({fonte}, {len(hits)} resultados)")
            resumo(f"  média automática: {vmed['v'] + ' (' + vmed['f'] + ')' if vmed else 'sem par igual'}")
            for u in usadas[:6]:
                resumo(f"    R$ {br(u[0])} | {u[1]} | {u[2][:70]} | {u[3]}")
        time.sleep(random.uniform(*PAUSA))
    corte = (hoje - dt.timedelta(days=60)).isoformat()
    hist = {k: {d: v for d, v in h.items() if d >= corte} for k, h in hist.items()}
    na, nb = relatorio(P, medias, hoje, agora, feitos, sem_par, bloqueado)
    resumo(f"\n{feitos} buscados, {feitos - sem_par} com média, {sem_par} sem par igual, em {time.time() - inicio:.0f}s."
           f" Relatório: {na} acima da média, {nb} candidatos à vitrine.")
    if modo != "teste":
        gravar_json(MEDIAS, medias)
        gravar_json(HIST, hist)
    else:
        print(open(RELAT, encoding="utf-8").read()[:3000])
    if bloqueado:
        resumo("Buscapé e Zoom bloquearam os servidores do GitHub nesta rodada.")
        sys.exit(2)


if __name__ == "__main__":
    main()
