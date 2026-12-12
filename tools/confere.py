# -*- coding: utf-8 -*-
"""
Conferência de preços do Carvalhoz Choice.

Lê os produtos do index.html do site, pergunta preço atual, preço antigo e
estoque de cada um à API oficial do Mercado Livre (grátis, com o app que você
cria uma vez), compara com Zoom/Buscapé e gera relatorio.html só com o que mudou.

Precisa só do Python 3. Na primeira vez: preencha config-ml.txt e rode autorizar.bat.

Uso: dois cliques em confere.bat
     (ou: py confere.py [--teste | --autorizar | --github | --agendado] [index.html ou endereço do site])
"""
import concurrent.futures as cf
import datetime as dt
import gzip
import html
import http.cookiejar
import json
import os
import random
import re
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zlib

# ---------------------------------------------------------------- ajustes
SITE = "https://carvalhozchoice.pages.dev/"  # site no ar (usado se não tiver index.html junto desta pasta)
SIMULTANEOS = 6      # perguntas à API do ML ao mesmo tempo
DESCONTO_MINIMO = 8  # % abaixo disso conta como "sem desconto"
TEMPO_LIMITE = 20    # segundos por pergunta

# comparação com outras lojas (preço de mercado)
COMPARAR_MERCADO = True    # False desliga
COMPARAR_A_PARTIR_DE = 50  # só compara produto de R$ 50 pra cima
DIFERENCA_MINIMA = 3       # % mais barato em outra loja pra entrar no relatório
SIMULTANEOS_MERCADO = 3    # buscas ao mesmo tempo nos comparadores
FONTES_MERCADO = [         # usa a primeira que responder; a segunda só se a primeira bloquear
    ("Zoom", "https://www.zoom.com.br/search?q={q}"),
    ("Buscapé", "https://www.buscape.com.br/search?q={q}"),
]
LOJAS_CONHECIDAS = [
    "amazon", "magazine luiza", "magalu", "casas bahia", "ponto frio", "pontofrio", "extra",
    "americanas", "submarino", "shoptime", "carrefour", "fast shop", "fastshop", "kabum",
    "pichau", "terabyte", "leroy merlin", "madeiramadeira", "madeira madeira", "mobly",
    "tok stok", "tok&stok", "etna", "havan", "colombo", "webcontinental", "girafa",
    "netshoes", "centauro", "nike", "adidas", "puma", "dafiti", "zattini", "renner",
    "riachuelo", "c&a", "cea", "zara", "boticario", "natura", "epoca cosmeticos",
    "beleza na web", "sephora", "drogasil", "droga raia", "drogaria sao paulo", "pague menos",
    "panvel", "petz", "cobasi", "petlove", "livraria leitura", "saraiva", "estante virtual",
    "samsung", "apple", "motorola", "xiaomi", "dell", "lenovo", "positivo", "multilaser",
    "brastemp", "consul", "electrolux", "philco", "mondial", "britania", "polishop",
    "arno", "oster", "wap", "vivara", "pandora", "lojas cem", "lojas becker", "atacadao",
    "assai", "pao de acucar", "telhanorte", "c&c", "obramax", "decathlon", "kalunga",
]
LOJAS_IGNORADAS = ["mercado livre", "mercadolivre", "shopee", "aliexpress", "shein", "temu",
                   "olx", "enjoei", "wish"]
# ------------------------------------------------------------------------

PASTA = os.path.dirname(os.path.abspath(__file__))
ESTADO = os.path.join(PASTA, "ultima-conferencia.json")
RELATORIO = os.path.join(PASTA, "relatorio.html")
PRO_CLAUDE = os.path.join(PASTA, "pro-claude.txt")
DIAGNOSTICO = os.path.join(PASTA, "diagnostico.txt")
CONFIG = os.path.join(PASTA, "config-ml.txt")
TOKEN = os.path.join(PASTA, "token-ml.json")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
CABECALHO = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9",
    "Accept-Encoding": "gzip, deflate",
}

_jar = http.cookiejar.CookieJar()
_abridor = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(_jar))
_trava_print = threading.Lock()
_sem_mercado = threading.Semaphore(SIMULTANEOS_MERCADO)
_trava_fonte = threading.Lock()
_fonte_bloqueios = {}      # nome -> bloqueios seguidos
_fonte_desligada = set()
_fonte_contagem = {}       # nome -> [respondeu, bloqueou]
DEBUG = None               # modo teste guarda o passo a passo aqui


# ------------------------------------------------------------ utilidades
def num(txt):
    """'1.234,56' ou '436' -> 1234.56 / 436.0 ; vazio -> None"""
    if txt is None:
        return None
    t = str(txt).strip().replace("R$", "").replace(" ", "")
    if not t:
        return None
    t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def reais(v):
    if v is None:
        return "—"
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "R$ " + (s[:-3] if s.endswith(",00") else s)


def desconto(preco, antigo):
    if not preco or not antigo or antigo <= preco:
        return 0.0
    return (antigo - preco) / antigo * 100


def baixar(url):
    """Devolve (status, url_final, html). Status 0 = erro de rede."""
    req = urllib.request.Request(url, headers=CABECALHO)
    try:
        with _abridor.open(req, timeout=TEMPO_LIMITE) as r:
            dados = r.read()
            enc = (r.headers.get("Content-Encoding") or "").lower()
            if enc == "gzip":
                dados = gzip.decompress(dados)
            elif enc == "deflate":
                dados = zlib.decompress(dados)
            return r.status, r.geturl(), dados.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except Exception as e:  # rede, tempo esgotado etc.
        return 0, url, str(e)


# ---------------------------------------------------- produtos do site
def achar_site():
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        return sys.argv[1]
    for p in (os.path.join(PASTA, "index.html"),
              os.path.join(PASTA, "..", "index.html")):
        if os.path.exists(p):
            return os.path.abspath(p)
    return SITE or None


def ler_produtos(origem):
    if origem.startswith("http"):
        st, _, txt = baixar(origem)
        if st != 200:
            raise SystemExit(f"Não consegui abrir o site ({st}): {origem}")
    else:
        with open(origem, encoding="utf-8") as f:
            txt = f.read()
    i = txt.find("const P=")
    if i < 0:
        raise SystemExit("Não achei a lista de produtos (const P=) no index.html.")
    i = txt.find("[", i)
    produtos, _ = json.JSONDecoder().raw_decode(txt, i)
    return produtos



# ------------------------------------------------- preço de mercado
STOP = set("""de da do das dos e com para pra em no na nos nas o a os as um uma kit
original novo nova lancamento promocao oferta envio imediato frete gratis cor
unissex masculino feminino adulto infantil tamanho tam un unidade unidades pecas peca""".split())
UNID = r"(gb|tb|ml|l|w|kg|g|mm|cm|m|pol|v|mah|hz|btu|lumens)"


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"(\d)[.,](\d)", r"\1\2", t)
    t = re.sub(r"[^a-z0-9&]+", " ", t)
    t = re.sub(r"\b(\d+)\s+" + UNID + r"\b", r"\1\2", t)
    return t.strip()


def tokens(t):
    return [w for w in norm(t).split() if w not in STOP and (len(w) > 1 or w.isdigit())]


def obrigatorios(toks):
    """modelo, capacidade, voltagem, número do modelo: tem que bater."""
    return {w for w in toks
            if (re.search(r"\d", w) and re.search(r"[a-z]", w) and len(w) >= 3)
            or re.fullmatch(r"\d{2,4}", w)}


def parecido(titulo_ml, titulo_outro):
    a = tokens(titulo_ml)
    b = set(tokens(titulo_outro))
    if not a or not b:
        return 0.0
    if not obrigatorios(a) <= b:
        return 0.0
    palavras = [w for w in a if not w.isdigit()][:10]
    if not palavras:
        return 0.0
    return sum(1 for w in palavras if w in b) / len(palavras)


def consulta(titulo):
    return " ".join(tokens(titulo)[:7])


def loja_conhecida(loja):
    if not loja:
        return False
    n = " " + norm(loja) + " "
    if any(norm(x).replace(" ", "") in n.replace(" ", "") for x in LOJAS_IGNORADAS):
        return False
    return any(" " + norm(x) + " " in n for x in LOJAS_CONHECIDAS)


K_PRECO = ("price", "bestPrice", "minPrice", "lowPrice", "lowestPrice", "priceMin",
           "salePrice", "currentPrice", "minimumPrice", "bestOfferPrice")
K_NOME = ("name", "title", "productName", "shortName")
K_LOJA = ("merchant", "store", "seller", "merchantName", "storeName", "sellerName",
          "retailer", "shop", "offeredBy")
K_URL = ("url", "link", "href", "productUrl", "offerUrl", "path")


def _valor(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if v > 0 else None
    if isinstance(v, str):
        m = re.search(r"\d[\d.,]*", v)
        if not m:
            return None
        x = m.group(0)
        if "," in x:
            return num(x)
        try:
            return float(x)
        except ValueError:
            return None
    if isinstance(v, dict):
        for k in ("value", "amount", "price", "min", "lowPrice", "minPrice"):
            if k in v:
                r = _valor(v[k])
                if r:
                    return r
    return None


def _texto(d, chaves, minimo=1):
    for k in chaves:
        v = d.get(k)
        if isinstance(v, str) and len(v.strip()) >= minimo:
            return v.strip()
        if isinstance(v, dict):
            n = v.get("name") or v.get("title")
            if isinstance(n, str) and n.strip():
                return n.strip()
    return None


def _andar(o, nome_pai, saida, prof=0):
    if prof > 60:
        return
    if isinstance(o, dict):
        nome = _texto(o, K_NOME, 8) or nome_pai
        preco = None
        for k in K_PRECO:
            if k in o:
                preco = _valor(o[k])
                if preco:
                    break
        if nome and preco:
            saida.append({"titulo": nome, "preco": round(preco, 2),
                          "loja": _texto(o, K_LOJA), "url": _texto(o, K_URL)})
        for v in o.values():
            _andar(v, nome, saida, prof + 1)
    elif isinstance(o, list):
        for v in o:
            _andar(v, nome_pai, saida, prof + 1)


def extrair_ofertas(pagina, base):
    blocos = re.findall(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', pagina, re.S)
    blocos += re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', pagina, re.S)
    saida = []
    for b in blocos:
        try:
            _andar(json.loads(b), None, saida)
        except ValueError:
            continue
    vistos, unicos = set(), []
    for c in saida:
        if c["url"] and not c["url"].startswith("http"):
            c["url"] = urllib.parse.urljoin(base, c["url"])
        chave = (c["titulo"], c["preco"], c["loja"])
        if chave not in vistos:
            vistos.add(chave)
            unicos.append(c)
    return unicos


def _bloqueou(st, final, pagina):
    low = (pagina or "")[:20000].lower()
    return (st in (0, 403, 429, 503) or "captcha" in final.lower()
            or "just a moment" in low or "cf-chl" in low or "challenge-platform" in low
            or "access denied" in low)


def _registrar(fonte, bloqueou):
    with _trava_fonte:
        c = _fonte_contagem.setdefault(fonte, [0, 0])
        if bloqueou:
            c[1] += 1
            _fonte_bloqueios[fonte] = _fonte_bloqueios.get(fonte, 0) + 1
            if _fonte_bloqueios[fonte] >= 6:
                _fonte_desligada.add(fonte)
        else:
            c[0] += 1
            _fonte_bloqueios[fonte] = 0


def _log(*a):
    if DEBUG is not None:
        DEBUG.append(" ".join(str(x) for x in a))


def mercado(titulo, preco_ml, guardar=None):
    """-> dict(status=mais_barato|ok|sem_par|bloqueado, ...)"""
    q = consulta(titulo)
    if not q:
        return {"status": "sem_par"}
    limite = preco_ml * (1 - DIFERENCA_MINIMA / 100)
    for fonte, modelo in FONTES_MERCADO:
        if fonte in _fonte_desligada:
            continue
        url = modelo.format(q=urllib.parse.quote_plus(q))
        with _sem_mercado:
            time.sleep(random.uniform(0.3, 1.0))
            st, final, pagina = baixar(url)
        if guardar:
            guardar(fonte, "busca", pagina)
        if _bloqueou(st, final, pagina):
            _registrar(fonte, True)
            _log(f"  {fonte}: bloqueado (código {st}) {final}")
            continue
        _registrar(fonte, False)
        ofertas = extrair_ofertas(pagina, final)
        _log(f"  {fonte}: código {st}, {len(ofertas)} ofertas lidas na busca '{q}'")
        pares = []
        for o in ofertas:
            sc = parecido(titulo, o["titulo"])
            if sc >= 0.6 and preco_ml * 0.4 <= o["preco"] <= preco_ml * 3:
                pares.append(o)
        for o in sorted(pares, key=lambda o: o["preco"])[:5]:
            _log(f"    par: {reais(o['preco'])} | {o['loja'] or 'loja ?'} | {o['titulo'][:80]}")
        if not pares:
            return {"status": "sem_par", "fonte": fonte, "busca": final}
        baratos = [o for o in pares if o["preco"] < limite]
        if not baratos:
            return {"status": "ok", "fonte": fonte, "menor": min(o["preco"] for o in pares)}
        com_loja = [o for o in baratos if o["loja"] and loja_conhecida(o["loja"])]
        if not com_loja:
            # a busca não diz a loja: abre a página do produto no comparador
            for o in sorted(baratos, key=lambda o: o["preco"])[:2]:
                if not o["url"]:
                    continue
                with _sem_mercado:
                    time.sleep(random.uniform(0.3, 1.0))
                    st2, final2, pag2 = baixar(o["url"])
                if guardar:
                    guardar(fonte, "produto", pag2)
                if _bloqueou(st2, final2, pag2):
                    _registrar(fonte, True)
                    break
                ofs = [x for x in extrair_ofertas(pag2, final2)
                       if x["loja"] and loja_conhecida(x["loja"])
                       and preco_ml * 0.4 <= x["preco"] < limite]
                _log(f"    página do produto: {len(ofs)} ofertas de loja conhecida mais baratas")
                for x in ofs:
                    x["url"] = x["url"] or final2
                com_loja += ofs
                if com_loja:
                    break
        if not com_loja:
            return {"status": "ok", "fonte": fonte, "obs": "mais barato só em loja desconhecida"}
        m = min(com_loja, key=lambda o: o["preco"])
        return {"status": "mais_barato", "fonte": fonte, "preco": m["preco"],
                "loja": m["loja"], "url": m["url"] or final}
    return {"status": "bloqueado"}

# ------------------------------------------------- API oficial do ML
API = "https://api.mercadolibre.com"
AUTORIZA = "https://auth.mercadolivre.com.br/authorization"
MODELO_CONFIG = """# Dados do seu app do Mercado Livre (veja o LEIA-ME).
# Cole depois do sinal de igual, sem espaço. Não mande este arquivo pra ninguém.
APP_ID=
SECRET_KEY=
REDIRECT_URI=https://carvalhozchoice.pages.dev/
"""


class ProblemaML(Exception):
    """Erro que o Ryan resolve sozinho (config, autorização)."""


def ler_config():
    if not os.path.exists(CONFIG):
        with open(CONFIG, "w", encoding="utf-8") as f:
            f.write(MODELO_CONFIG)
        raise ProblemaML("Criei o arquivo config-ml.txt. Abra ele no Bloco de Notas, cole o APP_ID e a "
                         "SECRET_KEY do seu app do Mercado Livre e rode o autorizar.bat.")
    cfg = {}
    with open(CONFIG, encoding="utf-8-sig") as f:
        for linha in f:
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                cfg[k.strip().upper()] = v.strip().strip('"').strip("'")
    if not cfg.get("APP_ID") or not cfg.get("SECRET_KEY"):
        raise ProblemaML("Falta o APP_ID ou a SECRET_KEY no config-ml.txt. Cole os dois e rode o autorizar.bat.")
    cfg.setdefault("REDIRECT_URI", SITE)
    if not cfg["REDIRECT_URI"]:
        cfg["REDIRECT_URI"] = SITE
    return cfg


def _json_req(metodo, url, dados=None, cab=None):
    """-> (status, json ou None, texto). Status 0 = erro de rede."""
    corpo = urllib.parse.urlencode(dados).encode() if dados is not None else None
    h = {"Accept": "application/json", "User-Agent": "carvalhoz-conferencia/1.0"}
    if corpo is not None:
        h["Content-Type"] = "application/x-www-form-urlencoded"
    h.update(cab or {})
    req = urllib.request.Request(url, data=corpo, headers=h, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=TEMPO_LIMITE) as r:
            st, txt = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        st = e.code
        try:
            txt = e.read().decode("utf-8", "replace")
        except Exception:
            txt = ""
    except Exception as e:
        return 0, None, str(e)
    try:
        return st, json.loads(txt), txt
    except ValueError:
        return st, None, txt


def _salvar_token(tok):
    tmp = TOKEN + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(tok, f)
    os.replace(tmp, TOKEN)


def _user_antigo():
    try:
        with open(TOKEN, encoding="utf-8") as f:
            return json.load(f).get("user_id")
    except (OSError, ValueError):
        return None


def _guardar_resposta(j, renovado_de=None):
    tok = {"access_token": j["access_token"], "refresh_token": j.get("refresh_token") or renovado_de,
           "expira": time.time() + int(j.get("expires_in") or 10800) - 600,
           "user_id": j.get("user_id") or (renovado_de and _user_antigo())}
    _salvar_token(tok)
    return tok


class SessaoML:
    """Guarda o token só neste PC e renova sozinho (o refresh token do ML só vale uma vez)."""
    nome = "API oficial do Mercado Livre"

    def __init__(self):
        self.cfg = ler_config()
        if not os.path.exists(TOKEN):
            raise ProblemaML("Ainda não autorizei o app na sua conta. Rode o autorizar.bat.")
        with open(TOKEN, encoding="utf-8") as f:
            self.tok = json.load(f)
        self.trava = threading.Lock()
        self.contagem = {}   # status -> quantas respostas
        self.sale_price_ok = True
        self._sale_falhas = 0

    def renovar(self, usado=None):
        with self.trava:
            if usado and self.tok.get("access_token") != usado:
                return   # outra linha já renovou
            st, j, txt = _json_req("POST", API + "/oauth/token", {
                "grant_type": "refresh_token", "client_id": self.cfg["APP_ID"],
                "client_secret": self.cfg["SECRET_KEY"], "refresh_token": self.tok.get("refresh_token", "")})
            if st != 200 or not j or "access_token" not in j:
                motivo = (j or {}).get("error") or f"código {st}"
                raise ProblemaML(f"O ML não renovou a autorização ({motivo}). Rode o autorizar.bat de novo.")
            self.tok = _guardar_resposta(j, self.tok.get("refresh_token"))

    def _acesso(self):
        if time.time() > self.tok.get("expira", 0):
            self.renovar(self.tok.get("access_token"))
        return self.tok["access_token"]

    def get(self, caminho):
        """-> (status, json ou None, texto)"""
        renovou = False
        for tentativa in range(4):
            acesso = self._acesso()
            st, j, txt = _json_req("GET", API + caminho, cab={"Authorization": "Bearer " + acesso})
            if st == 401 and not renovou:
                self.renovar(acesso)
                renovou = True
                continue
            if st in (429, 500, 502, 503, 504, 0) and tentativa < 3:
                time.sleep(2 * (tentativa + 1))
                continue
            break
        with self.trava:
            self.contagem[st] = self.contagem.get(st, 0) + 1
        if DEBUG is not None:
            DEBUG_API.append((caminho, st, txt))
        return st, j, txt


DEBUG_API = []


def _motivo_api(st, j, txt):
    m = ""
    if isinstance(j, dict):
        m = j.get("message") or j.get("error") or ""
    if not m:
        m = re.sub(r"\s+", " ", txt or "")[:120]
    return f"a API respondeu {st}" + (f": {m}" if m else "") if st else f"sem conexão: {m}"


# ------------------------------------------------- de qual anúncio é o link
RX_ITEM = re.compile(r"MLB-?(\d{6,})", re.I)


def src_valido(u):
    if not u or ("mercadolivre.com.br" not in u and "mercadolibre.com" not in u):
        return False
    low = u.lower()
    if any(s in low for s in ("/gz/", "account-verification", "/social/", "/login", "captcha")):
        return False
    return "mlb" in low


def limpar_url(u):
    return u.split("?")[0].split("#")[0]


def _de_verificacao(u):
    """account-verification?go=<produto> -> produto (com a query, pra achar o anúncio)"""
    q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
    for k in ("go", "url", "redirect", "redirect_url"):
        if k in q and src_valido(q[k][0]):
            return q[k][0]
    return None


def item_da_query(u):
    """Anúncio escolhido no link (wid=MLB.., item_id:MLB.. etc.), se tiver."""
    q = urllib.parse.unquote(urllib.parse.urlparse(u or "").query + "#" + urllib.parse.urlparse(u or "").fragment)
    m = re.search(r"(?:wid|item_id|itemid|item)[=:]\s*MLB-?(\d{6,})", q, re.I)
    return "MLB" + m.group(1) if m else None


def alvo(src, dica=None):
    """-> (tipo, id): ('item', 'MLB123') | ('produto', 'MLB123') | ('up', 'MLBU123') | (None, motivo)"""
    if dica:
        return ("item", dica)
    if not src:
        return (None, "sem link do produto")
    caminho = urllib.parse.urlparse(src).path
    m = re.search(r"/up/(MLBU\d+)", caminho, re.I)
    if m:
        return ("up", m.group(1).upper())
    m = re.search(r"/p/(MLB\d+)", caminho, re.I)
    if m:
        return ("produto", m.group(1).upper())
    m = RX_ITEM.search(caminho)
    if m:
        return ("item", "MLB" + m.group(1))
    return (None, "não reconheci o link do ML")


class _SemSeguir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_abridor_sem_seguir = urllib.request.build_opener(_SemSeguir)


def resolver_meli(url):
    """meli.la -> endereço do produto no ML, seguindo só os redirecionamentos (sem abrir a página do ML).
    Devolve (endereço ou None, passos)."""
    passos = []
    atual = url
    for _ in range(8):
        req = urllib.request.Request(atual, headers={"User-Agent": UA, "Accept": "text/html"})
        try:
            with _abridor_sem_seguir.open(req, timeout=TEMPO_LIMITE) as r:
                st, prox, pagina = r.status, None, r.read(300000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            st, prox, pagina = e.code, e.headers.get("Location"), ""
        except Exception as e:
            passos.append(f"erro: {e}")
            return None, passos
        passos.append(f"{st} {atual}")
        if prox:
            prox = urllib.parse.urljoin(atual, prox)
            v = _de_verificacao(prox)
            if v:
                return v, passos + [f"-> {prox[:160]}"]
            if src_valido(prox) and "meli.la" not in prox:
                return prox, passos + [f"-> {prox}"]
            atual = prox
            continue
        # página sem redirecionamento: procura o link do produto nela
        for m in re.finditer(r'(?:href|content)="([^"]+)"', pagina):
            h = html.unescape(m.group(1))
            v = _de_verificacao(h)
            if v:
                return v, passos
            q = urllib.parse.parse_qs(urllib.parse.urlparse(h).query)
            if "url" in q and src_valido(q["url"][0]):
                return q["url"][0], passos
            if src_valido(h) and "meli.la" not in h:
                return h, passos
        return None, passos + [f"página sem link do produto: {re.sub(chr(10), ' ', pagina[:150])}"]
    return None, passos + ["redirecionamentos demais"]


# ------------------------------------------------- leitura pela API
CAMPOS = "id,title,price,original_price,status,sub_status,available_quantity,catalog_product_id,permalink"


def _r(estado, obs="", st=None, caminho="", txt="", **extra):
    d = {"estado": estado, "obs": obs, "diag": {"st": st, "url": caminho, "trecho": re.sub(r"\s+", " ", txt or "")[:300]}}
    d.update(extra)
    return d


def _estado_item(it):
    status = (it.get("status") or "").lower()
    sub = " ".join(it.get("sub_status") or []).lower()
    qtd = it.get("available_quantity")
    if status == "active" and qtd != 0:
        return "ok", ""
    if "out_of_stock" in sub or qtd == 0:
        return "esgotado", "sem estoque"
    return "fora", f"anúncio {status or 'sem status'}" + (f" ({sub})" if sub else "")


def ler_itens(sessao, ids):
    """ids -> {id: (status, corpo)} usando /items?ids= de 20 em 20."""
    saida = {}
    lotes = [ids[i:i + 20] for i in range(0, len(ids), 20)]

    def um(lote):
        st, j, txt = sessao.get(f"/items?ids={','.join(lote)}&attributes={CAMPOS}")
        if st == 200 and isinstance(j, list):
            for e in j:
                body = e.get("body") or {}
                iid = body.get("id") or (e.get("body") or {}).get("item_id")
                if not iid:
                    continue
                saida[iid] = (e.get("code", 200), body, json.dumps(body, ensure_ascii=False)[:600])
            for i in lote:
                saida.setdefault(i, (404, None, "não veio na resposta"))
        else:
            for i in lote:
                saida[i] = (st, j, txt)

    with cf.ThreadPoolExecutor(max_workers=SIMULTANEOS) as ex:
        list(ex.map(um, lotes))
    return saida


def preco_venda(sessao, iid):
    """/items/{id}/sale_price -> (preço, riscado) ou (None, None)."""
    if not sessao.sale_price_ok:
        return None, None
    st, j, _ = sessao.get(f"/items/{iid}/sale_price?context=channel_marketplace")
    if st == 200 and isinstance(j, dict) and j.get("amount"):
        sessao._sale_falhas = 0
        return float(j["amount"]), (float(j["regular_amount"]) if j.get("regular_amount") else None)
    sessao._sale_falhas += 1
    if sessao._sale_falhas >= 15:   # se a API não deixa, para de perguntar
        sessao.sale_price_ok = False
    return None, None


def ler_produto_catalogo(sessao, pid_cat):
    """/products/{id} -> (r, item_id do ganhador ou None)"""
    caminho = f"/products/{pid_cat}"
    st, j, txt = sessao.get(caminho)
    if st != 200 or not isinstance(j, dict):
        return _r("erro" if st != 403 else "bloqueado", _motivo_api(st, j, txt), st, caminho, txt), None
    titulo = j.get("name") or ""
    bb = j.get("buy_box_winner") or {}
    if bb.get("price"):
        return {"estado": "ok", "preco": float(bb["price"]),
                "antigo": float(bb["original_price"]) if bb.get("original_price") else None,
                "titulo": titulo, "diag": {"st": st, "url": caminho, "trecho": txt[:300]}}, bb.get("item_id")
    # sem ganhador: olha os anúncios do catálogo e pega o mais barato
    c2 = f"/products/{pid_cat}/items"
    st2, j2, txt2 = sessao.get(c2)
    res = (j2 or {}).get("results") if isinstance(j2, dict) else None
    com_preco = [x for x in (res or []) if x.get("price")]
    if com_preco:
        x = min(com_preco, key=lambda x: x["price"])
        return {"estado": "ok", "preco": float(x["price"]),
                "antigo": float(x["original_price"]) if x.get("original_price") else None,
                "titulo": titulo, "diag": {"st": st2, "url": c2, "trecho": txt2[:300]}}, x.get("item_id")
    if st2 in (200, 404) and (j.get("status") or "").lower() != "active":
        return _r("fora", f"catálogo {j.get('status') or 'inativo'}", st, caminho, txt), None
    if st2 in (200, 404):
        return _r("esgotado", "ninguém vendendo no catálogo", st2, c2, txt2), None
    return _r("erro", _motivo_api(st2, j2, txt2), st2, c2, txt2), None


def ler_up(sessao, up_id):
    """Link /up/MLBU... sem anúncio no link: tenta achar o anúncio pela API."""
    caminho = f"/user-products/{up_id}"
    st, j, txt = sessao.get(caminho)
    if st == 200 and isinstance(j, dict):
        achado = RX_ITEM.search(json.dumps({k: v for k, v in j.items() if "item" in k.lower()}))
        if achado:
            return ("item", "MLB" + achado.group(1)), None
        if j.get("catalog_product_id"):
            return ("produto", j["catalog_product_id"]), None
    return None, _r("erro", "link /up/ sem anúncio: " + _motivo_api(st, j, txt), st, caminho, txt)


def ler_todos(sessao, pares, progresso=True):
    """pares: [(pid, (tipo, id))] -> {pid: r}"""
    res = {}
    # 1) /up/ -> anúncio ou catálogo
    ups = [(pid, a) for pid, a in pares if a[0] == "up"]
    if ups:
        with cf.ThreadPoolExecutor(max_workers=SIMULTANEOS) as ex:
            for (pid, a), (novo, erro) in zip(ups, ex.map(lambda pa: ler_up(sessao, pa[1][1]), ups)):
                if erro:
                    res[pid] = erro
                else:
                    pares = [(p, novo if p == pid else x) for p, x in pares]
    # 2) catálogo
    cats = [(pid, a[1]) for pid, a in pares if a[0] == "produto" and pid not in res]
    vencedor = {}
    if cats:
        if progresso:
            print(f"  {len(cats)} de catálogo...", flush=True)
        with cf.ThreadPoolExecutor(max_workers=SIMULTANEOS) as ex:
            for (pid, _), (r, iid) in zip(cats, ex.map(lambda c: ler_produto_catalogo(sessao, c[1]), cats)):
                res[pid] = r
                if iid and r["estado"] == "ok":
                    vencedor[pid] = iid
    # 3) anúncios
    itens = [(pid, a[1]) for pid, a in pares if a[0] == "item" and pid not in res]
    if itens:
        if progresso:
            print(f"  {len(itens)} anúncios...", flush=True)
        brutos = ler_itens(sessao, sorted({i for _, i in itens}))
        for pid, iid in itens:
            st, body, txt = brutos.get(iid, (0, None, ""))
            caminho = f"/items?ids={iid}"
            if st == 200 and isinstance(body, dict) and body.get("id"):
                est, obs = _estado_item(body)
                if est != "ok":
                    res[pid] = _r(est, obs, st, caminho, txt)
                elif not body.get("price"):
                    res[pid] = _r("fora", "anúncio sem preço", st, caminho, txt)
                else:
                    res[pid] = {"estado": "ok", "preco": float(body["price"]),
                                "antigo": float(body["original_price"]) if body.get("original_price") else None,
                                "titulo": body.get("title") or "", "diag": {"st": st, "url": caminho, "trecho": txt[:300]}}
                    vencedor[pid] = iid
            else:
                j = body if isinstance(body, (dict, list)) else None
                res[pid] = _r("bloqueado" if st == 403 else "erro", _motivo_api(st, j, txt), st, caminho, txt)
    # 4) preço de venda e riscado oficiais (/sale_price)
    alvo_sp = [(pid, iid) for pid, iid in vencedor.items() if res[pid]["estado"] == "ok"]
    if alvo_sp:
        if progresso:
            print(f"  conferindo preço riscado de {len(alvo_sp)}...", flush=True)
        with cf.ThreadPoolExecutor(max_workers=SIMULTANEOS) as ex:
            for (pid, _), (amt, reg) in zip(alvo_sp, ex.map(lambda x: preco_venda(sessao, x[1]), alvo_sp)):
                if amt:
                    r = res[pid]
                    r["preco"] = amt
                    if reg:
                        r["antigo"] = reg
    for pid, iid in vencedor.items():
        res[pid]["item"] = iid
    for r in res.values():
        if r.get("estado") == "ok" and r.get("antigo") is not None and r["antigo"] <= r["preco"]:
            r["antigo"] = None
    return res


def comparar_mercado(itens, progresso=True):
    """itens: [(pid, r, nome)] -> preenche r['mercado']"""
    alvo = [(pid, r, nome) for pid, r, nome in itens
            if r["estado"] == "ok" and r["preco"] >= COMPARAR_A_PARTIR_DE]
    if not COMPARAR_MERCADO or not alvo:
        return
    if progresso:
        print(f"Comparando {len(alvo)} produtos com outras lojas...")
    feitos = 0
    with cf.ThreadPoolExecutor(max_workers=SIMULTANEOS_MERCADO) as ex:
        fut = {ex.submit(mercado, r.get("titulo") or nome, r["preco"]): r for _, r, nome in alvo}
        for f in cf.as_completed(fut):
            try:
                fut[f]["mercado"] = f.result()
            except Exception as e:
                fut[f]["mercado"] = {"status": "erro", "obs": str(e)[:100]}
            feitos += 1
            if progresso and (feitos % 50 == 0 or feitos == len(alvo)):
                print(f"  {feitos}/{len(alvo)}", flush=True)


# ----------------------------------------------------------- conferência
def classificar(prod, r):
    """-> (grupo, texto) ou None se nada mudou."""
    base = _classificar(prod, r)
    m = r.get("mercado") or {}
    if m.get("status") != "mais_barato":
        return base
    txt = f"{reais(m['preco'])} na {m['loja']} (via {m['fonte']})"
    if base and base[0] in ("tirar", "decidir", "leitura"):
        return (base[0], base[1] + "; também tem " + txt)
    return ("fora", "mais barato fora: " + txt + (f"; {base[1]}" if base else ""))


def _classificar(prod, r):
    if r["estado"] in ("bloqueado", "erro"):
        return ("leitura", "não deu pra ler" + (f" ({r.get('obs')})" if r.get("obs") else ""))
    if r["estado"] in ("esgotado", "fora"):
        return ("tirar", "esgotou" if r["estado"] == "esgotado" else "saiu do ar / sem preço")
    p_site, o_site = num(prod.get("price")), num(prod.get("old"))
    p, o = r["preco"], r.get("antigo")
    d = desconto(p, o)
    subiu = p_site is not None and p > p_site + 0.009
    caiu = p_site is not None and p < p_site - 0.009
    if subiu and d < DESCONTO_MINIMO:
        return ("tirar", "subiu e ficou sem desconto")
    if d < DESCONTO_MINIMO and desconto(p_site, o_site) >= DESCONTO_MINIMO:
        return ("decidir", "desconto sumiu" + (" (preço igual)" if not (subiu or caiu) else ""))
    if subiu:
        return ("subiu", f"subiu {reais(p - p_site)}")
    if caiu:
        return ("caiu", f"caiu {reais(p_site - p)} ({(p_site - p) / p_site * 100:.0f}%)")
    if o and o_site and abs(o - o_site) > 0.009:
        return ("ajuste", "só o preço antigo mudou")
    return None


GRUPOS = [
    ("tirar", "Tirar do site", "esgotou, saiu do ar, ou subiu e perdeu o desconto"),
    ("decidir", "Desconto sumiu", "você decide se fica"),
    ("fora", "Tem mais barato em outra loja", "confere no link e decide se tira"),
    ("subiu", "Preço subiu", "ainda com desconto"),
    ("caiu", "Preço caiu", "dá pra anunciar"),
    ("ajuste", "Preço antigo mudou", "só atualizar o 'de R$'"),
    ("leitura", "Não deu pra ler", "roda de novo mais tarde ou confere na mão"),
]


def assinatura(r):
    m = r.get("mercado") or {}
    fora = f"|{m.get('preco')}@{m.get('loja')}" if m.get("status") == "mais_barato" else ""
    return f"{r['estado']}|{r.get('preco')}|{r.get('antigo')}{fora}"


def resumo_mercado():
    if not COMPARAR_MERCADO:
        return ""
    partes = []
    for fonte, _ in FONTES_MERCADO:
        ok, bl = _fonte_contagem.get(fonte, [0, 0])
        if ok or bl:
            partes.append(f"{fonte}: {ok} buscas" + (f", {bl} bloqueadas" if bl else ""))
    if not partes:
        return ""
    txt = "Comparação com outras lojas: " + "; ".join(partes) + "."
    if _fonte_desligada and len(_fonte_desligada) == len(FONTES_MERCADO):
        txt += " Os comparadores bloquearam, então essa parte ficou incompleta. O resto da conferência vale."
    return txt


def gerar_relatorio(linhas, total, segundos, avisos, origem, leitor_nome=""):
    agora = dt.datetime.now().strftime("%d/%m %H:%M")
    partes = []
    for chave, titulo, sub in GRUPOS:
        grupo = [l for l in linhas if l["grupo"] == chave]
        if not grupo:
            continue
        if chave == "caiu":   # o que mais caiu em reais primeiro
            grupo.sort(key=lambda l: -((l.get("site") or 0) - (l.get("preco") or 0)))
        else:
            grupo.sort(key=lambda l: (not l["novo"], l["nome"].lower()))
        itens = []
        for l in grupo:
            novo = '<b class="nv">novo</b>' if l["novo"] else ""
            ml = reais(l["preco"]) + (f' <s>{reais(l["antigo"])}</s>' if l.get("antigo") else "") \
                if l.get("preco") else "—"
            dd = f' <span class="d">-{l["desc"]:.0f}%</span>' if l.get("desc") else ""
            no_site = reais(l["site"]) + (f' <s>{reais(l["os"])}</s>' if l.get("os") else "")
            itens.append(
                f'<tr class="{"n" if l["novo"] else "v"}"><td>{html.escape(l["id"])}</td>'
                f'<td><a href="{html.escape(l["src"] or l["url"])}" target="_blank">{html.escape(l["nome"])}</a> {novo}'
                f'<div class="m">{html.escape(l["motivo"])}'
                + (f' · <a href="{html.escape(l["fora_url"])}" target="_blank">ver oferta</a>' if l.get("fora_url") else "")
                + '</div></td>'
                f'<td>{no_site}</td>'
                f'<td>{ml}{dd}</td></tr>')
        partes.append(f'<h2>{titulo} <small>{len(grupo)} · {sub}</small></h2>'
                      f'<table><tr><th>id</th><th>produto</th><th>no site</th><th>no ML agora</th></tr>'
                      + "".join(itens) + "</table>")
    novos = sum(1 for l in linhas if l["novo"])
    aviso = "".join(f'<p class="al">{html.escape(a)}</p>' for a in avisos)
    rm = resumo_mercado()
    if rm:
        aviso += f'<p class="{"al" if _fonte_desligada else "t"}">{html.escape(rm)}</p>'
    corpo = "".join(partes) or "<p class='ok'>Nada mudou. Tudo igual ao site.</p>"
    pagina = f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Conferência {agora}</title>
<style>
body{{font:15px/1.45 system-ui,Segoe UI,sans-serif;max-width:960px;margin:24px auto;padding:0 14px;color:#161616;background:#f6f5f1}}
h1{{font-size:22px;margin:0}} .t{{color:#76736d;margin:4px 0 18px}}
h2{{font-size:17px;margin:26px 0 8px}} h2 small{{font-weight:400;color:#76736d}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden}}
td,th{{padding:8px 10px;border-bottom:1px solid #ece9e3;text-align:left;vertical-align:top}}
th{{font-size:12px;color:#76736d;font-weight:500}} td:first-child{{color:#999;width:44px}}
td:nth-child(3),td:nth-child(4){{white-space:nowrap}} s{{color:#999}} a{{color:#161616}}
.m{{color:#76736d;font-size:13px}} .nv{{background:#0b8a4c;color:#fff;font-size:11px;padding:1px 6px;border-radius:6px}}
.d{{color:#0b8a4c;font-size:13px}} .al{{background:#fdecea;padding:10px;border-radius:10px}} .ok{{font-size:18px}}
label{{user-select:none;cursor:pointer}} body.so tr.v{{display:none}}
</style>
<h1>Conferência de preços</h1>
<p class="t">{agora} · {total} produtos em {segundos:.0f}s · {len(linhas)} com mudança, {novos} novas desde a última vez
<br><label><input type="checkbox" onchange="document.body.classList.toggle('so',this.checked)"> mostrar só as novas</label>
· pra aplicar no site, mande o arquivo pro-claude.txt</p>
{aviso}{corpo}
<p class="t" style="margin-top:30px">Fonte: {html.escape(origem)} · leitura: {html.escape(leitor_nome)}</p></html>"""
    with open(RELATORIO, "w", encoding="utf-8") as f:
        f.write(pagina)


def gerar_pro_claude(linhas):
    hoje = dt.datetime.now().strftime("%d/%m")
    out = [f"Conferência de preços do Carvalhoz Choice, {hoje}. Formato: id | ação | preço novo | preço antigo novo | motivo",
           "Aplica no data do site: tirar = mover pra removidos; atualizar = price, old, date de hoje e a frase 'de R$ X por R$ Y' do pitch; decidir = me pergunta (inclui 'mais barato fora': outra loja conhecida vende mais barato).",
           ""]
    acao = {"tirar": "tirar", "decidir": "decidir", "fora": "decidir", "subiu": "atualizar",
            "caiu": "atualizar", "ajuste": "atualizar"}
    ordem = [g[0] for g in GRUPOS]
    for l in sorted(linhas, key=lambda l: (ordem.index(l["grupo"]), l["id"])):
        if l["grupo"] not in acao:
            continue
        p = f'{l["preco"]:.2f}'.replace(".", ",") if l.get("preco") else ""
        o = f'{l["antigo"]:.2f}'.replace(".", ",") if l.get("antigo") and l.get("desc", 0) <= 60 else ""
        out.append(f'{l["id"]} | {acao[l["grupo"]]} | {p} | {o} | {l["motivo"]}')
    with open(PRO_CLAUDE, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def carregar_estado():
    if os.path.exists(ESTADO):
        try:
            with open(ESTADO, encoding="utf-8") as f:
                return json.load(f)
        except ValueError:
            pass
    return {}


def achar_srcs(produtos, estado_antigo, progresso=True):
    """pid -> (endereço no ML, anúncio do link ou None). meli.la só é seguido na primeira vez."""
    srcs, faltam = {}, []
    for p in produtos:
        pid = str(p.get("id"))
        velho = estado_antigo.get(pid) or {}
        s = p.get("src") or velho.get("src")
        if src_valido(s):
            srcs[pid] = (limpar_url(s), item_da_query(s) or velho.get("item"))
        elif p.get("url"):
            faltam.append((pid, p["url"]))
    if faltam:
        if progresso:
            print(f"Achando a página de {len(faltam)} produtos pelo link meli.la (só na primeira vez)...")
        with cf.ThreadPoolExecutor(max_workers=SIMULTANEOS) as ex:
            for (pid, _), (achado, _passos) in zip(faltam, ex.map(lambda x: resolver_meli(x[1]), faltam)):
                if achado:
                    srcs[pid] = (limpar_url(achado), item_da_query(achado))
    return srcs


def avisos_leitura(resultados, total, sessao):
    falhas = [r for r in resultados.values() if r["estado"] in ("bloqueado", "erro")]
    if not falhas or len(falhas) < total * 0.3:
        return []
    motivos = {}
    for r in falhas:
        m = r.get("obs") or "?"
        motivos[m] = motivos.get(m, 0) + 1
    principal = max(motivos, key=motivos.get)
    txt = f"Não deu pra ler {len(falhas)} de {total} produtos. Motivo mais comum: {principal}."
    if " 403" in principal:
        txt += " A API do ML recusou a leitura. Manda o diagnostico.txt pro Claude."
    elif " 401" in principal:
        txt += " Rode o autorizar.bat de novo."
    txt += " Os detalhes ficam no diagnostico.txt."
    return [txt]


def escrever_diagnostico(produtos, srcs, resultados, leitor_nome, origem, extra=()):
    nomes = {str(p.get("id")): p.get("name") or p.get("title") or "" for p in produtos}
    linhas = [f"Diagnóstico da conferência, {dt.datetime.now():%d/%m %H:%M}",
              f"Site: {origem}", f"Leitura: {leitor_nome}", *extra, ""]
    falhas = 0
    for pid, r in resultados.items():
        if r["estado"] == "ok":
            continue
        d = r.get("diag") or {}
        falhas += 1
        linhas += [f"[{pid}] {nomes.get(pid, '')}",
                   f"  resultado: {r['estado']}" + (f" ({r['obs']})" if r.get("obs") else ""),
                   f"  link conferido: {(srcs.get(pid) or ['-'])[0]}",
                   f"  código da API: {d.get('st') or '-'} | pergunta: {d.get('url', '-')}",
                   f"  resposta: {d.get('trecho', '')[:300]}", ""]
    sem_link = [pid for pid in nomes if pid not in srcs]
    for pid in sem_link:
        linhas += [f"[{pid}] {nomes[pid]}", "  não achei a página do produto pelo link meli.la (veja o modo teste)", ""]
    if not falhas and not sem_link:
        linhas.append("Nenhuma falha.")
    with open(DIAGNOSTICO, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

def avisar_e_sair(msg, origem="", abrir=True):
    """Mostra o problema no relatório (a conferência agendada não tem janela pra ler)."""
    print("\n" + msg)
    gerar_relatorio([], 0, 0, [msg], origem or "-", "API oficial do Mercado Livre")
    if abrir:
        webbrowser.open("file:///" + RELATORIO.replace("\\", "/"))
    raise SystemExit(1)


def autorizar():
    """Liga o app na sua conta do ML uma vez. Senha e chave ficam só neste PC."""
    try:
        cfg = ler_config()
    except ProblemaML as e:
        raise SystemExit(str(e))
    link = AUTORIZA + "?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": cfg["APP_ID"], "redirect_uri": cfg["REDIRECT_URI"]})
    print("Vai abrir o Mercado Livre no seu navegador normal.")
    print("Entre na sua conta (se pedir) e clique em Permitir.")
    print("Depois ele abre o seu site. Copie o endereço inteiro da barra do navegador")
    print("(começa com " + cfg["REDIRECT_URI"] + "?code=) e cole aqui embaixo.\n")
    print("Se o navegador não abrir, copie este link:\n" + link + "\n")
    webbrowser.open(link)
    colado = input("Cole aqui e aperte Enter: ").strip()
    q = urllib.parse.parse_qs(urllib.parse.urlparse(colado).query)
    code = q.get("code", [colado if colado.startswith("TG-") else ""])[0]
    if not code:
        raise SystemExit("Não achei o código (code=) no que você colou. Rode o autorizar.bat de novo.")
    st, j, txt = _json_req("POST", API + "/oauth/token", {
        "grant_type": "authorization_code", "client_id": cfg["APP_ID"],
        "client_secret": cfg["SECRET_KEY"], "code": code, "redirect_uri": cfg["REDIRECT_URI"]})
    if st != 200 or not j or "access_token" not in j:
        motivo = (j or {}).get("message") or (j or {}).get("error") or txt[:200]
        dica = ""
        if "verifier" in str(motivo).lower():
            dica = " Desligue o PKCE no app do ML e tente de novo."
        elif "redirect" in str(motivo).lower():
            dica = " O REDIRECT_URI do config-ml.txt tem que ser igual ao do app, letra por letra."
        elif "invalid_grant" in str(motivo).lower() or "code" in str(motivo).lower():
            dica = " O código vale poucos minutos e uma vez só: rode o autorizar.bat de novo e cole logo."
        elif "client" in str(motivo).lower():
            dica = " Confira o APP_ID e a SECRET_KEY no config-ml.txt."
        raise SystemExit(f"O ML recusou ({st}): {motivo}.{dica}")
    _guardar_resposta(j)
    sessao = SessaoML()
    st, eu, _ = sessao.get("/users/me")
    quem = (eu or {}).get("nickname") if st == 200 else None
    print(f"\nPronto, autorizado{' como ' + quem if quem else ''}.")
    print("Agora rode o testar.bat (5 produtos) e depois o confere.bat.")


def para_github():
    """Passa a autorização deste PC pro rastreio no GitHub (o refresh token do ML só vale uma vez)."""
    try:
        sessao = SessaoML()
        sessao.renovar()
    except ProblemaML as e:
        raise SystemExit(str(e))
    rt = sessao.tok["refresh_token"]
    os.remove(TOKEN)   # o PC não pode usar de novo, senão invalida o do GitHub
    print("No GitHub do site: Settings > Secrets and variables > Actions > New repository secret.")
    print("Crie estes 3 (o nome tem que ser igual, em maiúsculas):\n")
    print("  ML_APP_ID        = o APP_ID do config-ml.txt")
    print("  ML_SECRET_KEY    = a SECRET_KEY do config-ml.txt")
    print("  ML_REFRESH_TOKEN = " + rt)
    print("\nNão mande isso pra ninguém, nem pro Claude.")
    print("Daqui pra frente quem usa essa autorização é o GitHub. Se quiser conferir pelo PC de novo,")
    print("rode o autorizar.bat (aí o GitHub pode precisar de um ML_REFRESH_TOKEN novo).")


def main():
    if "--autorizar" in sys.argv:
        return autorizar()
    if "--github" in sys.argv:
        return para_github()
    agendado = "--agendado" in sys.argv
    origem = achar_site()
    if not origem:
        raise SystemExit("Não achei o site. Escreva o endereço ou o caminho do index.html em SITE no começo do confere.py.")
    produtos = ler_produtos(origem)
    try:
        sessao = SessaoML()
    except ProblemaML as e:
        avisar_e_sair(str(e), origem)
    if "--teste" in sys.argv:
        return rodar_teste(sessao, produtos, origem)
    estado_antigo = carregar_estado()

    print(f"Conferindo {len(produtos)} produtos de {origem}")
    inicio = time.time()
    avisos = []
    srcs = achar_srcs(produtos, estado_antigo)
    pares = []
    resultados = {}
    for p in produtos:
        pid = str(p.get("id"))
        if pid not in srcs:
            resultados[pid] = _r("erro", "não achei a página do produto pelo meli.la")
            continue
        a = alvo(*srcs[pid])
        if a[0] is None:
            resultados[pid] = _r("erro", a[1], caminho=srcs[pid][0])
        else:
            pares.append((pid, a))
    print(f"Perguntando à {sessao.nome}...")
    try:
        resultados.update(ler_todos(sessao, pares))
    except ProblemaML as e:
        avisar_e_sair(str(e), origem)
    nomes = {str(p.get("id")): p.get("name", "") for p in produtos}
    comparar_mercado([(pid, r, nomes.get(pid, "")) for pid, r in resultados.items()])

    avisos += avisos_leitura(resultados, len(produtos), sessao)
    rm = resumo_mercado()
    if rm and len(_fonte_desligada) == len(FONTES_MERCADO):
        avisos.append(rm)
    cont = ", ".join(f"{k}: {v}" for k, v in sorted(sessao.contagem.items(), key=lambda x: str(x[0])))
    escrever_diagnostico(produtos, srcs, resultados, sessao.nome, origem,
                         [f"Respostas da API (código: quantas): {cont}",
                          "Preço riscado oficial (/sale_price): " + ("sim" if sessao.sale_price_ok else "a API não deixou, usei o do anúncio")])

    linhas, novo_estado, falhas = [], {}, 0
    agora = dt.datetime.now().isoformat(timespec="minutes")
    for prod in produtos:
        pid = str(prod.get("id"))
        r = resultados[pid]
        src, item = srcs.get(pid, (None, None))
        guarda = {k: v for k, v in (("src", src), ("item", item)) if v}
        if r["estado"] in ("bloqueado", "erro"):
            falhas += 1
            novo_estado[pid] = dict(estado_antigo.get(pid, {}), **guarda)
        else:
            novo_estado[pid] = dict(guarda, sig=assinatura(r), visto=agora)
        c = classificar(prod, r)
        if not c:
            continue
        anterior = (estado_antigo.get(pid) or {}).get("sig")
        m = r.get("mercado") or {}
        linhas.append({
            "id": pid, "nome": prod.get("name") or prod.get("title") or pid,
            "url": prod.get("url", ""), "src": src or "",
            "site": num(prod.get("price")), "os": num(prod.get("old")),
            "preco": r.get("preco"), "antigo": r.get("antigo"),
            "desc": desconto(r.get("preco"), r.get("antigo")),
            "grupo": c[0], "motivo": c[1],
            "fora_url": m.get("url") if m.get("status") == "mais_barato" else None,
            "novo": c[0] != "leitura" and anterior != assinatura(r),
        })

    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump(novo_estado, f, ensure_ascii=False, indent=0)
    segundos = time.time() - inicio
    gerar_relatorio(linhas, len(produtos), segundos, avisos, origem, sessao.nome)
    gerar_pro_claude(linhas)

    novos = sum(1 for l in linhas if l["novo"])
    print(f"\nPronto em {segundos:.0f}s: {len(linhas)} com mudança ({novos} novas), {falhas} não deu pra ler.")
    for a in avisos:
        print("Aviso:", a)
    if rm:
        print(rm)
    print(f"Relatório: {RELATORIO}")
    if not agendado or novos or falhas > len(produtos) * 0.3:
        webbrowser.open("file:///" + RELATORIO.replace("\\", "/"))


def rodar_teste(sessao, produtos, origem):
    """5 produtos, mostrando tudo, e um teste.zip pra mandar pro Claude (sem chave nem token)."""
    global DEBUG
    import zipfile
    DEBUG = []
    inicio = time.time()
    pasta = os.path.join(PASTA, "teste")
    os.makedirs(pasta, exist_ok=True)
    for velho in os.listdir(pasta):
        os.remove(os.path.join(pasta, velho))

    escolha = []

    def pega(cond):
        for p in produtos:
            if cond(p) and p not in escolha:
                escolha.append(p)
                return

    pega(lambda p: "/p/" in (p.get("src") or "") and (num(p.get("price")) or 0) >= 300)
    pega(lambda p: "produto.mercadolivre" in (p.get("src") or ""))
    pega(lambda p: "/up/" in (p.get("src") or ""))
    pega(lambda p: not p.get("src") and p.get("url"))
    pega(lambda p: (num(p.get("price")) or 0) >= 100)
    for p in produtos:
        if len(escolha) >= 5:
            break
        if p not in escolha:
            escolha.append(p)

    linhas = [f"Teste da conferência, {dt.datetime.now():%d/%m %H:%M}, site: {origem}", f"Leitura: {sessao.nome}", ""]
    st, eu, _ = sessao.get("/users/me")
    linhas.append(f"Conta autorizada: {'ok' if st == 200 else 'resposta ' + str(st)}")
    for p in escolha:
        pid = str(p.get("id"))
        DEBUG.clear()
        DEBUG_API.clear()
        _log(f"site: {reais(num(p.get('price')))} (de {p.get('old') or '-'}) | src: {p.get('src') or '-'}")
        if p.get("src"):
            src, item = limpar_url(p["src"]), item_da_query(p["src"])
        else:
            achado, passos = resolver_meli(p.get("url", ""))
            for s in passos:
                _log(f"  meli.la: {s[:200]}")
            src, item = (limpar_url(achado), item_da_query(achado)) if achado else (None, None)
            _log(f"  meli.la virou: {achado or 'não achei'}" + (f" (anúncio {item})" if item else ""))
        a = alvo(src, item) if src else (None, "sem link")
        _log(f"  conferindo: {a[0] or 'nada'} {a[1]}")
        if a[0]:
            try:
                r = ler_todos(sessao, [(pid, a)], progresso=False)[pid]
            except ProblemaML as e:
                r = _r("erro", str(e))
            for caminho, cod, txt in DEBUG_API:
                _log(f"  API {cod} {caminho}")
            with open(os.path.join(pasta, f"{pid}-api.txt"), "w", encoding="utf-8") as f:
                for caminho, cod, txt in DEBUG_API:
                    f.write(f"### {cod} {caminho}\n{txt[:20000]}\n\n")
            _log(f"  resultado: {r['estado']}" + (f" ({r['obs']})" if r.get("obs") else "")
                 + f", preço {reais(r.get('preco'))}, antigo {reais(r.get('antigo'))}")
            if r["estado"] == "ok":
                _log(f"  título: {r.get('titulo') or '?'}")
                if COMPARAR_MERCADO and r["preco"] >= COMPARAR_A_PARTIR_DE:
                    titulo = r.get("titulo") or p.get("name", "")

                    def guardar(fonte, tipo, pagina, pid=pid):
                        with open(os.path.join(pasta, f"{pid}-{norm(fonte)}-{tipo}.html"), "w", encoding="utf-8") as f:
                            f.write(pagina or "")
                    _log(f"  busca nos comparadores: '{consulta(titulo)}'")
                    r["mercado"] = mercado(titulo, r["preco"], guardar)
                    _log(f"  comparação: {r['mercado']}")
            c = classificar(p, r)
            _log(f"  no relatório: {c[0] + ' - ' + c[1] if c else 'nada mudou'}")
        print(f"\n[{pid}] {p.get('name')}")
        for l in DEBUG:
            print(l)
        linhas += [f"[{pid}] {p.get('name')}"] + DEBUG + [""]
    rm = resumo_mercado()
    linhas += [rm, f"Tempo: {time.time() - inicio:.0f}s"]
    with open(os.path.join(pasta, "resumo.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    zpath = os.path.join(PASTA, "teste.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for nome in os.listdir(pasta):
            z.write(os.path.join(pasta, nome), nome)
    print(f"\n{rm}\nTerminou em {time.time() - inicio:.0f}s.")
    print(f"Manda o arquivo teste.zip pro Claude: {zpath}")


if __name__ == "__main__":
    main()
