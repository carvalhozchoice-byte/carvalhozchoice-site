#!/usr/bin/env python3
"""Entrega a saída de uma rodada (artes, jsons, textos) no branch `saida` do repositório.

    python3 tools/divulgador/entregar.py <pasta-da-rodada> <nome-da-rodada>
    ex.: python3 tools/divulgador/entregar.py /tmp/rodada 2026-12-20-08h

- Rode de dentro do clone do repositório (o remoto `origin` é usado pra empurrar).
- O branch `saida` não é o site: o commit leva [skip ci], então o Cloudflare Pages não constrói nada
  e nenhum workflow do GitHub roda (eles só olham o branch main).
- O branch guarda só as últimas 14 rodadas por data, num commit único (empurrado com --force),
  pra não crescer pra sempre. historico.jsonl (o que foi publicado, usado no Top 5) é mantido.
"""
import datetime, os, shutil, subprocess, sys, tempfile

def git(*a, cwd=None, check=True):
    r = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f'git {" ".join(a)} falhou: {r.stderr.strip()}')
    return r

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    pasta, nome = os.path.abspath(sys.argv[1]), sys.argv[2]
    url = git('remote', 'get-url', 'origin').stdout.strip()
    tmp = tempfile.mkdtemp(prefix='saida-')
    tem = git('ls-remote', '--heads', url, 'saida').stdout.strip() != ''
    if tem:
        git('clone', '--depth', '1', '--branch', 'saida', url, tmp)
    else:
        git('init', '-q', tmp); git('remote', 'add', 'origin', url, cwd=tmp)
    rod = os.path.join(tmp, 'rodadas')
    os.makedirs(rod, exist_ok=True)
    dst = os.path.join(rod, nome)
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(pasta, dst)
    # retenção: 14 dias
    hoje = datetime.date.today()
    for d in os.listdir(rod):
        try:
            dia = datetime.date.fromisoformat(d[:10])
            if (hoje - dia).days > 14: shutil.rmtree(os.path.join(rod, d))
        except ValueError:
            pass
    open(os.path.join(tmp, 'ULTIMA.txt'), 'w').write(nome + '\n')
    leia = os.path.join(tmp, 'LEIA-ME.md')
    if not os.path.exists(leia):
        open(leia, 'w', encoding='utf-8').write(
            '# Saída das rodadas do Carvalhoz Choice\n\nNão é o site. Cada pasta em rodadas/ é uma rodada '
            '(achados.json, fiscal.json, fiscal.md, artes/, zap.txt). Quem publica é a sessão "sobe", no branch main.\n')
    # commit único, empurrado por cima
    git('checkout', '-q', '--orphan', 'novo', cwd=tmp)
    git('add', '-A', cwd=tmp)
    git('-c', 'user.name=Divulgador Carvalhoz', '-c', 'user.email=divulgador@users.noreply.github.com',
        'commit', '-q', '-m', f'[skip ci] saída da rodada {nome}', cwd=tmp)
    git('push', '-q', '--force', 'origin', 'novo:saida', cwd=tmp)
    print(f'entregue: branch saida, rodadas/{nome}')

if __name__ == '__main__':
    main()
