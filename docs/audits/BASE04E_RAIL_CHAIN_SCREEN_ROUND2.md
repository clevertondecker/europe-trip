> **SUPERADO pela rodada 3:** a reprodução conservadora encontrou 67 relações direcionais e 31 novas pistas de ida. Os quatro exemplos de Paris da rodada 2 não passaram no filtro reproduzido; não utilizar como resultados confirmados. Ver BASE04E_RAIL_REPLAY_ROUND3.md e o novo manifesto.

# BASE04E — Rodada 2: triagem de cadeias ferroviárias retidas
2026-12-16. Inventário [workflow 49812677492](https://github.com/clevertondecker/europe-trip/actions/runs/49812677492) passou; teste de escopo, replay BASE04D explícito/padrão e paridade 34 confirmados. No núcleo 150 pares, 13 já avaliáveis, 98 com intercâmbio a resolver, 25 com cadeia a validar, 13 sem amostra padrão em uma direção, 1 multimodal.

Recuperados os ZIPs SNCF 16826833965 e Fluo 16827935799 da coleta 49427759024. SHA256 conferidos contra manifesto BASE04A. Processamento local exploratório: cruzar chaves exatas de data, cidades, UIC de estações TER/TGV, número comercial, partida e chegada; validar linhas do calendário, stop_times, embarque/desembarque, sequência, route_type, exclusão de CTE/frequências, descartar duplicidades ambíguas. Combinar até duas pernas distintas na mesma estação reconciliada (parent_station e nome, UIC comum), espera editorial 20–120 min, sem regra explícita conflitante ou repetição da trajetória de hubs. Janela de saída 06–12/15–22, mesma data, sem extrapolar a oferta. Interseções de segmentos brutos: 1.030 sábado, 833 domingo, 1.259 terça, antes do filtro adicional de nomes e cadeia. A triagem encontrou 74 relações direcionais com algum candidato no núcleo 30, incluindo diretas já conhecidas; 35 novos pares de ida sem cobertura REC10 de baseline. Não são evidências qualificadas. A busca é conservadora, limita segmentos exportados e rejeita inconsistência/duplicatas, não prova ausência de retorno. Ausência de Châtenois esperada pelo recorte ferroviário. Duas publicações do mesmo operador, não fontes independentes.

| Cidade | Novas pistas de ida | Exemplos de tempo decorrido, sujeitos a revisão |
|---|---:|---|
| Benfeld | 9 | Paris 147 min, Haguenau 74, Offenburg 75 |
| Brumath | 8 | Paris 152, Haguenau 57, Colmar 74 |
| Rouffach | 8 | Paris 179, Belfort 83, Haguenau 106 |
| Barr | 10 | Paris 171, Colmar 79, Haguenau 95 |
| Châtenois | 0 | Investigar ônibus Fluo P811 e transferência à gare Sélestat |
| Total | 35 | Todas preliminares |

Arquivo de triagem [base04e_rail_chain_screen_round2_2026_12.json](base04e_rail_chain_screen_round2_2026_12.json) lista data, serviço, hub e tempo decorrido para reproduzir a revisão. Não substituir amostras BASE04B nem alterar REC06. Próximos passos: extrair linhas brutas completas de cada perna, consolidar identificadores/estações, verificar regras gerais e específicas de transferência, comparar com validadores REC06 de composição, registrar somente cadeias com proveniência e testes; nova busca dirigida de retornos e feeder de Châtenois. A triagem local não é pipeline de admissão e não está ainda automatizada no repo; antes de usar em produção, reproduzir em script testado e preservar capturas completas. Zero novos dados oficiais, zero novas consultas externas, zero despesas.
