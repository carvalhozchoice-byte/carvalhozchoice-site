# -*- coding: utf-8 -*-
"""
Filtro de promoção de verdade pros candidatos de FORA do catálogo (garimpo no Chrome do Ryan:
ofertas do ML pelo maior desconto e as "mais quentes" do Pelando). Roda no GitHub Actions
(garimpo.yml), porque o Buscapé não abre na nuvem do Claude.

Entrada: dados/garimpo/entrada.json, lista de
  {"nome": "Air Fryer Britânia Redstone BFR50 5,5L", "marca": "Britânia", "preco": "239,00",
   "nota": "4,9", "src": "https://www.mercadolivre.com.br/...", "fonte": "ML ofertas" | "Pelando"}
  (preco = preço do ML lido no Chrome do Ryan; nota = nota do anúncio; nome = marca + modelo + tamanho)
Saída: dados/garimpo/resultado.json e resultado.md com PASSA ou o motivo de cada um.

Régua (a mesma dos achados do site):
  1. marca e nota 4,5 ou mais;
  2. média de outras lojas no Buscapé/Zoom (mesmo produto, 3 ofertas de 2 lojas, sem ML/Shopee/marketplace;
     conservadora: a menor entre a média e o menor preço igual de hoje, e é ela que vai no vmed do site)
     com o preço pelo menos 25% (régua do Ryan 22/12, sempre tentando 30%) e R$ 30 abaixo;
  3. preço no menor valor do gráfico do Buscapé (menor preço de cada dia, ~40 dias; +1% de folga).
     Sem gráfico do mesmo produto = sem histórico confiável = não passa.
Uso: python tools/garimpo.py
"""
import datetime as dt
import json
import os
import random
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import media as M  # noqa: E402

PASTA = os.path.join(M.DADOS, "garimpo")
# cor não muda o produto (o mesmo celular em outra cor conta como a mesma oferta na média)
CORES = re.compile(r"\b(preto|preta|branco|branca|azul|azul-claro|verde|cinza|grafite|prata|prateado|dourado|rosa|rosé|lilás|lilas|violeta|vermelho|vermelha|bege|amarelo|marrom|nude|claro|escuro)\b", re.I)


def main():
    agora = dt.datetime.now(M.FUSO)
    hoje = agora.date()
    try:
        entrada = json.load(open(os.path.join(PASTA, "entrada.json"), encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"sem entrada: {e}")
        return
    saida, md = [], [f"# Garimpo {agora:%d/%m %H:%M}: filtro de promoção de verdade", ""]
    for c in entrada[:200]:
        nome, marca = (c.get("nome") or "").strip(), (c.get("marca") or "").strip()
        preco, nota = M.num(c.get("preco")), M.num(c.get("nota"))
        r = {**c, "passa": False}
        prod = {"id": "garimpo", "name": re.sub(r"\s+", " ", CORES.sub(" ", nome)).strip(), "brand": marca, "price": c.get("preco")}
        if not nome or not preco:
            r["motivo"] = "sem nome ou preço"
        elif not marca:
            r["motivo"] = "sem marca"
        elif not nota or nota < 4.5:
            r["motivo"] = "nota abaixo de 4,5 ou sem nota"
        else:
            fonte, hits = M.buscar(M.consulta(nome))
            if not fonte:
                r["motivo"] = f"Buscapé e Zoom não responderam ({hits})"
            else:
                vmed, usadas = M.media_de(prod, hits)
                url, vistos = M.produto_buscape(prod, hits)
                b, bn = (None, 0)
                if url:
                    time.sleep(random.uniform(*M.PAUSA))
                    b, bn = M.historico_buscape(fonte, url, hoje)
                r.update(fonte_lojas=fonte, ofertas=[f"R$ {M.br(u[0])} {u[1]}" for u in usadas[:6]],
                         card=url, cards_vistos=vistos)
                mv = M.num(vmed["v"]) if vmed else None
                if vmed:   # conservador: a menor entre a média e o menor preço igual de hoje (vai pro vmed do site)
                    mv = min([mv] + [u[0] for u in usadas])
                    r["media"] = M.br(mv)
                if b and bn >= M.H90_MIN_DIAS_BUSCAPE:
                    r["menor40"] = M.br(b)
                    r["dias_grafico"] = bn
                if not mv:
                    r["motivo"] = "sem média de outras lojas (precisa 3 ofertas iguais de 2 lojas)"
                elif mv - preco < 30 or (mv - preco) / mv < 0.25:
                    r["motivo"] = f"só {round((mv - preco) / mv * 100)}% (R$ {M.br(mv - preco)}) abaixo da média R$ {r['media']}"
                elif not r.get("menor40"):
                    r["motivo"] = "sem gráfico de preço do mesmo produto no Buscapé (sem histórico confiável)"
                elif preco > b * 1.01:
                    r["motivo"] = f"acima do menor preço do gráfico ({bn} dias): R$ {M.br(b)}"
                else:
                    r["passa"] = True
                    r["motivo"] = (f"{round((mv - preco) / mv * 100)}% abaixo da média R$ {r['media']} e no menor preço"
                                   f" de {bn} dias (menor fora R$ {M.br(b)})")
            time.sleep(random.uniform(*M.PAUSA))
        saida.append(r)
        md.append(f"- {'PASSA' if r['passa'] else 'não'} | {nome} | R$ {c.get('preco')} | {r['motivo']}")
        print(md[-1], flush=True)
    os.makedirs(PASTA, exist_ok=True)
    json.dump({"gerado": agora.strftime("%d/%m %H:%M"), "itens": saida},
              open(os.path.join(PASTA, "resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    md.insert(2, f"{sum(1 for x in saida if x['passa'])} de {len(saida)} passam.")
    open(os.path.join(PASTA, "resultado.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
