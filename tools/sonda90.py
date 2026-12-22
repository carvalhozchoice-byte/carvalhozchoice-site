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
for u in ["https://www.pelando.com.br/mais-quentes","https://www.pelando.com.br/"]:
    st,pg=get(u); print("URL",u,st,len(pg))
    m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',pg,re.S)
    print(" next",bool(m))
    for k in ["apolloState","__APOLLO_STATE__","dehydratedState","\"offers\"","\"deals\""]:
        print(" has",k,pg.count(k))
    titles=re.findall(r'"title":"([^"]{10,120})"',pg)[:15]; print(" titles",titles)
    for m2 in list(re.finditer(r'"(?:temperature|price|storeName|store)"',pg))[:6]: print("  ctx",repr(pg[m2.start()-200:m2.start()+200]))
