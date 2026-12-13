# Diário de bordo do site

Cada IA acrescenta uma linha no topo da lista ao terminar uma rodada (data e hora de SP, IA, o que fez, ids novos e categorias, quantos saíram, commit). Nunca apague as linhas das outras.

Regra do preço anterior: ao conferir, se o preço mudar mais de 1% (pra cima ou pra baixo), antes de salvar ponha `prev` = preço que estava no site e `prevd` = a `date` dele. Até 1% só atualiza o preço. Produto trocado: apague `prev`/`prevd`. Nunca use o riscado (`old`) como `prev`. A arte de compartilhar mostra "caiu X%" quando `prev` é 5% ou mais acima do preço.

- 13/12 13:29 | IA: Claude Duet | falas do Bolota reescritas na voz nova (só pitch/pt; preço na fala via {depor}, aparece só com desconto de 30%+) | 66 falas, ids 01-869 (beleza, literatura) | 0 saíram | commit (ver git log)
- 13/12 13:28 | IA: Claude Duet | falas do Bolota reescritas na voz nova (só pitch/pt; preço na fala via {depor}, aparece só com desconto de 30%+) | 76 falas, ids 81-833 (construcao, moveis, carro) | 0 saíram | commit (ver git log)
- 13/12 13:27 | IA: Claude Duet | falas do Bolota reescritas na voz nova (só pitch/pt; preço na fala via {depor}, aparece só com desconto de 30%+) | 105 falas, ids 84-867 (pet, mercado, casa, achadinhos) | 0 saíram | commit (ver git log)
- 13/12 13:27 | IA: Claude Duet | falas do Bolota reescritas na voz nova (só pitch/pt; preço na fala via {depor}, aparece só com desconto de 30%+) | 77 falas, ids 08-872 (perfumes) | 0 saíram | commit (ver git log)
- 13/12 13:27 | IA: Claude Duet | falas do Bolota reescritas na voz nova (só pitch/pt; preço na fala via {depor}, aparece só com desconto de 30%+) | 111 falas, ids 21-844 (tênis, calçados) | 0 saíram | commit (ver git log)
- 13/12 13:26 | IA: Claude Duet | falas do Bolota reescritas na voz nova (só pitch/pt; preço na fala via {depor}, aparece só com desconto de 30%+) | 162 falas, ids 04-873 (moda, roupas, acessórios, relógios) | 0 saíram | commit (ver git log)
- 13/12 12:48 | IA: Claude Duet | arte de compartilhar: 3 estilos novos no story.js (Escorregador, padrão; Remarcação; Painel), com "último preço registrado → agora, caiu X%" quando houver queda de 5% ou mais; Vitrine e Tela de bloqueio seguem como opção; botões de estilo quebram linha no celular; SV 8 | sem ids novos | 0 saíram | commit (ver git log)
- 13/12 12:34 | IA: Claude Duet | preço anterior refeito pelo histórico do git: `prev` = último preço registrado diferente do atual (variação de até 1% conta como mesmo preço) e campo novo `prevd` (DD/MM em que esse preço foi visto); 307 itens com prev, 123 com queda (29 alegações de queda que não batiam com o histórico corrigidas) | sem ids novos | 0 saíram | commit 9eb3745
- 13/12 12:01 | IA: Claude Duet | fim dos 10 relâmpagos das 11h59 relidos: 237, 400 e 429 com relâmpago novo até 23:59; 187, 297 e Asics 334/336-339 atualizados (cupom nos Asics) | sem ids novos | 0 saíram | commit (ver git log)
- 13/12 11:35 | IA: Claude Duet | site se atualiza sozinho: ao abrir ou voltar pro site confere /api/v (resumo do index.html) e recarrega no mesmo ponto se mudou; no modo app, puxar a tela pra baixo recarrega | sem ids novos | 0 saíram | commit 628d22e
