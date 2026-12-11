# DATA54 — piloto Transitous, lote manual 1

Origem: arquivo fornecido pelo usuário `data54-transitous-lote1.zip`, seis respostas JSON da API https://api.transitous.org/api/v6/plan (https://transitous.org/). SHA256 ZIP: da4154b714ec08aa3e032a7b9a0baa5f081630995d42b0547714dd44c4eb802a. Consulta solicitada para 20/12/2026, janela 10800 s, realtimeMode OFF, coordenadas de estações. As respostas têm requestParameters vazio; o arquivo permite verificar pontos e horários retornados, não reconstituir independentemente todos os parâmetros HTTP. 34 itinerários transitários, não incluindo array direct. Não persistir geometria/JSON integral neste documento; manter arquivo original para rechecagem.

## Seleção de candidatos

Menor duração total de itinerário ferroviário retornado, excluindo ônibus e tram; WAB aparece como FUNICULAR no roteador, agência Wengernalpbahn. Não representa mínimo geral nem operação confirmada. Horário CET, amostra de domingo. Duração total inclui caminhadas inicial/final; duração entre estações exclui apenas essas duas caminhadas, preservando esperas/transferências intermediárias.

| Par | JSON / índice zero-based | Total min | Estação a estação min | Horário estação a estação | Serviços | Esperas min |
|---|---|---:|---:|---|---|---|
| Saint-Louis → Wengen | saint_louis_wengen.json / 3 | 184 | 179 | 09:42–12:41 | TER 96115 / IC61 965 / R62 159 / WAB 359 | 8,5,4 |
| Sélestat → Lauterbrunnen | selestat_lauterbrunnen.json / 1 | 228 | 225 | 08:11–11:56 | TER 96209 / IC61 615 / R62 157 | 22,6 |
| Sélestat → Wengen | selestat_wengen.json / 1 | 245 | 240 | 08:11–12:11 | TER 96209 / IC61 615 / R62 157 / WAB 357 | 22,6,4 |
| Wengen → Belfort | wengen_belfort.json / 3 | 266 | 261 | 17:11–21:32 | WAB 366 / R62 166 / IC81 831 / IC6 982 / TER 96242 / TER 830436 | 6,5,8,21,12 |
| Belfort → Wengen | belfort_wengen.json / 4 | 271 | 266 | 08:45–13:11 | TER 895009 / TGV 9203 / EC 63 / RE9 4220 / R62 161 / WAB 361 | 48,4,3,8,4 |
| Wengen → Metz | wengen_metz.json / 2 | 325 | 320 | 17:41–23:01 | WAB 368 / R62 168 / IC61 632 / TER 96140 / TGV 9896 | 6,5,9,3 |

Belfort outbound selecionado começa Belfort-Ville, com transferência pedestre Méroux → Belfort-Montbéliard TGV, não estação inicial TGV. Retorno selecionado termina Belfort-Ville. Alternativa Wengen→Metz índice 0: 15:11–21:09, 358 min entre estações (363 total), via Bern e Strasbourg; esperas 6,5,8,21,42 min. Mais longa, mas evita transbordo de 3 min em Mulhouse. Não afirmar viabilidade de bate-volta.

## Rastreabilidade e bloqueios

Todos os trechos motorizados dos seis candidatos têm scheduled=true e realTime=false. O roteador retorna identificadores de trips, stops, agências e localizadores source. Ex.: TER 96209 (SNCF NeTEx) `fr_horaires-sncf.netex.zip/sncf_netexfr_20261208_2108.xml:621352677:621352677`; R62 157 (Swiss GTFS) `ch_opentransportdataswiss27.gtfs.zip/stop_times.txt:107501:107505`. Fontes das demais pernas incluem SNCF NeTEx, Swiss GTFS e Trenitalia GTFS. Não são fontes independentes por usar outro roteador.

SHA256 dos JSON:
- saint_louis_wengen: c9f11977c27ffb3d30399988f5ae2e8d91363f0c90426e75eb1cc3009986bdc2
- selestat_lauterbrunnen: 19d9605dcee87bf8482f16a858288b0dd0575928a30558e56b9a4b1b9be221f3
- selestat_wengen: 22b9153128a5fb2acd2399b62acf36fc6885221eb860629cd914c0d7628163e0
- wengen_belfort: 2c26c53b169bf7c6b0e9713ecf88ed51f234563e340dc86bf16d962b7d2d0623
- belfort_wengen: 6f5939486e7aa53ce04c31e6586db290124790363cf4f21e2064f3a2f34d8f8b
- wengen_metz: 90c83f23518b40f75bbfb1e5a23bef8ff6e439d42efe1299d042cd755c87bea4

Nenhum dos seis candidatos passa integralmente no limiar editorial de 20 min entre serviços usado pelas composições atuais. Alguns também excedem o limite de pernas dos validadores históricos. Não reduzir o limiar para admitir resultados. Verificar calendário, regras direcionais de transferência e permissões de embarque/desembarque nos feeds, ou documentar amostras do roteador em categoria distinta com critérios explícitos. Sem preço, retorno pós-passeio confirmado, operação ou validade 2027. promotion_count=0. A pesquisa manual resolveu a descoberta de candidatos, não a admissão no catálogo.
