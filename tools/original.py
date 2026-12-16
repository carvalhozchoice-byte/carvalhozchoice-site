# Foto original do anúncio (sem recorte): baixa e salva em img/{chave}.jpg, sobrescrevendo. Lista em tools/original.txt ("chave url").
import io, urllib.request
from PIL import Image
feitos = falhas = 0
for linha in open('tools/original.txt', encoding='utf-8'):
    linha = linha.strip()
    if not linha or linha.startswith('#'): continue
    k, u = linha.split()[:2]
    try:
        im = None
        for v in (u, u.replace('.jpg', '_thumbnail_900x.jpg')):
            try:
                req = urllib.request.Request(v, headers={'User-Agent': 'Mozilla/5.0'})
                im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())); break
            except Exception as e:
                print('tentou', v, e)
        if im is None: raise RuntimeError('sem foto')
        im = im.convert('RGB'); im.thumbnail((1000, 1000))
        im.save(f'img/{k}.jpg', 'JPEG', quality=86, optimize=True, progressive=True)
        feitos += 1; print('ok', k, im.size)
    except Exception as e:
        falhas += 1; print('falhou', k, u, e)
print(f'baixou {feitos}, falhou {falhas}')
