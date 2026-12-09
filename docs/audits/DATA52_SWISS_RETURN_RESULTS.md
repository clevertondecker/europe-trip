# DATA52 — resultados da coleta suíça e paridade REC11 (09/12/2026)

Run 48395464463 aprovado, jobs 148630546367/148630547084/148632414728; artefato final 16328704873 (JSON inspecionado), segmentos 16330676294 e 16330503210. SNCF SHA-256 f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350; suíço dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736, capturados em 09/12 às 20:15 UTC. Ambos os feeds sample_read em 19 e 20/12/2026.

| Data | Base | R62 Lauterbrunnen→Ost | Ost→Basel SBB | Basel→base | Total | Esperas |
|---|---|---|---|---|---|---|
| 19/12 | Mulhouse | 160 16:01–16:24 | ICE 100 16:59–19:00 | TGV 9234 19:33–19:55 | 234 min | 35/33 |
| 19/12 | Strasbourg | 160 16:01–16:24 | ICE 100 16:59–19:00 | TER 96244 20:21–21:39 | 338 min | 35/81 |
| 20/12 | Mulhouse | 168 18:01–18:24 | IC61 984 18:59–21:00 | TER 96250 21:21–21:43 | 222 min | 35/21 |
| 20/12 | Strasbourg | 168 18:01–18:24 | IC61 984 18:59–21:00 | TER 96250 21:21–22:39 | 278 min | 35/21 |

Todos candidatos, não admissão. 19/12 TGV 9234 chega 19:53 no feed suíço, 19:55 no SNCF: preservar divergência. 20/12 amostras compartilham as primeiras duas pernas e o mesmo TER. Verificar publicação dos serviços, permissões/calendário e vínculo exato de cada parada antes de admissão REC06; conexão Basel de 21 min é hipótese editorial de 20 min, não garantia. Nenhuma estimativa para 2027. 41 pernas ferroviárias Sélestat→bases (22 sábado/19 domingo) como contexto; não promovem ônibus 500 sem transferência comprovada.

## CI e ganhos efetivos
HEAD 502d7c3: CI 48395481837 falhou em quatro shards. Testes DATA52 de admissão regional e moradia passaram. Baseline medida: Strasbourg 12/12 idas e 8/12 retornos; Mulhouse 13/13 idas e 9/13 retornos. Moradia DATA26A 7/4; coworking adicional 3/0; tarifas comuns 5. Cobertura bilateral global da cesta pública 131/438 (antes 127). Visual QA e benchmark aprovados. Causa dos testes DATA40A: REC11 _matches_service aceitava apenas current_page apesar da nova captura current_gtfs já validada por REC06. Corrigir com reutilização do validador estrito e teste negativo, não mudar ranking ou classificação de captura independente. C2A mantém checkpoint histórico isolando as quatro novas admissões, não reduz validação live DATA52. Novo HEAD deve passar CI.

## Triagem internacional complementar
Amsterdam: SNCF horários 10/12/2026 (https://www.sncf-connect.com/en-en/train/timetables/amsterdam/strasbourg e https://www.sncf-connect.com/train/horaires/amsterdam/mulhouse) publicados para quinta-feira, não amostra de fim de semana. Alternativa Eurostar/TGV via Paris exige validação da mudança de estação e reserva; não promover. CFL publicou fichas válidas a partir de 13/12/2026 (https://www.cfl.lu/en-gb/timetable/sheets); investigar Ettelbruck→Luxembourg e Luxembourg→França com linha 181 previamente retida. Não há composição integral comprovada de Vianden nesta revisão.
