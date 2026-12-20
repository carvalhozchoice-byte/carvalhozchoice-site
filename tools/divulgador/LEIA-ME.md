# Divulgador do Carvalhoz Choice

Gerador da arte do "achado do dia" (story 1080x1920, feed 1080x1350, texto do Zap e carrossel Top 5 da semana), com o Bolota Braba.

    python3 -m pip install -q -r tools/divulgador/requirements.txt
    python3 tools/divulgador/arte.py --jpg tools/divulgador/exemplo/achados.json /tmp/artes
    python3 tools/divulgador/arte.py --jpg --top5 semana.json /tmp/top5

- Campos de cada achado: veja exemplo/achados.json. `foto` pode ser link (baixa sozinho) ou caminho relativo ao json. `nota`, `avaliacoes`, `rel`, `link`, `pose`, `pose_feed` são opcionais.
- A âncora é sempre a média de OUTRAS lojas (`media`). Economia e % arredondam pra baixo. A faixa de relâmpago só aparece com `rel`.
- Poses do Bolota já recortadas em bolota/*.webp (apontando no story, joinha no feed, comemorando no fim do Top 5).
- Nada aqui mexe no site: são arquivos de apoio. A rotina roda `rodada.py` (Fiscal e achados do catálogo, sem internet) e manda tudo no post; as artes são geradas pela conversa do Ryan a partir do bloco `json top3` (veja ROTINAS.md). `entregar.py` (branch saida) fica de reserva pra quem tiver escrita no repositório.
