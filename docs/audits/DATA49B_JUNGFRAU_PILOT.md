# DATA49B — Piloto Jungfrau (rodada 4, 06/12/2026)

## Fonte primária estável
Grade anual suíça 311, edição 2026, publicada em 24/09/2025: https://widgets.oev-info.ch/publikation/jahresfpl/311.pdf. Páginas 3, 16 e 17 conferidas visualmente (numeração impressa). BOB e WAB identificadas por operador/serviço. Nota 10: serviço diário, exceto 16 e 17/01; a data de referência 06/12/2026 não está nas exceções. A grade anual não é confirmação de circulação efetiva nem de horário 2027; alterações posteriores podem prevalecer.

| Sentido exato | Serviço | Partida | Chegada | Minutos | Página |
|---|---|---|---|---:|---|
| Interlaken Ost → Lauterbrunnen | BOB R62 145 | 08:34 | 08:56 | 22 | 3 |
| Interlaken Ost → Lauterbrunnen | BOB R62 147 | 09:04 | 09:26 | 22 | 3 |
| Lauterbrunnen → Wengen | WAB 345 | 09:00 | 09:11 | 11 | 3 |
| Lauterbrunnen → Wengen | WAB 347 | 09:30 | 09:41 | 11 | 3 |
| Wengen → Lauterbrunnen | WAB 376 | 19:43 | 19:56 | 13 | 16 |
| Wengen → Lauterbrunnen | WAB 378 | 20:13 | 20:26 | 13 | 16 |
| Lauterbrunnen → Interlaken Ost | BOB R62 176 | 20:01 | 20:24 | 23 | 16 |
| Lauterbrunnen → Interlaken Ost | BOB R62 178 | 20:31 | 20:54 | 23 | 16 |

Quatro pares direcionais (oito serviços); mesma natureza de duração, mesma estação em cada direção, sem inversão ou soma manual. Interlaken Ost ferroviária não equivale a Interlaken West ou à parada rodoviária Interlaken Ost, Bahnhof. A grade distingue os dois últimos serviços rodoviários noturnos; não foram incluídos. A legenda da p.17 indica tempo de transferência de dois minutos quando não indicado na estação. As sequências 19:43→19:56 / 20:01→20:24 e 20:13→20:26 / 20:31→20:54 deixam cinco minutos em Lauterbrunnen na grade; são conexões possíveis no documento, não itinerários completos consultados nem comprovação operacional. Não admitir duração Wengen→Interlaken Ost por composição. A diferença de duração em cada sentido é preservada (22/23 e 11/13); não usar mínimos de 20/12 min da referência editorial como equivalentes.

## Retornos internacionais: triagem
- Trainline Interlaken Ost→Strasbourg https://www.thetrainline.com/en/train-times/interlaken-ost-to-strasbourg, página aberta L201–215: tabela de terça 03/11/2026, amostra 16:04→19:39 (215 min, uma troca). A busca indexada indicou 15/12, portanto usar apenas a data da página aberta. Sem IDs de serviços ou estação de troca; pista secundária, não qualificada.
- Trainline Interlaken Ost→Colmar https://www.thetrainline.com/en-us/train-times/interlaken-ost-to-colmar, resultado de busca: 15/12/2026, 16:29→19:34 (185 min, uma troca). Não revalidado na página aberta nesta rodada; pista pós-mudança de grade, não admitir.
- Trainline Interlaken Ost→St-Louis https://www.thetrainline.com/en/train-times/interlaken-ost-to-st-louis, resultado indexado de terça 15/09/2026: 15:29→17:46 (137 min, uma troca); estação/serviços e data não revalidados, pista apenas.
- A consulta de Sélestat não retornou itinerário completo desde Interlaken Ost com detalhes suficientes; não combinar com Bern ou Basel para fabricar um retorno.

## Gate
Quatro direções internas possuem amostras homogêneas de tabela oficial; duas são novas direções/atualizações potenciais de referência, mas nenhuma promovida automaticamente. Wengen→Interlaken Ost e Interlaken Ost→Wengen exigem itinerário completo; para as três bases piloto francesas faltam entradas/retornos completos compatíveis, janelas de visita e transferências identificadas. O contrato atual de seleção não torna CORRIDOR_SAMPLES comparáveis por si só. Não alterar REC11/REC06, modelo, ranking ou orçamento. Resultado: +8 amostras documentais em quatro pares, zero novas admissões qualificadas ou hipóteses completas demonstradas. Próximo passo: consultar itinerários completos oficiais (SBB/SNCF), mesma data, para os pares de maior impacto; se não houver fonte reproduzível, reduzir escopo do piloto em vez de criar nova arquitetura. REC12D2 continua bloqueada.
