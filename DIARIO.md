# Diário de bordo do site

Cada IA acrescenta uma linha no topo da lista ao terminar uma rodada (data e hora de SP, IA, o que fez, ids novos e categorias, quantos saíram, commit). Nunca apague as linhas das outras.

- 13/12 13:05 | IA: Claude Duet | preço anterior refeito pelo histórico do git: `prev` = último preço registrado diferente do atual (variação de até 1% conta como mesmo preço) e campo novo `prevd` (DD/MM em que esse preço foi visto); 307 itens com prev, 123 com queda (29 alegações de queda que não batiam com o histórico corrigidas) | sem ids novos | 0 saíram | commit (ver git log)
- 13/12 12:01 | IA: Claude Duet | fim dos 10 relâmpagos das 11h59 relidos: 237, 400 e 429 com relâmpago novo até 23:59; 187, 297 e Asics 334/336-339 atualizados (cupom nos Asics) | sem ids novos | 0 saíram | commit (ver git log)
- 13/12 11:35 | IA: Claude Duet | site se atualiza sozinho: ao abrir ou voltar pro site confere /api/v (resumo do index.html) e recarrega no mesmo ponto se mudou; no modo app, puxar a tela pra baixo recarrega | sem ids novos | 0 saíram | commit 628d22e
