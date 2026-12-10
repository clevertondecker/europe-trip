# DATA52 — retorno internacional: resultado consultivo (10/12/2026)

## Proveniência e limites
Workflow [48556830715](https://github.com/clevertondecker/europe-trip/actions/runs/48556830715), dois jobs aprovados, HEAD a00cf97. Artefatos conferidos por SHA-256:
- LU 16410123800, ZIP dbae406cf1c5c7482b7cb45345b878bb13ce5add3a225dc16a8b81a8d02a1281; GTFS ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1, capturado 2026-12-10T13:29:40.251391+00:00. Fonte https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/.
- SNCF 16408844994, ZIP db390475bf925e5c24d6c89b5749cac9ff5c01b756f2b467e8d0859428b28b71; GTFS f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350, capturado 2026-12-10T13:29:46.129156+00:00.
- 19/12: LU 52, SNCF 49; 20/12: LU 52, SNCF 45. Total 198 observações dirigidas, não viagens completas nem novos pares de catálogo. LU 11 ônibus e 41 trens por data. Mesmo offset UTC+1. Nenhuma promoção.
- Datas de amostra 2026, não disponibilidade de 2027. Janela de conexão exploratória 20–120 min, chegada no mesmo dia. Não é motor produtivo, nem conexão comercial garantida. Sem inferência de simetria.

## Vianden
Cadeias candidatas a partir de registros de ambas as redes (horário local).
| Data | Ônibus 181 | CFL | Luxembourg–Metz | Metz–Strasbourg | Strasbourg–Mulhouse |
|---|---|---|---|---|---|
| 19/12 | 14:36:30–15:03:30, 24907576 | 03540 15:28–16:08 | 88530 16:39–17:27 | OUIGO 7693 17:48–18:41 | 832331 19:21–20:21 |
| 20/12 | 14:36:30–15:03:30, 24907576 | 03540 15:28–16:08 | 88530 16:39–17:27 | OUIGO 7693 17:48–18:41 | 96247 19:21–20:14 |
| 19/12 | 15:36:30–16:03:30, 24907574 | 03541 16:28–17:08 | 88532 17:39–18:29 | 830317 19:43–21:12 | 832351 22:21–23:25 |
| 20/12 | 16:36:30–17:03:30, 24907564 | 03542 17:28–18:08 | 88534 18:39–19:28 | 830319 20:41–22:12 | 832325 22:51–23:44 |

Última alternativa domingo: 5h35m30s Strasbourg e 7h07m30s Mulhouse. Quatro/cinco pernas e três/quatro trocas respectivamente. Não demonstrada cadeia direta Metz–Mulhouse na amostra limitada, não significa inexistência do serviço. Cadeia OUIGO exige condições de embarque, prazo e conexão comercial separados; 21 minutos nominais em Metz não equivalem a conexão aprovada.

Identidade:
- Vianden Gare 000130301006 → Ettelbruck Gare routière 000140701053 (ônibus), embarque CFL Ettelbruck Gare 000140701022. Sem parent_station comum na captura; distância linear aproximada 142 m, não tempo de caminhada. Regras retidas apenas autorreferentes, sem ligação direcional ônibus→trem demonstrada. 
- Luxembourg Gare Centrale 000200405060 → SNCF StopPoint:OCETrain TER-82001000; distância linear aproximada 44 m; sem regra interfeed.
- Metz TER-87192039 e Strasbourg TER-87212027 são IDs físicos de serviço SNCF; a cadeia OUIGO tem StopPoint separado para o mesmo código de estação. Não presumir ligação de plataforma.
- Gratuidade do trecho doméstico LU em segunda classe, sem extensão automática ao trecho internacional. Nenhuma tarifa internacional nova confirmada.
- Contrato multimodal atual não aceita automaticamente quatro/cinco pernas; exige revisão restrita com testes de calendário, identidade, transferência, condições comerciais e flags.

## Amsterdam
SNCF GTFS: TGV 9874 Bruxelles Midi→Strasbourg 19/12 15:03–18:47 e 20/12 13:17–17:37. Possíveis extensões Strasbourg→Mulhouse 19/12 TER832331 19:21–20:21; 20/12 TER96281 18:21–19:14, sem regra de conexão TGV→TER demonstrada.
Nova fonte oficial Eurostar https://transport.data.gouv.fr/resources/82199, snapshot de 10/12, cobertura nominal até 09/03/2027. Arquivo fixo https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/82199/82199.20261210.062222.159864.zip. Captura adicionada em bb08de3; matriz de pesquisa em dfdebcf. Workflow [48562761271](https://github.com/clevertondecker/europe-trip/actions/runs/48562761271) ainda sem resultado no momento do registro. Não afirmar trecho Amsterdam→Bruxelles confirmado. Eventual ausência de amostra ou falha de coleta deve ser reportada como tal. 
## Decisão
Não abrir novas buscas de moradia devido ao teto anterior. Não promover candidatos, não alterar orçamento, catálogo, ranking ou denominadores; manter PR draft sem merge. Próximo gate: conferir artefato Eurostar, depois consolidar as cadeias e resolver contratos produtivos de Lauterbrunnen, Haut-Koenigsbourg e Vianden antes de medir ganhos.

## Amsterdam — confirmação dos segmentos datados (10/12, segunda coleta)
Workflow [48562761271](https://github.com/clevertondecker/europe-trip/actions/runs/48562761271) concluído success nos três jobs. ZIP Eurostar 16413840965 SHA-256 28aac13fd8494ab6af7812b2ff0c82de47cb674df26665682af34205655bef61; GTFS 3c036882dd88b555b27674cca952e50d7669e54b7d1f115cd7795180ed231651, captura 2026-12-10T14:01:12.766652+00:00. SNCF 16412748264 e LU 16411424889 com ZIPs conferidos, mesmos hashes dos feeds anteriores e mesmas contagens (94 e 104); não contar duplicatas como novos serviços. Eurostar 12 observações sábado e 22 domingo, não necessariamente 34 trens físicos distintos (números comerciais podem compartilhar horários). UTC+1 nas três fontes. 

| Data | Eurostar | Espera Bruxelles | TGV 9874 | Espera Strasbourg | TER |
|---|---|---:|---|---:|---|
| 19/12 | 9346, 12:10–14:06 | 57 min | 15:03–18:47 | 34 min | 832331 19:21–20:21 |
| 20/12 | 9334, 10:10–12:06 | 71 min | 13:17–17:37 | 44 min | 96281 18:21–19:14 |

Revisados registros originais dos seis serviços: calendar_dates exception_type=1 nas datas respectivas, pickup_type=0 na origem, drop_off_type=0 no destino. Eurostar service_id/trip_id 9346-1219 e 9334-1220; SNCF TGV service_id 000027 e 011437; TER service_id 002390 e 000161. Não interpretar datas contidas em trip_id como data do serviço. Excluída alternativa 9143 sábado (25 min, trem para Londres, condições comerciais não verificadas; não alegar proibição). Seleção de janela maior para transferência internacional é prudencial, não mínimo publicado.

Bruxelles: Eurostar stop_code 8814001, parent bruxelles_midi_station_area; plataforma 5 sábado e 6 domingo. SNCF StopPoint:OCETGV INOUI-88140010 parent StopArea:OCE88140010. Coordenadas aproximadas a 73 m entre estações-pai; identidade física corroborada pela página oficial https://www.eurostar.com/be-en/travel-info/connecting-train/sncf (conexão TGV para viajantes dos Países Baixos via Brussels-Midi/Zuid), e https://www.belgiantrain.be/fr/station-information/brussel-bruxelles/zuid-midi. Não equivale a regra GTFS entre plataformas. Strasbourg: TGV e TER têm o mesmo parent StopArea:OCE87212027. Nenhuma regra de transferência retida nos recortes Eurostar/SNCF. 
Eurostar informa bilhetes separados e contratos distintos, com assistência condicional para conexões perdidas conforme https://www.eurostar.com/be-en/travel-info/connecting-train. Não provar disponibilidade, preço ou proteção comercial de cada itinerário específico apenas com GTFS. 
Resultado: 397/491 min sábado e 447/544 min domingo (Strasbourg/Mulhouse). Não houve partida de Amsterdam depois das 15h compatível com o TGV 9874 observado. Não declarar inexistência de retorno por outros corredores. Quatro destinos pendentes agora têm cadeias candidatas para ambas bases, sem admissão produtiva: Lauterbrunnen, Haut-Koenigsbourg, Vianden, Amsterdam. Não mudar métricas até integração e validação. Não mergear.
