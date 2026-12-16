# Fotos com fundo padrão do site: baixa, recorta o produto e põe no off-white com sombra suave (roda no GitHub Actions).
# Lista em tools/recorte.txt: uma linha por foto, "chave url". Saída img/{chave}.jpg, 1000x1000. Já existe, pula.
import os, io, sys, urllib.request
from PIL import Image, ImageDraw, ImageFilter
from rembg import remove, new_session
sess = new_session('isnet-general-use')
BG = (246, 245, 241)
def compor(im, W=1000, H=1000, frac=.84, maxw=.80):
    cut = remove(im.convert('RGBA'), session=sess)
    a = cut.split()[3].point(lambda v: 255 if v > 24 else 0)
    cut = cut.crop(a.getbbox())
    c = Image.new('RGBA', (W, H), BG + (255,))
    g = Image.new('L', (W, H), 0); ImageDraw.Draw(g).ellipse([80, 40, W - 80, H - 40], fill=110); g = g.filter(ImageFilter.GaussianBlur(150))
    c.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), 255)] * 3 + [g]))
    s = min(W * maxw / cut.width, H * frac / cut.height)
    cut = cut.resize((max(1, int(cut.width * s)), max(1, int(cut.height * s))), Image.LANCZOS)
    x = (W - cut.width) // 2; base = int(H * .5 + cut.height / 2) + 8; y = base - cut.height
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([x + cut.width * .12, base - 16, x + cut.width * .88, base + 18], fill=(40, 30, 20, 60)); sh = sh.filter(ImageFilter.GaussianBlur(16))
    c.alpha_composite(sh); c.alpha_composite(cut, (x, y))
    return c.convert('RGB')
feitos = falhas = 0
for linha in open('tools/recorte.txt', encoding='utf-8'):
    linha = linha.strip()
    if not linha or linha.startswith('#'): continue
    k, u = linha.split()[:2]
    out = f'img/{k}.jpg'
    if os.path.exists(out): continue
    try:
        im = None
        for v in (u, u.replace('.jpg', '_thumbnail_900x.jpg'), u.replace('.jpg', '_thumbnail_405x552.jpg')):
            try:
                req = urllib.request.Request(v, headers={'User-Agent': 'Mozilla/5.0'})
                im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())); break
            except Exception as e:
                print('tentou', v, e)
        if im is None: raise RuntimeError('sem foto')
        im.thumbnail((1400, 1400))
        compor(im).save(out, 'JPEG', quality=86, optimize=True, progressive=True)
        feitos += 1; print('ok', k)
    except Exception as e:
        falhas += 1; print('falhou', k, u, e)
print(f'recortou {feitos}, falhou {falhas}')
