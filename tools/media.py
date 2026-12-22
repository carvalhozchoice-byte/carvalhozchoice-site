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

Uso: python tools/media.py --teste 15 | --rodada | --todos | --h90
  --rodada: um quarto do catálogo (vai girando: 6h, 11h, 17h, 22h) + candidatos da vitrine
  --h90: só o passo do menor preço em 90 dias (sem refazer as médias)

Menor preço em 90 dias (22/12): pra cada candidato a achado (preço do site 25% e R$ 30 abaixo da
média de fora), o robô abre a página do produto no Buscapé e lê o histórico de preço (o menor preço
de cada dia, ~40 dias), soma com o nosso histórico (dados/precos-historico.json, tools/historico.py)
e grava em dados/medias.json o campo h90 = {r: menor preço de referência, f: de onde veio, d: dia}.
Achado só vale se o preço do site for <= r (+1%). Sem Buscapé e com menos de 30 dias de histórico
próprio, não grava h90 (sem histórico confiável = não é achado).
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import historico  # noqa: E402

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
H90_MIN_DIAS_BUSCAPE = 20   # dias com preço no gráfico do Buscapé pra valer como histórico
H90_MIN_DIAS_PROPRIO = 30   # dias de histórico próprio pra valer sozinho
H90_JANELA = 90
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


def preco_ml(prod, hits):
    """Menor preço do MESMO produto no Mercado Livre listado pelo Buscapé/Zoom (ou None)."""
    nome, marca = prod["name"], prod.get("brand") or ""
    preco = num(prod.get("price")) or 0
    corte = 0.75 if obrigatorios(tokens(nome)) else 0.85
    ml = []
    for h in hits:
        p, lj = num(h.get("price")), norm(loja(h))
        if not p or not ("mercado livre" in lj or "mercadolivre" in lj):
            continue
        if preco and not (preco * 0.35 <= p <= preco * 3):
            continue
        if parecido(nome, h.get("name") or "", marca) >= corte:
            ml.append(p)
    return min(ml) if ml else None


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


def buscaveis(P):
    """Produtos que o robô procura no Buscapé: com marca (genérico não dá pra garantir o mesmo produto), fora Shein."""
    ign = ignorados()
    return [p for p in P if p.get("store") != "Shein" and not p.get("imp")
            and (p.get("brand") or "").strip() and str(p["id"]) not in ign and num(p.get("price"))]


def elegiveis(P):
    """Dos buscáveis, os que ganham média de fora: mercado é comparado com os mercados da região
    (não com loja online) e o Kit de Raul fica de fora. Esses só têm o preço do ML conferido."""
    return [p for p in buscaveis(P) if not p.get("raul") and p.get("area") != "mercado"]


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


def quando(dm, hm, agora):
    """'DD/MM' + 'HH:MM' (SP) -> datetime, no ano mais recente que não fica no futuro."""
    try:
        dd, mm = map(int, str(dm).split("/")[:2])
        hh, mi = (map(int, str(hm).split(":")[:2]) if hm else (0, 0))
        x = dt.datetime(agora.year, mm, dd, hh, mi, tzinfo=FUSO)
        if x > agora + dt.timedelta(days=1):
            x = x.replace(year=agora.year - 1)
        return x
    except (ValueError, TypeError):
        return None


def conferido(p, medias):
    """Última confirmação do preço do ML: a conferência (date/hora do produto) ou o ML listado no Buscapé batendo com o preço."""
    agora = dt.datetime.now(FUSO)
    c = quando(p.get("date"), p.get("hora"), agora)
    m = medias.get(str(p["id"])) or {}
    if m.get("mls") == "ok" and m.get("mld"):
        t = quando(*m["mld"].split(" ")[:2], agora)
        if t and (not c or t > c):
            c = t
    return c


def horas_desde(t, agora):
    return (agora - t).total_seconds() / 3600 if t else 1e9


def media_valendo(p, medias, hoje):
    """A média que o site vai usar: a mais nova entre a do index.html e a automática."""
    cand = [m for m in (p.get("vmed"), medias.get(str(p["id"]))) if m and m.get("v")]
    return min(cand, key=lambda m: idade(m.get("d", ""), hoje)) if cand else None


def queda(p, m):
    v, mv = num(p.get("price")), num(m["v"]) if m else None
    return (mv - v) / mv * 100 if v and mv else None


# --------------------------------------------------------------- rodada
def escolher(P, medias, modo, n_teste, hoje, agora):
    el = buscaveis(P)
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
    # e quem tem a conferência do preço perto de vencer (60h+), pra tentar confirmar pelo ML listado no Buscapé
    vitrine += [p for p in el if p not in sel and p not in vitrine and horas_desde(conferido(p, medias), agora) >= 60]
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


def marcados(P, medias, hist, hoje, agora):
    """dados/marcados.json pro Fiscal (formato descrito no DIARIO.md)."""
    def item(p, motivo, **extra):
        m = media_valendo(p, medias, hoje)
        c = conferido(p, medias)
        d = {"id": str(p["id"]), "nome": p["name"], "motivo": motivo, "site": p.get("price"),
             "media": m["v"] if m else None, "ml": (medias.get(str(p["id"])) or {}).get("ml"),
             "conferido": c.strftime("%d/%m %H:%M") if c else None}
        d.update(extra)
        return d
    mudou, acima, vencendo, sem_cob = [], [], [], []
    ontem = (hoje - dt.timedelta(days=1)).isoformat()
    for p in P:
        if p.get("store") == "Shein" or p.get("imp"):
            continue
        pid = str(p["id"])
        e = medias.get(pid) or {}
        h = hist.get(pid) or {}
        v_hoje = (h.get(hoje.isoformat()) or {}).get("v")
        antes = [x.get("v") for d, x in sorted(h.items()) if d <= ontem and x.get("v")]
        if v_hoje and antes and abs(v_hoje - antes[-1]) / antes[-1] > 0.05:
            mudou.append(item(p, f"média de fora mudou de R$ {br(antes[-1])} pra R$ {br(v_hoje)}"))
        if e.get("mls") in ("subiu", "acima"):
            mudou.append(item(p, f"no Buscapé o ML aparece a R$ {e.get('ml')} ({e.get('mld')}), o site diz R$ {p.get('price')}"
                              + ("; acima da média de fora" if e.get("mls") == "acima" else "")))
        m = media_valendo(p, medias, hoje)
        q = queda(p, m) if m and idade(m.get("d", ""), hoje) <= 7 else None
        lim = 15 if re.search(r"ra[cç][aã]o|areia", p["name"], re.I) else 3
        if q is not None and q < -lim:
            acima.append(item(p, f"{abs(q):.0f}% acima da média de fora"))
        hrs = horas_desde(conferido(p, medias), agora)
        if hrs >= 60:
            vencendo.append(item(p, "preço do ML sem confirmação há 72h ou mais: o site já tirou desconto e vitrine" if hrs >= 72
                                 else "preço do ML vence em menos de 12h (72h sem confirmação)", horas=round(hrs)))
        if not (m and idade(m.get("d", ""), hoje) <= 7) and not (e.get("ml") and e.get("mld")):
            sem_cob.append(item(p, "Buscapé não tem o mesmo produto: só a conferência no Chrome confirma"))
    vencendo.sort(key=lambda x: -x["horas"])
    sem_cob.sort(key=lambda x: x["conferido"] or "")
    gravar_json(os.path.join(DADOS, "marcados.json"), {
        "gerado": agora.strftime("%d/%m %H:%M"), "mudou": mudou, "acima": acima,
        "vencendo": vencendo, "sem_cobertura": sem_cob})
    return len(mudou), len(acima), len(vencendo), len(sem_cob)


# --------------------------------------------------------------- menor preço em 90 dias
def nota(p):
    m = re.search(r"nota (\d),(\d)", p.get("desc") or "")
    return float(f"{m.group(1)}.{m.group(2)}") if m else None


def candidato(p, medias, hoje):
    """Passa na régua de preço (25% e R$ 30 abaixo da média de fora de até 7 dias; régua do Ryan 22/12, sempre tentando 30%)?"""
    m = media_valendo(p, medias, hoje)
    if not m or idade(m.get("d", ""), hoje) > 7:
        return False
    v, mv = num(p.get("price")), num(m["v"])
    return bool(v and mv and mv - v >= 30 and (mv - v) / mv >= 0.25)


def historico_buscape(fonte, url, hoje):
    """Página do produto no Buscapé/Zoom -> (menor preço da janela, dias com preço) ou (None, 0)."""
    base = dict(FONTES)[fonte].split("/search")[0]
    st, pg = baixar(url if url.startswith("http") else base + url)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', pg or "", re.S)
    if st != 200 or not m:
        return None, 0
    try:
        ph = json.loads(m.group(1))["props"]["initialReduxState"]["priceHistory"]["priceHistory"]
    except (KeyError, TypeError, ValueError):
        return None, 0
    ini = (hoje - dt.timedelta(days=H90_JANELA)).isoformat()
    vals = {}
    for v in (ph or {}).values():
        for d in (v or {}).get("days") or []:
            x = num(d.get("price"))
            if x and ini <= str(d.get("date")) <= hoje.isoformat():
                vals[d["date"]] = min(x, vals.get(d["date"], x))
    return (min(vals.values()), len(vals)) if vals else (None, 0)


UNID_ML = re.compile(r"^\d+(gb|tb|ml|l|kg|g|mm|cm|pol|mah|btu)$")


def parecido_card(nosso, outro, marca=""):
    """Card de produto do Buscapé tem nome curto: voltagem/potência não entram; código de modelo
    (letra + número, ex.: bfr50, a158wa, 2115ucj) e capacidade (128gb, 100ml) têm que bater."""
    a, b = tokens(nosso), set(tokens(outro))
    if not a or not b or (marca and not set(tokens(marca)) <= b):
        return 0.0
    sa = set(a)
    extra = ((b - sa) & VARIANTE) - GENERO
    if "sem" in b:
        extra.discard("oleo")                           # "sem óleo" da air fryer não é variante
    if extra:
        return 0.0
    conc_a, conc_b = sa & CONCENTRACAO, b & CONCENTRACAO
    if conc_a and conc_b and not conc_a & conc_b:
        return 0.0
    exig = set()
    for w in obrigatorios(tokens(re.sub(CONTAGEM, " ", norm(nosso)))):
        if re.fullmatch(r"\d+(v|w|hz|lumens)", w) or re.fullmatch(r"\d{1,5}", w):
            continue                                    # voltagem, potência, número solto
        u = UNID_ML.match(w)
        if u and not any(re.fullmatch(r"\d+" + u.group(1), x) for x in b):
            continue                                    # card não fala da capacidade: não exige
        exig.add(w)
    if not exig or not exig <= b:
        return 0.0 if exig else parecido(nosso, outro, marca)
    palavras = [w for w in a if not re.search(r"\d", w)][:10]
    return sum(1 for w in palavras if w in b) / len(palavras) if palavras else 1.0


def produto_buscape(p, hits):
    """O card de PRODUTO (não oferta solta) do mesmo item na busca -> (url ou None, nomes vistos)."""
    nome, marca = p["name"], p.get("brand") or ""
    melhor, vistos = None, []
    for h in hits or []:
        if h.get("type") != "product" or not h.get("url"):
            continue
        vistos.append(h.get("name") or "")
        s = parecido_card(nome, h.get("name") or "", marca)
        if s >= 0.5 and (not melhor or s > melhor[0]):
            melhor = (s, h["url"])
    return (melhor[1] if melhor else None), vistos[:3]


def passo_h90(P, medias, hoje, agora, cache_hits, teste=False):
    """Grava medias[id]['h90'] pros candidatos a achado (ver o topo do arquivo)."""
    try:
        with open(historico.ARQ, encoding="utf-8") as f:
            proprio = json.load(f).get("itens", {})
    except (OSError, ValueError):
        proprio = {}
    cont = {"cand": 0, "buscape": 0, "ok": 0, "passa": 0}
    for p in elegiveis(P):
        pid = str(p["id"])
        e = medias.get(pid) or {}
        velho = e.get("h90") and idade(e["h90"].get("d", ""), hoje) > 2
        if not candidato(p, medias, hoje):
            if velho:
                e.pop("h90", None)
            continue
        cont["cand"] += 1
        e = medias.setdefault(pid, {})
        h = e.get("h90") or {}
        b, bn = (num(h.get("b")), h.get("bn", 0)) if h.get("bd") == f"{hoje:%d/%m}" and h.get("b") else (None, -1)
        if bn == -1:   # ainda não leu o gráfico hoje
            b, bn = None, 0
            fonte, hits = cache_hits.get(pid) or buscar(consulta(p["name"]))
            if fonte:
                url, vistos = produto_buscape(p, hits)
                if not url:
                    resumo(f"  h90 [{pid}] sem card igual no {fonte}: {' | '.join(v[:60] for v in vistos) or 'nenhum card'}")
                if url:
                    b, bn = historico_buscape(fonte, url, hoje)
                    time.sleep(random.uniform(*PAUSA))
            h = {"bd": f"{hoje:%d/%m}", "bn": bn}
            if b:
                h["b"] = br(b)
        if b and bn < H90_MIN_DIAS_BUSCAPE:
            b = None
        if b:
            cont["buscape"] += 1
        own, span = historico.referencia(proprio, p, hoje, H90_JANELA)
        refs, desc = [], []
        if b:
            refs.append(b)
            desc.append(f"Buscapé {bn} dias (menor R$ {br(b)})")
        if own:
            refs.append(own)
            desc.append(f"nosso histórico {span} dias (menor R$ {br(own)})")
        confiavel = bool(b) or (own and span >= H90_MIN_DIAS_PROPRIO)
        for c in ("r", "f", "d"):
            h.pop(c, None)
        if confiavel:
            cont["ok"] += 1
            r = min(refs)
            h.update(r=br(r), f=" + ".join(desc), d=f"{hoje:%d/%m}")
            if num(p.get("price")) <= r * 1.01:
                cont["passa"] += 1
        e["h90"] = h
        if teste:
            resumo(f"  h90 [{pid}] {p['name'][:60]} | site R$ {p['price']} | {h}")
    return cont


def resumo(txt):
    print(txt, flush=True)
    arq = os.environ.get("GITHUB_STEP_SUMMARY")
    if arq:
        with open(arq, "a", encoding="utf-8") as f:
            f.write(txt + "\n")


def main():
    modo = ("teste" if "--teste" in sys.argv else "todos" if "--todos" in sys.argv
            else "h90" if "--h90" in sys.argv else "rodada")
    n_teste = int(sys.argv[sys.argv.index("--teste") + 1]) if modo == "teste" and len(sys.argv) > sys.argv.index("--teste") + 1 else 15
    agora = dt.datetime.now(FUSO)
    hoje = agora.date()
    P = ler_produtos()
    medias = ler_json(MEDIAS, {})
    busc = {str(p["id"]) for p in buscaveis(P)}
    com_media = {str(p["id"]) for p in elegiveis(P)}
    medias = {k: v for k, v in medias.items() if k in busc}   # produto que saiu do site perde tudo
    for k, e in medias.items():
        if k not in com_media:                                  # mercado / Kit de Raul: só o preço do ML
            for c in ("v", "d", "f"):
                e.pop(c, None)
    hist = ler_json(HIST, {})
    hist = {k: {d: (x if isinstance(x, dict) else {"v": x}) for d, x in h.items()} for k, h in hist.items()}
    alvo = [] if modo == "h90" else escolher(P, medias, modo, n_teste, hoje, agora)
    cache_hits = {}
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
        pid = str(p["id"])
        cache_hits[pid] = (fonte, hits)
        vmed, usadas = media_de(p, hits) if pid in com_media else (None, [])
        e = medias.setdefault(pid, {})
        dia = hist.setdefault(pid, {}).setdefault(hoje.isoformat(), {})
        if vmed:
            e.update(v=vmed["v"], d=f"{hoje:%d/%m}", f=f"{fonte}, " + vmed["f"])
            dia["v"] = num(vmed["v"])
        else:
            sem_par += 1
            for c in ("v", "d", "f"):   # não achou mais o mesmo produto: a média automática antiga sai
                e.pop(c, None)
        ml = preco_ml(p, hits)
        if ml:
            site = num(p.get("price"))
            mv = num(e["v"]) if e.get("v") else None
            e.update(ml=br(ml), mld=f"{agora:%d/%m %H:%M}",
                     mls="acima" if mv and ml > mv * 1.03 else "subiu" if ml > site * 1.05 else "ok")
            dia["ml"] = ml
        if not e:
            medias.pop(pid, None)
        if modo == "teste":
            resumo(f"\n[{pid}] {p['name'][:80]} | site R$ {p['price']} | manual {(p.get('vmed') or {}).get('v', '-')} | busca '{q}' ({fonte}, {len(hits)} resultados)")
            resumo(f"  média automática: {vmed['v'] + ' (' + vmed['f'] + ')' if vmed else 'sem par igual'}"
                   f" | ML no Buscapé: {('R$ ' + e['ml'] + ' -> ' + e['mls']) if ml else 'não achou'}")
            for u in usadas[:6]:
                resumo(f"    R$ {br(u[0])} | {u[1]} | {u[2][:70]} | {u[3]}")
        time.sleep(random.uniform(*PAUSA))
    if not bloqueado:
        h = passo_h90(P, medias, hoje, agora, cache_hits, modo == "teste")
        resumo(f"Menor preço em 90 dias: {h['cand']} candidatos (25% e R$ 30 abaixo da média de fora), "
               f"{h['buscape']} com gráfico do Buscapé, {h['ok']} com histórico confiável, {h['passa']} no menor preço (passam).")
    corte = (hoje - dt.timedelta(days=60)).isoformat()
    hist = {k: {d: v for d, v in h.items() if d >= corte and v} for k, h in hist.items()}
    na, nb = relatorio(P, medias, hoje, agora, feitos, sem_par, bloqueado)
    mm = marcados(P, medias, hist, hoje, agora)
    resumo(f"Marcados: {mm[0]} mudaram, {mm[1]} acima da média, {mm[2]} com conferência vencendo/vencida, {mm[3]} sem cobertura do comparador.")
    resumo(f"\n{feitos} buscados, {feitos - sem_par} com média, {sem_par} sem par igual, em {time.time() - inicio:.0f}s."
           f" Relatório: {na} acima da média, {nb} candidatos à vitrine.")
    if modo == "h90":
        gravar_json(MEDIAS, medias)
    elif modo != "teste":
        gravar_json(MEDIAS, medias)
        gravar_json(HIST, hist)
    else:
        print(open(RELAT, encoding="utf-8").read()[:3000])
    if bloqueado:
        resumo("Buscapé e Zoom bloquearam os servidores do GitHub nesta rodada.")
        sys.exit(2)


if __name__ == "__main__":
    main()
