import json,re,gzip,zlib,urllib.request
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
def get(u,acc="text/html"):
    r=urllib.request.Request(u,headers={"User-Agent":UA,"Accept":acc,"Accept-Language":"pt-BR","Accept-Encoding":"gzip, deflate"})
    try:
        with urllib.request.urlopen(r,timeout=25) as x:
            d=x.read();e=(x.headers.get("Content-Encoding") or "").lower()
            if e=="gzip":d=gzip.decompress(d)
            elif e=="deflate":d=zlib.decompress(d)
            return x.status,d.decode("utf-8","replace")
    except Exception as ex: return getattr(ex,'code',0),str(ex)[:200]
u="https://www.buscape.com.br/fritadeira/fritadeira-eletrica-sem-oleo-air-fryer-britania-redstone-bfr50-capacidade-do-cesto-5-5l"
st,pg=get(u)
for m in list(re.finditer('historico-de-precos',pg))[:4]: print("CTX",repr(pg[m.start()-300:m.start()+200]))
js=sorted(set(re.findall(r'src="(/_next/static/[^"]+\.js)"',pg)))
print("JS",len(js))
seen=0
for j in js:
    s2,c=get("https://www.buscape.com.br"+j,"*/*")
    for m in re.finditer(r'.{0,160}(price-?history|priceHistory|historicalPrice|HistoryTimeRange).{0,220}',c,re.I):
        t=m.group(0)
        if re.search(r'https?:|/api|fetch|get\(|days|period|range',t,re.I):
            print("JSREF",j[-40:],repr(t)[:420]); seen+=1
            if seen>25: break
    if seen>25: break
