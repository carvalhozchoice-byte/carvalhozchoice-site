# Baixa as fotos do Mercado Livre que ainda faltam em img/ (roda no GitHub Actions)
import re, json, os, io, urllib.request
from PIL import Image
s = open('index.html', encoding='utf-8').read()
P = json.loads(re.search(r'^const P=(\[.*\]);$', s, re.M).group(1))
MLI = re.compile(r'^\d+-ML[ABU]\d+_\d+$')
keys = sorted({str(p['img']) for p in P if MLI.match(str(p['img']))})
ok = falta = erro = 0
for k in keys:
    out = f'img/{k}.webp'
    if os.path.exists(out):
        ok += 1; continue
    falta += 1
    for url in (f'https://http2.mlstatic.com/D_NQ_NP_2X_{k}-F.webp', f'https://http2.mlstatic.com/D_NQ_NP_{k}-O.jpg'):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.mercadolivre.com.br/'})
            b = urllib.request.urlopen(req, timeout=20).read()
            im = Image.open(io.BytesIO(b)).convert('RGB')
            im.thumbnail((800, 800))
            im.save(out, 'WEBP', quality=80, method=6)
            break
        except Exception as e:
            print('falhou', k, url, e)
    else:
        erro += 1
print(f'já tinha {ok}, baixou {falta - erro}, falhou {erro}')
