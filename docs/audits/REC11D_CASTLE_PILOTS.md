# REC11D — revisão dos três pilotos Haut-Koenigsbourg

PR empilhado sobre REC11B/C, fase inicial. Não altera REC10, REC06, UI, ranking, orçamento ou os dados oficiais.

Artefato original [15428224083](https://github.com/clevertondecker/europe-trip/actions/runs/46524160446/artifacts/15428224083), relatório SHA-256 7d1ff77caaf0bb33a306e3cc5f74540d47a5461a899858dc3da8a554fa13d7bb verificado novamente. Feed Fluo integrado, amostra de sábado 05/12/2026. O relatório declara SHA-256 do GTFS bruto 3e6e00b4dfa0a927cd47955c8f597cb8563c682e971fe87fd3b7a934f79063c0; o ZIP do artefato contém apenas JSON, não o GTFS original.

| Origem | Ida integral publicada na amostra | Trocas | Esperas |
|---|---:|---:|---|
| Offenburg | 140 min | 2 | 39 e 22 min |
| Saint-Louis | 113 min | 1 | 32 min |
| Saverne | 131 min | 2 | 31 e 22 min |

O ônibus 500 sai de Sélestat Gare às 12:25 e chega ao Château às 12:55, conforme tabela documentada no DATA39B. O coletor original filtra serviços ativos no calendário, rotas públicas, pickup/drop-off permitidos, frequências não expandidas e transferências dirigidas revisadas. O relatório mantém IDs, horários, sequências e esperas, mas não conserva os registros brutos de calendário e acesso de cada parada. As transferências de 20 minutos são hipóteses, não garantia.

## Reproduzir

Extraia data39b-candidates.json do ZIP original e rode:

`python -m tools.audit_rec11d_pilots /path/data39b-candidates.json`

Opcionalmente, se o GTFS bruto original estiver disponível:

`python -m tools.audit_rec11d_pilots /path/data39b-candidates.json --raw-gtfs /path/original.zip`

O segundo comando exige hash idêntico e reutiliza o coletor existente. Não substitui a amostra por GTFS atualizado. O replay do relatório por si só não confirma operação nem independência das fontes ferroviárias. Testes sintéticos não substituem a revisão do artefato.

## Pendências antes de admitir

- Reproduzir o GTFS original ou coletar uma nova amostra oficial datada com evidências de calendário/acesso retidas, sem reescrever o histórico.
- Examinar restrições escolares/sazonais, transferências, conflitos materiais e a diferença entre tabelas externas de datas distintas.
- Definir a admissão indicativa mínima com o seletor canônico do REC10; nenhuma promoção automática a partir do relatório.
- Verificar baseline 249 documentados/238 utilizáveis, e somente após admissão demonstrada medir o ganho potencial de três pares (241 utilizáveis). Não confirmar retorno, tarifa ou operação em 2027.

Esta fase inicial mantém a cobertura oficial em 238/374.

## Nova coleta direcionada

O merge do REC11B/C foi incorporado com árvore idêntica à versão aprovada, e o PR foi redirecionado à main. O workflow advisory REC11D coleta o GTFS oficial Fluo para a mesma data de serviço (05/12/2026) e registra hash, data de captura, registros de trips/routes, calendário/exceções e stop_times de embarque/desembarque, preservando os dados históricos. Se o feed mudou, a saída é uma nova observação e não uma reprodução da original. Compara identidade das pernas e explicita pares não reproduzidos. Nenhuma promoção automática.

Fontes complementares consultadas em 30/11/2026: https://www.haut-koenigsbourg.fr/les-actualites/la-navette-du-haut-koenigsbourg-infos-2026/ confirma o serviço turístico público da linha 500; https://www.ter.sncf.com/grand-est/trajet-strasbourg-selestat e https://www.ter.sncf.com/grand-est/trajet-saverne-strasbourg confirmam o caráter público das ofertas TER, mas não confirmam os horários exatos da data de amostra. A pesquisa SNCF Connect expõe tabela de 01/12, não a de 05/12; não deve ser usada como corroboração exata. Permanecem pendentes evidência da coleta direcionada e análise de conflitos/restrições.
