#!/usr/bin/env python3
"""Arte do "achado do dia" do Carvalhoz Choice (Divulgador).

Uso:
  python3 arte.py achado.json saida/            -> story (1080x1920) e feed (1080x1350) de cada achado
  python3 arte.py --top5 semana.json saida/     -> carrossel "Top 5 da semana" (capa + 5 + final, 1080x1350)

achado.json: lista de objetos com
  id, nome, preco ("42,92"), media ("92,00"), media_fonte ("Buscapé, 3 lojas"),
  nota ("4,8"), avaliacoes ("13 mil"), foto (caminho local), fala (frase curta do Bolota),
  data ("20/12"), hora ("00h"), rel (opcional, "20/12 23:59": só quando for relâmpago de verdade),
  foto_uso (opcional, caminho de foto do produto em uso; se vier, entra no lugar do recorte).

Regras que o script garante:
  - a âncora é sempre a média de OUTRAS lojas (o campo media); nunca o preço riscado do ML;
  - escassez só aparece se o campo rel existir;
  - economia e % saem da conta preço x média, arredondados pra baixo (nunca exagera).
Precisa de: pillow, numpy, rembg[cpu] (recorte do fundo). Fontes em ./fonts, Bolota em ./assets.
"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

AQUI = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(AQUI, 'fonts')
BOLOTA = next((p for p in [os.path.join(AQUI, 'assets', 'bolota-3d.png'),
                            os.path.join(AQUI, '..', '..', 'img', 'bolota-3d.png')] if os.path.exists(p)), None)
POSES = next((p for p in [os.path.join(AQUI, 'bolota'), os.path.join(AQUI, 'assets', 'bolota')] if os.path.isdir(p)), os.path.join(AQUI, 'bolota'))
FORMATO = 'png'   # --jpg na linha de comando troca pra jpg (arquivo bem menor, bom pro branch de saída)

def salvar(img, saida, nome):
    base = os.path.splitext(nome)[0]
    if FORMATO == 'jpg':
        out = os.path.join(saida, base + '.jpg'); img.convert('RGB').save(out, quality=90, optimize=True)
    else:
        out = os.path.join(saida, base + '.png'); img.save(out, optimize=True)
    return out

def bolota(pose):
    """Bolota Braba (boné e corrente) numa pose, recortado do fundo verde e guardado em cache.
    pose: parte do nome do arquivo em assets/bolota (apontando, joinha, comemorando, acenando...)."""
    pronto = os.path.join(POSES, f'{pose}.webp')          # já recortado (o que vai no repositório)
    if os.path.exists(pronto): return Image.open(pronto).convert('RGBA')
    cache = os.path.join(POSES, f'_recorte-{pose}.png')
    if os.path.exists(cache): return Image.open(cache).convert('RGBA')
    nomes = sorted(f for f in os.listdir(POSES) if pose in f and not f.startswith('_') and 'cheio' not in f)
    if not nomes: return Image.open(BOLOTA).convert('RGBA')
    import numpy as np
    a = np.asarray(Image.open(os.path.join(POSES, nomes[0])).convert('RGB')).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    verde = g - np.maximum(r, b)                      # quanto o pixel é "fundo verde"
    alfa = np.clip(1 - (verde - 40) / 90, 0, 1)        # >130 = fundo, <40 = Bolota, meio = borda peluda
    # tudo que é verde e está ligado à borda da imagem é fundo, mesmo com ruído de compressão
    fm = Image.fromarray(((verde > 45) * 255).astype('uint8')).copy()
    H_, W_ = verde.shape
    for px in [(0, 0), (W_ - 1, 0), (0, H_ - 1), (W_ - 1, H_ - 1), (W_ // 2, 0), (0, H_ // 2), (W_ - 1, H_ // 2), (W_ // 2, H_ - 1)]:
        if fm.getpixel(px) == 255: ImageDraw.floodfill(fm, px, 128)
    fundo_ = np.asarray(fm) == 128
    fundo_ = np.asarray(Image.fromarray((fundo_ * 255).astype('uint8')).filter(ImageFilter.MinFilter(5))) > 0  # mantém a borda peluda
    alfa = np.where(fundo_, 0, alfa)
    # tira o verde que vaza na borda (despill)
    g2 = np.where(verde > 0, np.maximum(r, b) + np.minimum(verde, 8), g)
    out = np.dstack([r, g2, b, alfa * 255]).astype('uint8')
    im = Image.fromarray(out, 'RGBA')
    al = im.split()[3].filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
    im.putalpha(al)
    im = im.crop(al.getbbox())
    im.save(cache)
    return im


CREME = (246, 238, 224)
LARANJA = (240, 160, 82)
LARANJA2 = (255, 196, 120)
LARANJA3 = (196, 104, 40)
VERDE = (126, 214, 150)
ESCURO = (16, 11, 8)

# ---------------- fontes ----------------
_cache = {}
def fonte(nome, tam, peso=None):
    k = (nome, tam, peso)
    if k in _cache: return _cache[k]
    f = ImageFont.truetype(os.path.join(FD, nome), tam)
    if peso is not None:
        try: f.set_variation_by_axes([min(40, max(9, tam / 3)), peso])
        except Exception: pass
    _cache[k] = f
    return f
SER = lambda s: fonte('instrument-serif.ttf', s)
SERI = lambda s: fonte('instrument-serif-italic.ttf', s)
SANS = lambda s, w=500: fonte('dmsans.ttf', s, w)
MONO = lambda s: fonte('dm-mono.ttf', s)

def num(s):
    return float(str(s).replace('R$', '').replace('.', '').replace(',', '.').strip())

def brl(v, cent=True):
    if cent:
        s = f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    else:
        s = f'{int(v):,}'.replace(',', '.')
    return s

def espaco(d, xy, txt, f, fill, sp, anchor='l'):
    w = sum(d.textlength(c, font=f) for c in txt) + sp * (len(txt) - 1)
    x, y = xy
    if anchor == 'm': x -= w / 2
    if anchor == 'r': x -= w
    for c in txt:
        d.text((x, y), c, font=f, fill=fill)
        x += d.textlength(c, font=f) + sp
    return w

def quebra(d, txt, f, larg, max_linhas=3):
    pal = txt.split(); linhas = []; cur = ''
    for p in pal:
        t = (cur + ' ' + p).strip()
        if d.textlength(t, font=f) <= larg: cur = t
        else:
            if cur: linhas.append(cur)
            cur = p
    if cur: linhas.append(cur)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        while d.textlength(linhas[-1] + '…', font=f) > larg and ' ' in linhas[-1]:
            linhas[-1] = linhas[-1].rsplit(' ', 1)[0]
        linhas[-1] += '…'
    return linhas

def sombra(img, im, x, y, blur=12, opac=.55, dx=6, dy=12):
    """Sombra suave de um recorte, com margem pra o desfoque não ser cortado no retângulo."""
    p = blur * 3
    a = Image.new('L', (im.width + 2 * p, im.height + 2 * p), 0)
    a.paste(im.split()[3], (p, p))
    a = a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * opac))
    img.paste((0, 0, 0), (int(x) - p + dx, int(y) - p + dy), a)

def degrade_texto(img, xy, txt, f, cores, anchor='la', sombra=True):
    """Texto com degradê vertical (cores = topo, meio, base) e sombra suave."""
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).text(xy, txt, font=f, fill=255, anchor=anchor)
    bb = m.getbbox()
    if not bb: return (0, 0, 0, 0)
    g = Image.new('RGB', img.size)
    gd = ImageDraw.Draw(g)
    y0, y1 = bb[1], bb[3]
    a, b, c = cores
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(1, y1 - y0)
        p, q, u = (a, b, t * 2) if t < .5 else (b, c, (t - .5) * 2)
        gd.line((bb[0], y, bb[2], y), fill=tuple(int(p[i] + (q[i] - p[i]) * u) for i in range(3)))
    if sombra:
        sh = m.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .55))
        img.paste((0, 0, 0), (0, 10), sh)
    img.paste(g, (0, 0), m)
    return bb

# ---------------- produto ----------------
_sess = None
def _fundo_branco(im):
    """Máscara do fundo branco ligado às bordas (foto padrão de anúncio do ML). None se o fundo não for branco."""
    rgb = im.convert('RGB')
    W, H = rgb.size
    import numpy as np
    a = np.asarray(rgb).astype(int)
    branco = (a.min(axis=2) > 236) & ((a.max(axis=2) - a.min(axis=2)) < 14)
    borda = np.concatenate([branco[0], branco[-1], branco[:, 0], branco[:, -1]])
    if borda.mean() < .85: return None
    m = Image.fromarray((branco * 255).astype('uint8')).copy()
    for x, y in [(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1), (W // 2, 0), (W // 2, H - 1), (0, H // 2), (W - 1, H // 2)]:
        if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
    fundo = m.point(lambda v: 255 if v == 128 else 0)
    return fundo

_sess = None
def baixar(url):
    """Foto por link: baixa uma vez pra ./cache e devolve o caminho local."""
    import hashlib, urllib.request
    os.makedirs(os.path.join(AQUI, 'cache'), exist_ok=True)
    ext = os.path.splitext(url.split('?')[0])[1] or '.jpg'
    p = os.path.join(AQUI, 'cache', hashlib.md5(url.encode()).hexdigest()[:16] + ext)
    if not os.path.exists(p):
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        open(p, 'wb').write(urllib.request.urlopen(req, timeout=30).read())
    return p

def recorte(caminho):
    if str(caminho).startswith('http'): caminho = baixar(caminho)
    """Tira o fundo do anúncio. Fundo branco: recorte por cor (preserva caixa e embalagem inteiras).
    Outro fundo: rembg. Guarda em cache ao lado da foto."""
    global _sess
    cache = os.path.splitext(caminho)[0] + '.recorte.png'
    if os.path.exists(cache): return Image.open(cache).convert('RGBA')
    im = Image.open(caminho).convert('RGBA')
    if max(im.size) < 1400:  # foto pequena: amplia antes pra borda ficar limpa
        s = 1400 / max(im.size)
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    try:
        from rembg import remove, new_session
        if _sess is None: _sess = new_session('isnet-general-use')
        ia = remove(im, session=_sess).split()[3].point(lambda v: 0 if v < 24 else (255 if v > 120 else int((v - 24) * 255 / 96)))
    except Exception as e:  # sem rembg: fica só o recorte por cor (bom pra foto de anúncio em fundo branco)
        print('aviso: rembg indisponível, recorte só por cor:', e, file=sys.stderr)
        ia = Image.new('L', im.size, 0)
    fb = _fundo_branco(im)
    if fb is None and ia.getbbox() is None: fb = Image.new('L', im.size, 0)
    if fb is not None:
        # fundo branco: só sai o que é branco ligado à borda E o rembg também acha que é fundo
        # (assim caixa amarela e face branca de embalagem ficam inteiras)
        cor = ImageChops.invert(fb).filter(ImageFilter.MinFilter(3))
        alfa = ImageChops.lighter(cor, ia).filter(ImageFilter.GaussianBlur(1.0))
    else:
        alfa = ia
    # borda limpa: come 2 px da borda (onde mora o halo branco), suaviza e tira o branco misturado da cor
    alfa = alfa.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.4))
    import numpy as np
    rgb = np.asarray(im.convert('RGB')).astype(float)
    a = np.asarray(alfa).astype(float) / 255
    borda = (a > 0.02) & (a < 0.98)
    aa = np.clip(a, 0.35, 1)[..., None]
    limpo = np.clip((rgb - (1 - aa) * 255) / aa, 0, 255)
    rgb = np.where(borda[..., None], limpo, rgb)
    cut = Image.fromarray(rgb.astype('uint8'), 'RGB').convert('RGBA'); cut.putalpha(alfa)
    cut = cut.crop(cut.split()[3].getbbox())
    cut.save(cache)
    return cut

def cor_dominante(cut):
    """Cor forte do produto (média dos pixels saturados), pra tingir o palco."""
    sm = cut.copy(); sm.thumbnail((120, 120))
    px = [p for p in list(sm.getdata()) if p[3] > 200]
    best = []
    for r, g, b, a in px:
        mx, mn = max(r, g, b), min(r, g, b)
        if mx > 60 and (mx - mn) > 60: best.append((r, g, b))
    if len(best) < 20: return LARANJA
    r = sum(p[0] for p in best) // len(best); g = sum(p[1] for p in best) // len(best); b = sum(p[2] for p in best) // len(best)
    return (r, g, b)

def mistura(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

# ---------------- peças ----------------
def fundo(W, H, cor, centro):
    """Palco escuro quente com um holofote na cor do produto atrás dele."""
    base = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(base)
    escuro = mistura(cor, (0, 0, 0), .86)
    topo, pe = mistura(escuro, (8, 6, 5), .4), mistura(cor, (0, 0, 0), .72)
    for y in range(H):
        d.line((0, y, W, y), fill=mistura(topo, pe, y / H))
    luz = mistura(cor, LARANJA, .15)
    cx, cy = centro
    g = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(g)
    gd.ellipse((cx - 560, cy - 520, cx + 560, cy + 520), fill=200)
    g = g.filter(ImageFilter.GaussianBlur(190))
    base = Image.composite(Image.new('RGB', (W, H), luz), base, g)
    # feixe de holofote vindo de cima
    f = Image.new('L', (W, H), 0); fd = ImageDraw.Draw(f)
    fd.polygon([(cx - 120, 0), (cx + 120, 0), (cx + 520, cy + 380), (cx - 520, cy + 380)], fill=46)
    f = f.filter(ImageFilter.GaussianBlur(70))
    base = Image.composite(Image.new('RGB', (W, H), (255, 236, 205)), base, f)
    # vinheta
    v = Image.new('L', (W, H), 0); vd = ImageDraw.Draw(v)
    vd.rectangle((0, 0, W, H), fill=255); vd.ellipse((-W * .25, -H * .1, W * 1.25, H * 1.1), fill=0)
    v = v.filter(ImageFilter.GaussianBlur(160)).point(lambda x: int(x * .75))
    base = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), base, v)
    # grão
    n = Image.effect_noise((W, H), 22).convert('L')
    base = Image.blend(base, Image.merge('RGB', (n, n, n)), .045)
    return base

def heroi(img, cut, caixa):
    """Produto grande, com sombra no chão e reflexo."""
    x0, y0, x1, y1 = caixa
    bw, bh = x1 - x0, y1 - y0
    s = min(bw / cut.width, bh * .86 / cut.height)
    p = cut.resize((max(1, int(cut.width * s)), max(1, int(cut.height * s))), Image.LANCZOS)
    x = x0 + (bw - p.width) // 2
    chao = y0 + int(bh * .88)
    y = chao - p.height
    # reflexo
    r = p.transpose(Image.FLIP_TOP_BOTTOM)
    rh = int(p.height * .28)
    r = r.crop((0, 0, r.width, rh))
    m = Image.new('L', r.size, 0); md = ImageDraw.Draw(m)
    for yy in range(rh): md.line((0, yy, r.width, yy), fill=int(70 * (1 - yy / rh) ** 2))
    ra = ImageChops.multiply(r.split()[3], m)
    img.paste(r.convert('RGB'), (x, chao + 4), ra)
    # sombra de contato
    sh = Image.new('L', img.size, 0); sd = ImageDraw.Draw(sh)
    sd.ellipse((x + p.width * .08, chao - 18, x + p.width * .92, chao + 22), fill=190)
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    img.paste((0, 0, 0), (0, 0), sh)
    # contorno de luz (rim light) e produto
    a = p.split()[3]
    glow = a.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .28))
    img.paste((255, 232, 196), (x, y), glow)
    img.paste(p, (x, y), p)
    return (x, y, x + p.width, chao)

def selo(img, centro, data, raio=112, giro=-12):
    """Carimbo 'achado em DD/MM' em volta, levemente torto, como carimbo de verdade."""
    S = raio * 2 + 40
    s = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    c = S / 2
    d.ellipse((c - raio, c - raio, c + raio, c + raio), fill=LARANJA + (255,))
    d.ellipse((c - raio + 10, c - raio + 10, c + raio - 10, c + raio - 10), outline=ESCURO + (255,), width=3)
    # texto em arco
    txt = ' ACHADO DO BOLOTA · ACHADO DO BOLOTA ·'
    f = MONO(int(raio * .16))
    n = len(txt)
    for i, ch in enumerate(txt):
        ang = 2 * math.pi * i / n - math.pi / 2
        l = Image.new('RGBA', (60, 60), (0, 0, 0, 0))
        ImageDraw.Draw(l).text((30, 30), ch, font=f, fill=ESCURO + (255,), anchor='mm')
        l = l.rotate(-math.degrees(ang) - 90, resample=Image.BICUBIC)
        rr = raio - raio * .2
        s.alpha_composite(l, (int(c + rr * math.cos(ang) - 30), int(c + rr * math.sin(ang) - 30)))
    d.text((c, c - raio * .14), 'achado em', font=SANS(int(raio * .17), 600), fill=ESCURO, anchor='mm')
    d.text((c, c + raio * .2), data, font=SERI(int(raio * .5)), fill=ESCURO, anchor='mm')
    s = s.rotate(giro, resample=Image.BICUBIC)
    sh = s.split()[3].filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .5))
    x, y = int(centro[0] - S / 2), int(centro[1] - S / 2)
    img.paste((0, 0, 0), (x + 6, y + 10), sh)
    img.paste(s, (x, y), s)

def estrela(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * .45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)

def prova_social(img, xy, nota, aval, anchor='m', tam=34):
    """Pílula: estrelas + nota + nº de avaliações do anúncio."""
    d = ImageDraw.Draw(img, 'RGBA')
    f1 = SANS(tam, 800); f2 = SANS(tam, 500)
    t1 = nota; t2 = f'  ·  {aval} avaliações' if aval else '  no Mercado Livre'
    r = tam * .42; gap = r * 2.3
    w = 5 * gap + 16 + d.textlength(t1, font=f1) + d.textlength(t2, font=f2) + 56
    h = tam * 1.9
    x, y = xy
    if anchor == 'm': x -= w / 2
    d.rounded_rectangle((x, y, x + w, y + h), h / 2, fill=(255, 255, 255, 22), outline=(255, 255, 255, 50), width=2)
    cx = x + 28 + r; cy = y + h / 2
    try: n = num(nota)
    except Exception: n = 5
    for i in range(5):
        estrela(d, cx + i * gap, cy, r, (255, 200, 80) if i < round(n) else (255, 255, 255, 70))
    tx = cx + 4 * gap + r + 16
    d.text((tx, cy), t1, font=f1, fill=CREME, anchor='lm')
    d.text((tx + d.textlength(t1, font=f1), cy), t2, font=f2, fill=CREME + (200,), anchor='lm')
    return w, h

def preco_grande(img, xy, v, tam, anchor='m'):
    """'R$ 42,92' com o inteiro enorme e os centavos pequenos no alto (lê mais barato, sem mentir)."""
    d = ImageDraw.Draw(img)
    inteiro, cent = brl(v).split(',')
    fr = SANS(int(tam * .36), 700); fi = SANS(tam, 900); fc = SANS(int(tam * .42), 800)
    wr = d.textlength('R$ ', font=fr); wi = d.textlength(inteiro, font=fi); wc = d.textlength(',' + cent, font=fc)
    w = wr + wi + wc
    x, y = xy
    if anchor == 'm': x -= w / 2
    asc = fi.getmetrics()[0]
    degrade_texto(img, (x, y + asc * .22), 'R$', fr, (CREME, CREME, (220, 205, 180)))
    degrade_texto(img, (x + wr, y), inteiro, fi, (LARANJA2, LARANJA, LARANJA3))
    degrade_texto(img, (x + wr + wi, y + asc * .12), ',' + cent, fc, (LARANJA2, LARANJA, LARANJA3))
    return w, asc

def ancora(img, xy, media, tam, anchor='m'):
    """'outras lojas R$ 92,00' com o valor riscado."""
    d = ImageDraw.Draw(img, 'RGBA')
    fl = SANS(int(tam * .62), 500); fv = SER(tam)
    rot = 'outras lojas  '; val = 'R$ ' + brl(media)
    wl = d.textlength(rot, font=fl); wv = d.textlength(val, font=fv)
    x, y = xy
    if anchor == 'm': x -= (wl + wv) / 2
    asc = fv.getmetrics()[0]
    d.text((x, y + asc), rot, font=fl, fill=CREME + (190,), anchor='ls')
    d.text((x + wl, y + asc), val, font=fv, fill=CREME + (210,), anchor='ls')
    yy = y + asc * .62
    d.line((x + wl - 6, yy + 4, x + wl + wv + 6, yy - 4), fill=(232, 72, 60, 255), width=max(4, tam // 12))
    return wl + wv

def bolota_fala(img, xy, fala, larg, tam_b=150, fs=34, pose='apontando'):
    """Bolota Braba com balão de fala (frase curta, em minúsculo, como no site)."""
    d = ImageDraw.Draw(img, 'RGBA')
    b = bolota(pose)
    b = b.resize((tam_b, int(b.height * tam_b / b.width)), Image.LANCZOS)
    x, y = xy
    f = SANS(fs, 500)
    lin = quebra(d, fala, f, larg - tam_b - 90, 3)
    lh = fs * 1.28
    bh = len(lin) * lh + 44
    bx0 = x + tam_b + 26; by0 = y + max(0, (b.height - bh) / 2) - 6
    bx1 = x + larg; by1 = by0 + bh
    sh = Image.new('L', img.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((bx0, by0 + 8, bx1, by1 + 8), 30, fill=150)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle((bx0, by0, bx1, by1), 30, fill=CREME)
    d.polygon([(bx0 + 2, by0 + bh * .45), (bx0 - 24, by0 + bh * .62), (bx0 + 2, by0 + bh * .72)], fill=CREME)
    for i, l in enumerate(lin):
        d.text((bx0 + 30, by0 + 22 + i * lh), l, font=f, fill=ESCURO)
    sombra(img, b, x, y, 10, .5, 4, 10)
    img.paste(b, (x, int(y)), b)
    return max(by1, y + b.height)

def faixa_relampago(img, y, rel):
    """Só existe quando o produto é relâmpago de verdade (campo rel)."""
    d = ImageDraw.Draw(img, 'RGBA')
    W = img.width
    dia, hora = rel.split()
    txt = f'RELÂMPAGO · ACABA {dia} ÀS {hora.replace(":", "H")}'
    d.rectangle((0, y, W, y + 64), fill=(224, 56, 46, 255))
    espaco(d, (W / 2, y + 16), txt, MONO(28), (255, 255, 255), 5, 'm')

def rosto_bolota(h):
    """Cabeça do Bolota Braba (boné e rosto), pro selo pequeno do topo."""
    b = bolota('apontando')
    c = b.crop((0, 0, int(b.width * .74), int(b.height * .64)))
    c = c.crop(c.split()[3].getbbox())
    return c.resize((int(c.width * h / c.height), h), Image.LANCZOS)

def topo(img, y, data, direita=None):
    d = ImageDraw.Draw(img, 'RGBA')
    W = img.width
    m = rosto_bolota(50)
    img.paste(m, (56, int(y - 16)), m)
    espaco(d, (56 + m.width + 12, y), 'CARVALHOZ CHOICE', MONO(26), CREME + (200,), 6)
    espaco(d, (W - 64, y), direita or f'ACHADO DO DIA · {data}', MONO(26), LARANJA + (255,), 6, 'r')

# ---------------- formatos ----------------
def conta(it):
    p = num(it['preco']); m = num(it['media'])
    eco = math.floor(m - p)
    pc = math.floor((1 - p / m) * 100)
    return p, m, eco, pc


def chamada(img, xy, txt, seta=True, tam=40):
    """Botão de ação (story: toca no link; feed: link na bio)."""
    d = ImageDraw.Draw(img, 'RGBA')
    f = SANS(tam, 800)
    w = d.textlength(txt, font=f) + (tam * 1.4 if seta else 0) + tam * 1.6
    h = tam * 2
    x, y = xy; x -= w / 2
    sh = Image.new('L', img.size, 0); ImageDraw.Draw(sh).rounded_rectangle((x, y + 8, x + w, y + h + 8), h / 2, fill=170)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle((x, y, x + w, y + h), h / 2, fill=CREME)
    tx = x + tam * .8
    d.text((tx, y + h / 2), txt, font=f, fill=ESCURO, anchor='lm')
    if seta:
        ax = tx + d.textlength(txt, font=f) + tam * .55; ay = y + h / 2
        r = tam * .32
        d.line((ax + r, ay - r * 1.1, ax + r, ay + r * .9), fill=ESCURO, width=max(4, tam // 9))
        d.polygon([(ax + r - r * .8, ay + r * .2), (ax + r + r * .8, ay + r * .2), (ax + r, ay + r * 1.2)], fill=ESCURO)
    return w, h

def economia(img, xy, eco, pc, tam=38):
    """Pílula 'R$ 110 a menos · 48%'."""
    d = ImageDraw.Draw(img, 'RGBA')
    f = SANS(tam, 800); t = f'R$ {eco} a menos  ·  {pc}% abaixo'
    w = d.textlength(t, font=f) + tam * 1.6; h = tam * 1.8
    x, y = xy; x -= w / 2
    d.rounded_rectangle((x, y, x + w, y + h), h / 2, fill=LARANJA)
    d.text((x + w / 2, y + h / 2), t, font=f, fill=ESCURO, anchor='mm')
    return h

def gancho(img, y, m, p, tam_preco, W):
    """Topo que se lê em 2 segundos: outras lojas riscado, e o de hoje enorme."""
    d = ImageDraw.Draw(img, 'RGBA')
    fl = SANS(int(tam_preco * .26), 600); fv = SANS(int(tam_preco * .3), 700)
    rot = 'nas outras lojas  '; val = 'R$ ' + brl(m)
    wl = d.textlength(rot, font=fl); wv = d.textlength(val, font=fv)
    x = (W - wl - wv) / 2
    d.text((x, y), rot, font=fl, fill=CREME + (235,))
    d.text((x + wl, y - 2), val, font=fv, fill=CREME + (235,))
    yy = y + fv.getmetrics()[0] * .6
    d.line((x + wl - 6, yy + 5, x + wl + wv + 6, yy - 5), fill=(236, 70, 58, 255), width=max(5, tam_preco // 30))
    y2 = y + int(tam_preco * .42)
    fh = SANS(int(tam_preco * .26), 800)
    wh = d.textlength('hoje ', font=fh)
    inteiro = brl(p).split(',')[0]
    wp = d.textlength('R$ ', font=SANS(int(tam_preco * .36), 700)) + d.textlength(inteiro, font=SANS(tam_preco, 900)) + d.textlength(',00', font=SANS(int(tam_preco * .42), 800))
    x2 = (W - wh - wp) / 2
    asc = SANS(tam_preco, 900).getmetrics()[0]
    d.text((x2, y2 + asc * .3), 'hoje', font=fh, fill=LARANJA)
    preco_grande(img, (x2 + wh, y2), p, tam_preco, anchor='l')
    return y2 + asc


def bloco_bolota(img, xy, larg, fala, cta, pose='apontando', tam_b=230, fs=31, seta=True, tam_cta=40):
    """Bolota Braba à esquerda, apontando pro balão com a fala e pro botão de ação à direita."""
    d = ImageDraw.Draw(img, 'RGBA')
    b = bolota(pose)
    b = b.resize((tam_b, int(b.height * tam_b / b.width)), Image.LANCZOS)
    x, y = xy
    cx0 = x + tam_b + 14; cw = larg - tam_b - 14
    f = SANS(fs, 500)
    lin = quebra(d, fala, f, cw - 60, 3)
    lh = fs * 1.28; bh = len(lin) * lh + 40
    hc = tam_cta * 2
    total = bh + 18 + hc
    by0 = y + max(0, (b.height - total) / 2)
    sh = Image.new('L', img.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((cx0, by0 + 8, cx0 + cw, by0 + bh + 8), 28, fill=150)
    img.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle((cx0, by0, cx0 + cw, by0 + bh), 28, fill=CREME)
    d.polygon([(cx0 + 2, by0 + bh * .40), (cx0 - 22, by0 + bh * .55), (cx0 + 2, by0 + bh * .70)], fill=CREME)
    for i, l in enumerate(lin):
        d.text((cx0 + 28, by0 + 20 + i * lh), l, font=f, fill=ESCURO)
    # botão alinhado à esquerda da coluna
    fcta = SANS(tam_cta, 800)
    wcta = d.textlength(cta, font=fcta) + (tam_cta * 1.4 if seta else 0) + tam_cta * 1.6
    chamada(img, (cx0 + wcta / 2, by0 + bh + 18), cta, seta=seta, tam=tam_cta)
    sombra(img, b, x, y, 12, .55)
    img.paste(b, (x, int(y)), b)
    return max(by0 + total, y + b.height)

def story(it, saida):
    # Zona segura do story: topo ~170 px (nome do perfil) e base ~180 px (barra de resposta).
    W, H = 1080, 1920
    cut = Image.open(it['foto_uso']).convert('RGBA') if it.get('foto_uso') else recorte(it['foto'])
    cor = cor_dominante(cut)
    img = fundo(W, H, cor, (W / 2, 1000))
    d = ImageDraw.Draw(img, 'RGBA')
    p, m, eco, pc = conta(it)
    y0 = 160
    if it.get('rel'):
        faixa_relampago(img, y0 - 10, it['rel']); y0 += 70
    topo(img, y0 + 10, it['data'])
    y = gancho(img, y0 + 96, m, p, 200, W)
    economia(img, (W / 2, y + 22), eco, pc)
    heroi(img, cut, (60, y + 110, W - 60, y + 780))
    selo(img, (W - 150, y + 190), it['data'], raio=88)
    y += 780
    f = SER(54)
    lin = quebra(d, it['nome'], f, W - 140, 1)
    d.text((W / 2, y), lin[0], font=f, fill=CREME, anchor='ma')
    if it.get('nota'): prova_social(img, (W / 2, y + 72), it['nota'], it.get('avaliacoes', ''), tam=32)
    d.text((W / 2, y + 168), f"preço visto em {it['data']}, {it.get('hora', '')} · pode mudar", font=SANS(22, 500), fill=CREME + (150,), anchor='ms')
    bloco_bolota(img, (50, y + 186), W - 100, it['fala'], 'toca no link', pose=it.get('pose', 'apontando'), tam_b=280)
    if False: d.text((W / 2, 1790), f"preço visto em {it['data']}, {it.get('hora', '')} · pode mudar", font=SANS(22, 500), fill=CREME + (150,), anchor='ms')
    return salvar(img, saida, f"achado-{it['id']}-story")

def feed(it, saida, rank=None):
    W, H = 1080, 1350
    cut = Image.open(it['foto_uso']).convert('RGBA') if it.get('foto_uso') else recorte(it['foto'])
    cor = cor_dominante(cut)
    img = fundo(W, H, cor, (W / 2, 720))
    d = ImageDraw.Draw(img, 'RGBA')
    p, m, eco, pc = conta(it)
    y0 = 0
    if it.get('rel'):
        faixa_relampago(img, 0, it['rel']); y0 = 64
    topo(img, y0 + 46, it['data'], f'TOP 5 DA SEMANA · #{rank}' if rank else None)
    y = gancho(img, y0 + 108, m, p, 150, W)
    economia(img, (W / 2, y + 14), eco, pc, 34)
    heroi(img, cut, (70, y + 86, W - 70, y + 640))
    selo(img, (W - 130, y + 160), it['data'], raio=76)
    y += 640
    f = SER(48)
    lin = quebra(d, it['nome'], f, W - 120, 1)
    d.text((W / 2, y), lin[0], font=f, fill=CREME, anchor='ma')
    if it.get('nota'): prova_social(img, (W / 2, y + 64), it['nota'], it.get('avaliacoes', ''), tam=28)
    bloco_bolota(img, (60, y + 118), W - 120, it['fala'], 'link na bio', pose=it.get('pose_feed', 'joinha'), tam_b=170, fs=27, seta=False, tam_cta=30)
    d.text((W / 2, H - 22), f"preço visto em {it['data']}, {it.get('hora', '')} · pode mudar", font=SANS(20, 500), fill=CREME + (150,), anchor='ms')
    nome = f"top5-{rank}-{it['id']}" if rank else f"achado-{it['id']}-feed"
    return salvar(img, saida, nome)

def capa_top5(itens, semana, saida):
    W, H = 1080, 1350
    img = fundo(W, H, LARANJA, (W / 2, 820))
    d = ImageDraw.Draw(img, 'RGBA')
    topo(img, 52, '', 'TOP 5 DA SEMANA')
    total = sum(conta(i)[2] for i in itens)
    d.text((W / 2, 140), semana, font=MONO(30), fill=CREME + (200,), anchor='ma')
    degrade_texto(img, (W / 2, 190), 'os 5 que', SERI(150), (CREME, CREME, (220, 205, 180)), anchor='ma')
    degrade_texto(img, (W / 2, 330), 'mais caíram', SERI(150), (LARANJA2, LARANJA, LARANJA3), anchor='ma')
    d.text((W / 2, 510), f'juntos, R$ {total} a menos que a média de outras lojas', font=SANS(36, 500), fill=CREME + (215,), anchor='ma')
    # os 5 em grade (3 em cima, 2 embaixo), cartões levemente tortos
    n = len(itens); CW, CH = 270, 320
    pos = [(0, 0), (1, 0), (2, 0), (.5, 1), (1.5, 1)]
    giros = [-3, 2, -2, 3, -2]
    for k, it in enumerate(itens):
        cut = recorte(it['foto'])
        s = min((CW - 40) / cut.width, (CH - 90) / cut.height)
        c = cut.resize((int(cut.width * s), int(cut.height * s)), Image.LANCZOS)
        card = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((0, 0, CW - 1, CH - 1), 28, fill=(250, 246, 238, 255))
        card.alpha_composite(c, ((CW - c.width) // 2, 18 + (CH - 90 - c.height) // 2))
        cd.text((20, CH - 20), f'#{k + 1}', font=SERI(44), fill=LARANJA3, anchor='ls')
        cd.text((CW - 20, CH - 24), f'−R$ {conta(it)[2]}', font=SANS(30, 800), fill=ESCURO, anchor='rs')
        card = card.rotate(giros[k], resample=Image.BICUBIC, expand=True)
        gx, gy = pos[k]
        cx = 110 + CW / 2 + gx * (CW + 40)
        cy = 590 + CH / 2 + gy * (CH + 34)
        sombra(img, card, cx - card.width / 2, cy - card.height / 2, 16, .55, 6, 14)
        img.paste(card, (int(cx - card.width / 2), int(cy - card.height / 2)), card)
    d.text((W / 2, H - 50), 'arrasta pro lado  →', font=SANS(32, 700), fill=CREME, anchor='ms')
    return salvar(img, saida, 'top5-0-capa')

def final_top5(saida):
    W, H = 1080, 1350
    img = fundo(W, H, LARANJA, (W / 2, 620))
    d = ImageDraw.Draw(img, 'RGBA')
    b = bolota('comemorando'); b = b.resize((420, int(b.height * 420 / b.width)), Image.LANCZOS)
    bx = (W - 420) // 2; by = 790 - b.height
    sombra(img, b, bx, by, 16, .55, 8, 14); img.paste(b, (bx, by), b)
    degrade_texto(img, (W / 2, 820), 'salva esse post.', SERI(120), (CREME, CREME, (220, 205, 180)), anchor='ma')
    d.text((W / 2, 980), 'todo dia tem achado novo, conferido contra outras lojas.', font=SANS(36, 500), fill=CREME + (215,), anchor='ma')
    d.text((W / 2, 1040), 'os links estão na bio.', font=SANS(36, 700), fill=LARANJA, anchor='ma')
    topo(img, 52, '', 'TOP 5 DA SEMANA')
    return salvar(img, saida, 'top5-6-final')

def texto_zap(it):
    """3 linhas pro status/grupos: o quê e quanto, a prova, o link."""
    p, m, eco, pc = conta(it)
    l1 = f"🔥 {it['nome']}: R$ {brl(p)} (nas outras lojas a média é R$ {brl(m)})"
    l2 = ((f"⭐ {it['nota']} com {it['avaliacoes']} avaliações · " if it.get('avaliacoes') else f"⭐ {it['nota']} no Mercado Livre · ") if it.get('nota') else '') + f"preço visto {it['data']} {it.get('hora', '')}" + (f", relâmpago até {it['rel'].split()[1]} de {it['rel'].split()[0]}" if it.get('rel') else ', pode mudar a qualquer hora')
    l3 = f"👉 {it.get('link', '[link de afiliado]')}"
    return '\n'.join([l1, l2, l3])

if __name__ == '__main__':
    a = sys.argv[1:]
    if '--jpg' in a:
        FORMATO = 'jpg'; a.remove('--jpg')
    if a and a[0] == '--top5':
        itens = json.load(open(a[1], encoding='utf-8')); saida = a[2]; os.makedirs(saida, exist_ok=True)
        base = os.path.dirname(os.path.abspath(a[1]))
        for it in itens:
            if not str(it['foto']).startswith(('http', '/')): it['foto'] = os.path.join(base, it['foto'])
        semana = itens[0].get('semana', '')
        print(capa_top5(itens[:5], semana, saida))
        for k, it in enumerate(itens[:5]): print(feed(it, saida, rank=k + 1))
        print(final_top5(saida))
    else:
        itens = json.load(open(a[0], encoding='utf-8')); saida = a[1]; os.makedirs(saida, exist_ok=True)
        base = os.path.dirname(os.path.abspath(a[0]))  # foto relativa = relativa ao json
        for it in itens:
            if not str(it['foto']).startswith(('http', '/')): it['foto'] = os.path.join(base, it['foto'])
        for it in itens:
            print(story(it, saida)); print(feed(it, saida))
            open(os.path.join(saida, f"achado-{it['id']}-zap.txt"), 'w', encoding='utf-8').write(texto_zap(it) + '\n')
