#!/usr/bin/env python3
"""Rodada do time (Fiscal + achados do catálogo), só com os dados do repositório, sem internet e sem gravar no GitHub.

    python3 tools/divulgador/rodada.py [--domingo] [--tarde] [--saida /tmp/rodada]

Lê index.html (const P), dados/medias.json e dados/marcados.json e escreve na pasta de saída:
  fiscal.json / fiscal.md  -> o que conferir no Chrome do Ryan (sem brecha)
  catalogo.json            -> achados do próprio catálogo que passam no filtro do post
  resumo.txt               -> contagens pra rotina usar no post
Também imprime o resumo no terminal.

Filtro do achado (post): preço do ML confirmado há até 36h, média de OUTRAS lojas de até 7 dias
(a menor entre a do site e a automática), queda >= 25% (desde 22/12; os de 30%+ vêm primeiro) e >= R$ 30, área de uso amplo, até R$ 800.
Desde 22/12 também (promoção de verdade): marca no produto, nota 4,5 ou mais no anúncio, e preço no
MENOR valor dos últimos 90 dias (campo h90 do dados/medias.json, gravado pelo robô com o gráfico do
Buscapé + nosso histórico; até 3 dias de idade). Sem h90 = sem histórico confiável = não é achado.
"""
import datetime as dt, json, os, re, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FUSO = dt.timezone(dt.timedelta(hours=-3))
AREAS_POST = {'mercado', 'pet', 'beleza', 'casa', 'achadinhos', 'brinquedos', 'tech', 'perfumes',
              'construcao', 'esporte', 'natal', 'carro', 'smartphone', 'cristão', 'literatura', 'tênis', 'calcado'}
AREAS_AMPLAS = {'mercado', 'pet', 'beleza', 'casa', 'achadinhos', 'brinquedos', 'tech', 'perfumes'}

def num(v):
    try: return float(str(v).replace('R$', '').replace('.', '').replace(',', '.').strip())
    except Exception: return None

def br(v): return f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

def quando(dm, hm, agora):
    """'20/12' + '00:40' -> datetime em SP (ano certo na virada)."""
    if not dm: return None
    try:
        d, m = map(int, dm.split('/')[:2]); h, mi = map(int, (hm or '00:00').replace('h', ':').split(':')[:2])
        t = dt.datetime(agora.year, m, d, h, mi, tzinfo=FUSO)
        if t > agora + dt.timedelta(days=2): t = t.replace(year=agora.year - 1)
        return t
    except Exception:
        return None

def dias(dm, agora):
    t = quando(dm, '12:00', agora)
    return None if t is None else (agora - t).days

def media_valendo(p, auto, agora):
    """Menor média de outras lojas com até 7 dias (site e automática)."""
    vs = []
    for m in (p.get('vmed'), auto):
        if isinstance(m, dict) and num(m.get('v')) and dias(m.get('d'), agora) is not None and dias(m.get('d'), agora) <= 7:
            vs.append((num(m['v']), m))
    return min(vs, key=lambda x: x[0]) if vs else (None, None)

def nota_de(desc):
    m = re.search(r'nota (\d,\d)(?: com ([^.,]*?) avalia)?', desc or '')
    if not m: return None, None
    av = (m.group(2) or '').strip()
    av = re.sub(r'^mais de ', '+', av)
    return m.group(1), av or None

def fonte_de(m):
    f = (m or {}).get('f') or ''
    if 'auto' in f or 'Buscap' in f: return 'Buscapé'
    return f.split(',')[0].strip() or 'outras lojas'

def foto_de(p):
    k = p.get('img') or ''
    for ext in ('.webp', '.jpg', '.png'):
        if os.path.exists(os.path.join(RAIZ, 'img', k + ext)): return f'img/{k}{ext}'
    return None

def main():
    a = sys.argv[1:]
    domingo = '--domingo' in a; tarde = '--tarde' in a
    saida = a[a.index('--saida') + 1] if '--saida' in a else '/tmp/rodada'
    os.makedirs(saida, exist_ok=True)
    agora = dt.datetime.now(FUSO)
    s = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read()
    P = json.loads(re.search(r'^const P=(\[.*\]);$', s, re.M).group(1))
    medias = json.load(open(os.path.join(RAIZ, 'dados', 'medias.json'), encoding='utf-8'))
    marc = json.load(open(os.path.join(RAIZ, 'dados', 'marcados.json'), encoding='utf-8'))
    porid = {p['id']: p for p in P}

    # ---------------- Fiscal
    lista, vistos = [], set()
    def add(pid, motivo, grupo):
        if pid in vistos or pid not in porid: return
        vistos.add(pid); p = porid[pid]
        t = quando(p.get('date'), p.get('hora'), agora)
        mv, _ = media_valendo(p, medias.get(pid), agora)
        lista.append({'grupo': grupo, 'id': pid, 'nome': p.get('name'), 'motivo': motivo, 'site': p.get('price'),
                      'media': br(mv) if mv else None, 'conferido': t.strftime('%d/%m %H:%M') if t else None,
                      'horas': round((agora - t).total_seconds() / 3600) if t else None, 'src': p.get('src')})
    for it in marc.get('acima', []): add(it['id'], it.get('motivo', 'acima da média de fora'), 'acima')
    for it in marc.get('mudou', []): add(it['id'], it.get('motivo', 'média ou ML mudou'), 'mudou')
    for p in P:
        if p.get('rel'): add(p['id'], f"relâmpago até {p['rel']}", 'relampago')
    for p in P:
        if p.get('cupom'): add(p['id'], 'tem cupom no anúncio', 'cupom')
    for it in marc.get('vencendo', []): add(it['id'], it.get('motivo', '60h ou mais sem confirmação'), 'vencendo')
    if not tarde:
        velhos = []
        for p in P:
            t = quando(p.get('date'), p.get('hora'), agora)
            h = 9999 if t is None else (agora - t).total_seconds() / 3600
            if domingo or h > 36: velhos.append((-h, p['id']))
        for _, pid in sorted(velhos):
            add(pid, 'conferência da semana' if domingo else 'rodízio: mais de 36h sem conferência', 'semana' if domingo else 'rodizio')
    grupos = {}
    for it in lista: grupos[it['grupo']] = grupos.get(it['grupo'], 0) + 1
    json.dump({'gerado': agora.strftime('%d/%m %H:%M'), 'robo': marc.get('gerado'), 'grupos': grupos, 'itens': lista},
              open(os.path.join(saida, 'fiscal.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    nomes = {'acima': 'Acima da média de fora', 'mudou': 'Média ou ML mudou', 'relampago': 'Relâmpago',
             'cupom': 'Com cupom', 'vencendo': 'Vencendo (60h+)', 'rodizio': 'Rodízio (mais de 36h)', 'semana': 'Catálogo inteiro (domingo)'}
    md = [f"# Fiscal {agora.strftime('%d/%m %H:%M')} — {len(lista)} itens (robô: {marc.get('gerado')})", '']
    for g in nomes:
        its = [i for i in lista if i['grupo'] == g]
        if not its: continue
        md.append(f'## {nomes[g]} ({len(its)})')
        for i in its:
            md.append(f"- [{i['id']}] {i['nome']}: site R$ {i['site']}" + (f", média R$ {i['media']}" if i['media'] else '') +
                      (f", conferido {i['conferido']}" if i['conferido'] else '') + f" — {i['motivo']}")
        md.append('')
    open(os.path.join(saida, 'fiscal.md'), 'w', encoding='utf-8').write('\n'.join(md))

    # ---------------- Achados do catálogo (dados já confirmados)
    achados = []
    barrados = {'sem marca': 0, 'sem nota 4,5+': 0, 'sem histórico confiável': 0, 'acima do menor de 90 dias': 0}
    for p in P:
        if p.get('store') != 'Mercado Livre' or p.get('area') not in AREAS_POST or p.get('raul') or p.get('imp'): continue
        if p.get('trava'): continue
        t = quando(p.get('date'), p.get('hora'), agora)
        if t is None or (agora - t).total_seconds() > 36 * 3600: continue
        if p.get('rel'):
            fim = quando(*p['rel'].split()[:2], agora) if ' ' in p['rel'] else None
            if fim is None or fim < agora: continue   # relâmpago vencido: preço não vale mais
        pr = num(p.get('price')); mv, mref = media_valendo(p, medias.get(p['id']), agora)
        if not pr or not mv or pr > 800: continue
        eco = mv - pr; pc = eco / mv
        if eco < 30 or pc < .25: continue
        nota, aval = nota_de(p.get('desc'))
        if not (p.get('brand') or '').strip():
            barrados['sem marca'] += 1; continue
        if not nota or num(nota) < 4.5:
            barrados['sem nota 4,5+'] += 1; continue
        h90 = (medias.get(p['id']) or {}).get('h90') or {}
        ref90 = num(h90.get('r'))
        if not ref90 or dias(h90.get('d'), agora) is None or dias(h90.get('d'), agora) > 3:
            barrados['sem histórico confiável'] += 1; continue
        if pr > ref90 * 1.01:
            barrados['acima do menor de 90 dias'] += 1; continue
        achados.append({'id': p['id'], 'nome': p.get('name'), 'preco': p.get('price'), 'media': br(mv),
                        'media_fonte': fonte_de(mref),
                        'nota': nota, 'avaliacoes': aval, 'foto': foto_de(p), 'fala': p.get('pitch'),
                        'data': t.strftime('%d/%m'), 'hora': t.strftime('%Hh%M'),
                        'rel': p.get('rel'), 'link': p.get('url'), 'area': p.get('area'),
                        'economia': round(eco, 2), 'queda': round(pc * 100), 'ampla': p.get('area') in AREAS_AMPLAS,
                        'menor90': br(ref90), 'menor90_fonte': h90.get('f')})
    achados.sort(key=lambda x: (x['queda'] < 30, not x['ampla'], -x['economia']))   # 30%+ sempre primeiro
    json.dump(achados, open(os.path.join(saida, 'catalogo.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    txt = [f"Fiscal: {len(lista)} itens (" + ', '.join(f'{nomes[g].split(" (")[0].lower()} {n}' for g, n in grupos.items()) + ')',
           f"Achados do catálogo que passam no filtro: {len(achados)}",
           "Barrados pelo filtro de promoção de verdade (já 25% e R$ 30 abaixo da média): "
           + (', '.join(f'{k} {v}' for k, v in barrados.items() if v) or 'nenhum')]
    for x in achados[:8]:
        txt.append(f"- [{x['id']}] {x['nome']}: R$ {x['preco']} (outras lojas R$ {x['media']}, -R$ {int(x['economia'])}, {x['queda']}%)")
    open(os.path.join(saida, 'resumo.txt'), 'w', encoding='utf-8').write('\n'.join(txt) + '\n')
    print('\n'.join(txt))

if __name__ == '__main__':
    main()
