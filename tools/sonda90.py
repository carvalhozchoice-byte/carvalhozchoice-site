import json,re,gzip,zlib,urllib.request,urllib.parse
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
def get(u):
    r=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"text/html","Accept-Language":"pt-BR","Accept-Encoding":"gzip, deflate"})
    try:
        with urllib.request.urlopen(r,timeout=25) as x:
            d=x.read();e=(x.headers.get("Content-Encoding") or "").lower()
            if e=="gzip":d=gzip.decompress(d)
            elif e=="deflate":d=zlib.decompress(d)
            return x.status,d.decode("utf-8","replace")
    except Exception as ex: return getattr(ex,'code',0),str(ex)
def nd(pg):
    m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',pg,re.S); return json.loads(m.group(1)) if m else None
for u in ["https://www.buscape.com.br/fritadeira/fritadeira-eletrica-sem-oleo-air-fryer-britania-redstone-bfr50-capacidade-do-cesto-5-5l",
          "https://www.buscape.com.br/perfume/sauvage-dior-parfum-100ml"]:
    st,pg=get(u); d=nd(pg)
    ph=d["props"]["initialReduxState"]["priceHistory"]
    print("URL",u,"keys",list(ph.keys()))
    for pid,v in ph["priceHistory"].items():
        print(" pid",pid,"keys",list(v.keys()))
        ds=v.get("days") or []
        print(" days",len(ds),ds[0]["date"] if ds else None,ds[-1]["date"] if ds else None,"min",min((x["price"] for x in ds),default=None))
        print(" other",{k:(json.dumps(x)[:300]) for k,x in v.items() if k!="days"})
    for kw in ["90 dias","60 dias","40 dias","30 dias","6 meses","180 dias","1 ano"]:
        for m in list(re.finditer(kw,pg))[:2]: print("  TXT",kw,repr(re.sub(r'<[^>]+>',' ',pg[m.start()-150:m.start()+100])))
    for m in set(re.findall(r'["\'](/?[a-zA-Z0-9_./-]*(?:price-?history|pricehistory|historico)[a-zA-Z0-9_./?=&-]*)["\']',pg,re.I)): print("  REF",m[:200])
    pr=d["props"]["initialReduxState"]["products"]["product"]
    print(" product keys",list(pr.keys())[:50])
