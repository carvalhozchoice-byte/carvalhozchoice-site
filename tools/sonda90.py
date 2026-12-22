import json,re,sys,gzip,zlib,urllib.request,urllib.parse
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
def walk(o,p=""):
    if isinstance(o,dict):
        for k,v in o.items():
            q=p+"/"+k
            if re.search(r'hist|lowest|menor|chart|graph|period|statistic|insight',k,re.I):
                print("  KEY",q,json.dumps(v,ensure_ascii=False)[:700])
            walk(v,q)
    elif isinstance(o,list):
        for i,v in enumerate(o[:3]): walk(v,p+f"[{i}]")
for base in ["https://www.buscape.com.br","https://www.zoom.com.br"]:
  for q in ["air fryer britania bfr50","perfume sauvage dior 100ml edt"]:
    st,pg=get(base+"/search?q="+urllib.parse.quote(q)); d=nd(pg) if st==200 else None
    print("SEARCH",base,q,st,bool(d))
    if not d: continue
    h=d["props"]["initialReduxState"]["hits"]["hits"]
    if not h: continue
    print(" hit keys",sorted(h[0].keys()))
    print(" hit0",json.dumps(h[0],ensure_ascii=False)[:1200])
    u=h[0].get("url") or h[0].get("link") or ""
    if u and not u.startswith("http"): u=base+u
    print(" URL",u)
    st2,pg2=get(u); d2=nd(pg2) if st2==200 else None
    print(" PRODUCT",st2,len(pg2),bool(d2))
    for kw in ["Histórico","histórico","menor preço","Menor preço","90 dias","priceHistory"]:
        i=pg2.find(kw)
        if i>=0: print("  TXT",kw,repr(re.sub(r'<[^>]+>',' ',pg2[i-200:i+400]))[:600])
    if d2:
        walk(d2)
        print(" pageProps keys", list((d2.get("props",{}).get("pageProps") or {}).keys())[:40])
        rs=d2.get("props",{}).get("initialReduxState") or {}
        print(" redux keys", list(rs.keys())[:60])
