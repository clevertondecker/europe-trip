# DATA49B — Piloto Colmar + Riquewihr (rodada 3)

## Evidência observada em 05/12/2026
Linha regular Fluo 816, paradas exatas Colmar Gare SNCF e Riquewihr Poste, não Place Scheurer Kestner nem Jacques Preiss. Cada linha abaixo utiliza a mesma coluna da tabela da operadora, sem composição manual.

| Data do serviço | Origem | Destino | Partida | Chegada | Minutos | Fonte |
|---|---|---|---|---|---:|---|
| 2026-12-05 (sábado) | Colmar Gare SNCF | Riquewihr Poste | 11:10 | 11:38 | 28 | https://services.fluo.grandest.fr/en/schedules/line/30671 |
| 2026-12-05 (sábado) | Colmar Gare SNCF | Riquewihr Poste | 14:10 | 14:38 | 28 | mesma tabela |
| 2026-12-05 (sábado) | Colmar Gare SNCF | Riquewihr Poste | 16:10 | 16:38 | 28 | mesma tabela |
| 2026-12-06 (domingo) | Riquewihr Poste | Colmar Gare SNCF | 11:58 | 12:25 | 27 | https://services.fluo.grandest.fr/fr/schedules/line/30671 |
| 2026-12-06 (domingo) | Riquewihr Poste | Colmar Gare SNCF | 14:43 | 15:10 | 27 | mesma tabela |
| 2026-12-06 (domingo) | Riquewihr Poste | Colmar Gare SNCF | 17:43 | 18:10 | 27 | mesma tabela |

Localizadores: versão EN L37–48 (sábado, sentido Ribeauvillé); versão FR L37–55 (domingo, sentido Colmar). As versões são dinâmicas e podem mudar sentido/data; não inferir sentido pelo idioma. Transit https://transitapp.com/fr/region/colmar/fluo-68/bus-816 L29–42 corrobora ida 16:10–16:38 de sábado. Retorno de sábado de 32 min já consta em docs/rec12d1-directed-evidence.md; não é substituído por domingo de 27 min.

## Restrições
Aviso Fluo no portal nacional https://transport.data.gouv.fr/resources/83713 L308–309: entre 27/11 e 20/12/2026, partidas de Colmar 17:10 e 18:10, quarta-feira 12:10, e serviço 17 desde Ribeauvillé 17:55 têm acesso restrito aos tipos de assinatura especificados. Não usar estes serviços como retorno garantido para turistas. O aviso de sexta-feira altera parada em Riquewihr. As amostras escolhidas não coincidem com as partidas restritas explicitadas, mas não garantem disponibilidade/circulação. Reforços de Natal são sazonais: https://www.noel-colmar.com/fr/ribeauville-riquewihr/pratique L268–275, L315–325. O link de download da ficha regular nessa página (https://app.avizi.fr/fichiers/get/5e0f461018e14/9751-e91) retornou 404; não há ficha estável validada nesta rodada.

## Gate de comparação
Mulhouse→Riquewihr e Strasbourg→Riquewihr via Colmar aparecem como sugestões em agregadores (https://www.rome2rio.com/s/Mulhouse/Riquewihr e https://www.rome2rio.com/Bus/Strasbourg/Riquewihr), mas não foram validados como itinerários completos com mesmos endpoints e escopo. Não somar trem e ônibus para fabricar duração nem inverter sentido. Faltam os pares completos de ambas as bases, janelas de conexão e referências semanticamente compatíveis para o conjunto individual/agrupado. Em Colmar, mobilidade local não é zero e o agrupamento não comprova economia de tempo. As datas observadas são distintas; não tratá-las como uma excursão operacional. Evidência apenas documental; nenhuma nova admissão qualificada, alteração da matriz ou total D2. Próximo passo: obter a grade regular nos dois sentidos em uma mesma data e consultar itinerários completos via Colmar, sem misturar horários especiais de Natal.

## Review de prontidão
O PR #369 contém documentação de pesquisa e prompt, não implementação funcional. #365, #366, #367 e #287 contêm somente prompts; nenhum PR aberto satisfaz o gate de revisão final de implementação. Manter draft e não fazer merge automático.
