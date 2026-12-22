# -*- coding: utf-8 -*-
"""
Histórico próprio do preço de cada produto (o preço que a conferência leu, por dia).

Lê o index.html de cada commit que mexeu nele (desde o último processado) e grava
dados/precos-historico.json:
  {"ultimo": "<sha>", "gerado": "DD/MM HH:MM",
   "itens": {"MLB123...": {"2026-12-22": 239.0, ...}, "shein:1098887": {...}}}
Chave = o anúncio (código MLB do src, ou o item da Shein), não o id do site: id reaproveitado
por substituto não mistura histórico. Dia = o `date` do produto (dia da conferência), com o
menor preço lido naquele dia. `prev`/`prevd` também entram (é um preço que já foi lido).
Guarda 120 dias. Roda no robô (media.yml) antes do tools/media.py; não mexe no index.html.

Uso: python tools/historico.py            (incremental, pelo git)
     python tools/historico.py --do-zero  (refaz desde o primeiro commit)
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ = os.path.join(RAIZ, "dados", "precos-historico.json")
FUSO = dt.timezone(dt.timedelta(hours=-3))
GUARDA_DIAS = 120


def chave(p):
    src = p.get("src") or ""
    m = re.search(r"(MLBU?)-?(\d{6,})", src)
    if m:
        return m.group(1) + m.group(2)
    m = re.search(r"shein\.com/.*?-p-(\d+)", src)
    if m:
        return "shein:" + m.group(1)
    return "id:" + str(p.get("id"))


def num(v):
    try:
        x = float(str(v).replace("R$", "").replace(".", "").replace(",", ".").strip())
        return x if x > 0 else None
    except (TypeError, ValueError):
        return None


def dia_iso(dm, ref):
    """'DD/MM' -> 'AAAA-MM-DD' no ano mais recente que não passa de ref + 1 dia."""
    try:
        d, m = map(int, str(dm).split("/")[:2])
        x = dt.date(ref.year, m, d)
        if x > ref + dt.timedelta(days=1):
            x = dt.date(ref.year - 1, m, d)
        return x.isoformat()
    except (ValueError, TypeError):
        return None


def produtos(texto):
    m = re.search(r"^const P=(\[.*\]);$", texto, re.M)
    return json.loads(m.group(1)) if m else []


def registrar(itens, P, ref):
    n = 0
    for p in P:
        k = chave(p)
        for preco, dm in ((p.get("price"), p.get("date")), (p.get("prev"), p.get("prevd"))):
            v, d = num(preco), dia_iso(dm, ref)
            if not v or not d:
                continue
            h = itens.setdefault(k, {})
            if d not in h or v < h[d]:
                h[d] = v
                n += 1
    return n


def git(*a):
    return subprocess.run(["git", "-C", RAIZ, *a], capture_output=True, text=True, check=True).stdout


def carregar():
    try:
        with open(ARQ, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) and "itens" in d else {"itens": {}}
    except (OSError, ValueError):
        return {"itens": {}}


def main():
    agora = dt.datetime.now(FUSO)
    base = {"itens": {}} if "--do-zero" in sys.argv else carregar()
    itens = base["itens"]
    ultimo = base.get("ultimo")
    faixa = f"{ultimo}..HEAD" if ultimo else "HEAD"
    try:
        commits = [l.split() for l in git("log", "--reverse", "--format=%H %cI", faixa, "--", "index.html").splitlines() if l.strip()]
    except subprocess.CalledProcessError:
        commits = [l.split() for l in git("log", "--reverse", "--format=%H %cI", "HEAD", "--", "index.html").splitlines() if l.strip()]
    novos = 0
    for sha, quando in commits:
        try:
            txt = git("show", f"{sha}:index.html")
            P = produtos(txt)
        except (subprocess.CalledProcessError, ValueError):
            continue
        ref = dt.datetime.fromisoformat(quando).astimezone(FUSO).date()
        novos += registrar(itens, P, ref)
    # e o arquivo como está agora (caso tenha mudança ainda não commitada)
    novos += registrar(itens, produtos(open(os.path.join(RAIZ, "index.html"), encoding="utf-8").read()), agora.date())
    corte = (agora.date() - dt.timedelta(days=GUARDA_DIAS)).isoformat()
    itens = {k: dict(sorted((d, v) for d, v in h.items() if d >= corte)) for k, h in itens.items()}
    itens = {k: h for k, h in sorted(itens.items()) if h}
    try:
        topo = git("rev-parse", "HEAD").strip()
    except subprocess.CalledProcessError:
        topo = ultimo
    os.makedirs(os.path.dirname(ARQ), exist_ok=True)
    with open(ARQ, "w", encoding="utf-8") as f:
        json.dump({"ultimo": topo, "gerado": agora.strftime("%d/%m %H:%M"), "itens": itens},
                  f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    dias = sorted({d for h in itens.values() for d in h})
    print(f"Histórico próprio: {len(commits)} commits lidos, {novos} preços novos, {len(itens)} anúncios,"
          f" de {dias[0] if dias else '-'} a {dias[-1] if dias else '-'}.")


def referencia(hist_itens, p, hoje, janela=90):
    """(menor preço lido ANTES de hoje dentro da janela, dias de histórico) do anúncio do produto."""
    h = hist_itens.get(chave(p)) or {}
    ini = (hoje - dt.timedelta(days=janela)).isoformat()
    antes = [(d, v) for d, v in h.items() if ini <= d < hoje.isoformat()]
    if not antes:
        return None, 0
    primeiro = dt.date.fromisoformat(min(d for d, _ in antes))
    return min(v for _, v in antes), (hoje - primeiro).days


if __name__ == "__main__":
    main()
