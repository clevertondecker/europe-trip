# DATA52 — revisão de admissibilidade multimodal (10/12/2026)

## Haut-Koenigsbourg: domingo 20/12/2026
Ficha oficial L500, https://www.haut-koenigsbourg.fr/media/gduhsbbx/chateau-haut-koenigsbourg-ligne-500-fh-2026-web.pdf, p.1 física, calendário laranja de inverno 07/11/2026–03/01/2027; 20/12 incluído. Château 15:35 → Sélestat Gare SNCF 16:05. A própria ficha declara correspondência possível com TER Fluo, não uma garantia. Fonte institucional https://mussig.fr/intercommunalite/transports/ e estação https://www.garesetconnexions.sncf/fr/gares-services/selestat/intermodalites corroboram a identidade física; não há stop_id rodoviário vinculado por regra GTFS direcional na captura.

Extração adicional de registros originais: workflow 48568756503, artefato SNCF 16414814699, ZIP SHA-256 816e84c34367f0a449b6f1a5bed18b6977a50a1f229e08d28b87a5911bd8261e, feed SHA-256 f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350. Mesma edição de feed, não observação independente.
- TER 96227: OCESN96227F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:85000109:6:1738:20261220; service 000161; Sélestat seq 1 16:41 → Mulhouse seq 3 17:14.
- TER 96262: OCESN96262F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:1739:20261220; service 001244; Sélestat seq 4 17:19 → Strasbourg seq 5 17:39.
- Ambos services têm exception_type=1 em 20261220, nenhum frequency template; rota FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:, agência 1187, tipo 2. Pickup 0 nas origens e dropoff 0 nos destinos; StopPoint:OCETrain TER-87214056, parent StopArea:OCE87214056, location_type 0. Destinos StopPoint:OCETrain TER-87182063 e StopPoint:OCETrain TER-87212027.
- Esperas de 36 e 74 min; duração documental 99 e 124 min, uma troca. Nenhuma regra publicada de transferência no recorte SNCF. Não extrapolar calendário de inverno para outono 2027.

## Vianden: domingo 20/12/2026, alternativa sem OUIGO
Artefatos 16411424889 (LU, feed ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1) e 16412748264 (SNCF, mesmo feed acima); workflow 48562761271. UTC+1. Registros de origem/destino conferidos, pickup 0 na origem e dropoff 0 no destino em todos os cinco serviços; nenhum frequency template.
| Serviço | Trip ID | Service | Origem / seq / partida | Destino / seq / chegada |
|---|---|---|---|---|
| 181 | 24907564 | 519 | 000130301006 / 12 / 16:36:30 | 000140701053 / 32 / 17:03:30 |
| RB03542 | 24978652 | 192 | 000140701022 / 1 / 17:28:00 | 000200405060 / 12 / 18:08:00 |
| TER88534 | OCESN88534F1187_F:TER:FR:Line::6c285671-9f9c-44db-80ac-068653b4e95a::82001000:87141002:10:2010:20270530 | 009825 | StopPoint:OCETrain TER-82001000 / 0 / 18:39:00 | StopPoint:OCETrain TER-87192039 / 6 / 19:28:00 |
| TER830319 | OCESN830319F1187_F:TER:FR:Line::D3E2AC70-911E-45D3-BE45-9A2F846681A9::87192039:87212027:6:2212:20270530 | 005102 | StopPoint:OCETrain TER-87192039 / 0 / 20:41:00 | StopPoint:OCETrain TER-87212027 / 5 / 22:12:00 |
| TER832325 | OCESN832325F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:87182063:4:2344:20261220 | 000161 | StopPoint:OCETrain TER-87212027 / 0 / 22:51:00 | StopPoint:OCETrain TER-87182063 / 3 / 23:44:00 |

LU: 519 sábado/domingo, 192 todos os dias, 09/12/2026–02/07/2027, nenhuma exceção na data retida; rota 2872, agência 1, tipo 3; rota 299, agência 11, tipo 2. SNCF: três service_ids com exception_type 1 na data. Não interpretar sufixo de trip_id como data do serviço. 
Ettelbruck: ônibus 49.847235,6.106127; trem 49.847968,6.107725. Sem parent_station para ambos e sem regra direcional entre IDs no recorte, apenas regras autorreferentes de 300s. Plano oficial do polo de intercâmbio publicado pelo governo, com passagens pedestres e plataformas, não prova o tempo de transferência, nem a plataforma de chegada do ônibus. Gare Centrale Luxembourg: LU 49.599969,6.134240 e SNCF 49.599722,6.134722; mesmo polo, sem regra interfeed. Metz e Strasbourg: mesmos stop_ids TER em cada troca. 
Espera real 24m30s, 31m, 73m e 39m. Strasbourg 20130s (5h35m30s), três trocas; Mulhouse 25650s (7h07m30s), quatro trocas. Não arredondar para satisfazer artificialmente o contrato existente. Nenhuma confirmação de mínimo, preço, operação ou 2027.

## Decisão de admissibilidade
O contrato REC06 official_dated_multimodal exige 2–3 pernas, duração integral em minutos e ligação direcional publicada entre stop_ids distintos com parent comum. Não transformar identidade física de estação em regra GTFS. Os quatro candidatos continuam pendentes; uma eventual extensão específica de composição multimodal deve diferenciar explicitamente limiar editorial de regra publicada, preservar precisão em segundos, e não elevar automaticamente para evidência de serviço diretamente verificado. Não alterar os critérios do DATA51 ou o orçamento. 

CI ferroviária: run 48566871167 falhou apenas nos três testes de totais históricos DATA51 (127 vs 131 ou 56 vs 60). Novas referências passaram nas verificações específicas; Visual QA e benchmark aprovados. Isolados os quatro novos pares nos fixtures históricos em 85f4802, 7a42bb7 e b77c8f7, preservando o baseline. Aguardando CI integral do novo HEAD. Não mergear.
