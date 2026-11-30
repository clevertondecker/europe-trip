# REC11D — admissão indicativa dos três pilotos Haut-Koenigsbourg

## Evidências e decisão

Baseline congelada DATA39A (PR #308/#309): 249 documentados, 238 utilizáveis, 374 pares. O histórico DATA39B permanece inalterado. A nova coleta oficial do dia 30/11/2026 recuperou os três candidatos para sábado 05/12/2026. `unresolved_pairs=[]`. Comparação dos objetos completos de candidato dos dois artefatos: 3/3 idênticos, inclusive conexões. Não há conflito material identificado na mesma data/serviço. As tabelas externas de outras datas não são corroboração exata.

- [Artefato histórico 15428224083](https://github.com/clevertondecker/europe-trip/actions/runs/46524160446/artifacts/15428224083): SHA-256 do JSON 7d1ff77caaf0bb33a306e3cc5f74540d47a5461a899858dc3da8a554fa13d7bb.
- [Coleta REC11D 46539590839 / artefato 15435582473](https://github.com/clevertondecker/europe-trip/actions/runs/46539590839/artifacts/15435582473): SHA-256 do JSON ce9222ba1cfd3dff9b20c9bc10a1d7381ededd6bc7a97d2f5d204cd15c977499.
- Ambos registram GTFS Fluo integrado SHA-256 3e6e00b4dfa0a927cd47955c8f597cb8563c682e971fe87fd3b7a934f79063c0. A coleta nova registra trips/routes e stop_times de embarque/desembarque, com exceções de inclusão de serviço no calendário em 05/12. O coletor existente filtra tipos públicos, frequências não expandidas, acesso e conexões; foram conferidos os IDs e permissões registrados.
- Inventário de estações e regra dirigida de transferência do relatório histórico com mesmo hash. Sélestat: IDs ferroviário e de ônibus distintos, ambos parent ST:8637, coordenadas publicadas próximas, regra dirigida do trem ao ônibus tipo 0. O coletor rejeita regras proibidas ou específicas conflitantes e aplica piso hipotético de 20 min. Strasbourg: mesma parada ferroviária; piso de 20 min e permissões verificadas pelo coletor. Não há garantia de transferência.
- Linha 500 Sélestat Gare 12:25 → Château 12:55 coincide com a tabela oficial citada no DATA39B (05/12 está no calendário). Acesso público da naveta e TER, sem alegação de fonte independente.

| Origem | Partida | Chegada | Duração | Esperas | Decisão |
|---|---|---|---:|---|---|
| Saint-Louis | 11:02 | 12:55 | 113 min | 32 min | B |
| Saverne | 10:44 | 12:55 | 131 min | 31 / 22 min | B |
| Offenburg | 10:35 | 12:55 | 140 min | 39 / 22 min | B |

Offenburg substitui a referência inconclusiva de 148 min da Rome2Rio (original e revisão preservados no snapshot DATA37, baseline DATA39A). Uma oferta diferente de trem+táxi e um valor antigo não reproduzido não contradizem o serviço oficial exato do dia 05/12.

## Integração e reprodução

`data/rec11d_multimodal_evidence_2026_11.json` retém os cinco serviços, sete paradas, exceções de calendário, regra dirigida e três jornadas, sem armazenar o GTFS completo. É uma projeção mínima revisada dos dois artefatos, não cópia literal do ZIP; inclui hashes e IDs para rastreabilidade. Permissões/horários provêm da coleta nova, localização/regra de transferência do relatório histórico. Não conserva o arquivo transfers.txt integral nem demonstra ausência de todas as restrições fora da amostra; essa filtragem foi executada pelo coletor. Os artefatos temporários não são dependência do motor. O código temporário de coleta e o workflow de branch foram removidos após sucesso; permanecem acessíveis no commit 1bb57305dcaf73eb23b4d43d10440ac9518d2460. O coletor DATA37/DATA39B continua disponível.

REC06 recebe o tipo `official_dated_multimodal`, duração de serviço e amostra datada (não mínimo). O contrato valida a evidência retida no carregamento. REC10 admite pelo seletor canônico de jornada integral, sem alterar critérios, pesos ou prioridades. REC11B/C reconhece B e uso indicativo, jamais amostra exclusivamente ferroviária. A ausência de segunda fonte não impede B. UI e orçamento inalterados.

`PYTHONPATH=tests:. python -m unittest test_rec11d_pilots -v` valida a amostra retida e sua correspondência com o manifesto histórico, rejeita calendário cancelado, restrições de embarque/desembarque, horários e identidade incompatíveis, direção/proibição de transferência, margem insuficiente e endpoints divergentes. O teste de impacto usa projeções reais com overlay congelado e live, com e sem Paris imperdível. Testes históricos de DATA34/39A passam a consultar a baseline congelada, sem enfraquecer asserções anteriores.

## Impacto esperado até conclusão do CI

249→252 documentados, 238→241 utilizáveis, 63,64%→64,44%. Offenburg e Saverne 8→9/11, Saint-Louis 7→8/11; Saint-Louis também ganha uma opção até 120 min. REC11A projetou todas como promissoras antes e depois. REC11D_IMPACT confirma a comparação real no CI, não apenas a hipótese. Sem alteração de outras rotas ou critérios; sem mínimo geral, retorno, tarifa, disponibilidade, garantia de conexão ou operação em 2027.
