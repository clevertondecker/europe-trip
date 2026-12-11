# DATA56 — Candidatos documentais, rodada 1

Consulta 2026-12-11, via leitura de páginas públicas indexadas. **Não admitidos**: confrontar com a fila exata UX139 e com os contratos REC06 antes de mudar o catálogo. A página pode ter retornado versão histórica; não reclassificar como consulta ao vivo. Nenhum horário é garantia de setembro–novembro de 2027. Não contar preço anunciado de uma pessoa como tarifa integral de casal.

## SNCF / TER — observações de ida
| Origem → destino | Data de serviço | Duração e amostra | Fonte e ressalvas |
|---|---|---|---|
| Rennes → Dinan | 2026-12-11 | mínimo publicado 54 min; 22:14–23:08 (TGV 8097 + TER 54159, troca 5 min em Dol-de-Bretagne); alternativa direta TER 54197 17:25–18:27, 62 min | https://www.sncf-connect.com/train/horaires/rennes/dinan ; mínimo noturno e conexão curta não equivalem a passeio útil |
| Angers → Dinan | 2026-12-02 | mínimo 162 min; 18:28–21:10, TER 57724 + TGV 8093 + TER 54153; trocas 9/6 min | https://www.sncf-connect.com/train/horaires/angers/dinan ; cache histórico |
| Metz → Épernay | 2026-09-07 | mínimo publicado 118 min; opção TER direta 14:06–16:09, 123 min | https://www.sncf-connect.com/train/horaires/metz/epernay ; snapshot histórico, mínimo não equivale à amostra |
| Nancy → Épernay | 2026-10-27 | mínimo 119 min; serviço direto 39162, 06:16–08:28, 132 min | https://www.sncf-connect.com/train/horaires/nancy/epernay ; cache histórico |
| Strasbourg → Épernay | 2026-12-12 | mínimo 142 min; 07:31–09:53 (TGV 5486, TER 39717 e TER 39916); opção direta 39164, 08:19–12:05, 226 min | https://www.sncf-connect.com/train/horaires/strasbourg/epernay ; sábado |
| Saverne → Épernay | 2026-12-12 | 200 min (08:45–12:05), serviço direto 39164 observado na tabela Strasbourg–Épernay | mesma fonte anterior; trecho de serviço, não mínimo de rota; validar embarque no ponto e contrato de referência exata |

## Retornos independentes, não combinados com ida
- Dinan → Rennes: 2026-12-10, 05:59–06:54, 55 min, TER 54104 + TGV 8080, troca de 5 min; serviço direto 54194, 06:59–08:02, 63 min. https://www.sncf-connect.com/train/horaires/dinan/rennes. Amostras matinais; não comprovam volta após passeio.
- Épernay → Metz: 2026-09-14, mínimo publicado 114 min; amostra 06:49–08:51, 122 min, TER 39905 + TER 39704 + TGV 2801. https://www.sncf-connect.com/train/horaires/epernay/metz. Cache antigo, não confundir mínimo com amostra.

## DB — amostras datadas, sem extrapolação
| Direção | Data/horário | Minutos | Fonte | Limite |
|---|---|---:|---|---|
| Freiburg Hbf → Lörrach Hbf | 2026-12-23 12:07–12:58 | 51 | https://www.bahn.de/reisen/view/verbindung/freiburg/loerrach.shtml | SBB/ICE, 1 troca; captura 09/12 |
| Karlsruhe Hbf → Lörrach Hbf | 2026-11-29 09:01–11:15 | 134 | https://www.bahn.de/reisen/view/verbindung/karlsruhe/loerrach.shtml | BUS/RE/ICE, 2 trocas, não ferroviário integral; captura 15/11; resultado indexado diferente, não usar mínimo de outro snapshot |
| Offenburg → Lörrach Hbf | 2026-09-15 19:02–20:27 | 85 | https://www.bahn.de/reisen/view/verbindung/offenburg/loerrach.shtml | SBB/ICE, 1 troca; captura 01/09 |
| Freiburg Hbf → Luzern | 2026-12-21 10:16–12:05 | 109 | https://www.bahn.de/reisen/view/verbindung/freiburg/luzern.shtml | ECE/IC, 1 troca; captura 07/12 |
| Offenburg → Luzern | 2026-11-05 21:37–2026-11-06 00:05 | 148 | https://www.bahn.de/reisen/view/verbindung/offenburg/luzern.shtml | ICE/IC, 1 troca, chegada dia seguinte; captura 22/10 |
| Saarbrücken Hbf → Trier Hbf | 2026-12-18 04:58–06:05 | 67 | https://www.bahn.de/reisen/view/verbindung/saarbruecken/trier.shtml | RE direto; captura 04/12 |

DB mostra resumo de modal e conexão, mas não todos os trechos/IDs; cruzar com operador ou GTFS antes de admitir. Não qualificar apenas por preço ou mínimo publicado.

## Luxemburgo / Esch
https://www.mobiliteit.lu/fr/ligne/train-60-cfl/ confirma o corredor ferroviário Luxembourg–Esch/Alzette–Rodange. A linha 60 já é fonte conhecida; comparar a versão publicada com o inventário REC06 antes de novas capturas. Não inferir conexões de outras bases por simples soma.

## Kandersteg / Oeschinensee — descoberta material para LOG e FIN07B
- https://www.oeschinensee.ch/en/tarife-fahrplan/ publica operação diária do teleférico 24/04–19/09/2027 08:30–18:00 e 20/09–07/11/2027 08:30–17:00. Isso é calendário publicado do teleférico, não confirmação dos trens, reserva ou operação em condições meteorológicas específicas.
- https://www.oeschinen.ch/en/anreise/ informa caminhada de 10–15 min da estação ferroviária até a estação inferior do teleférico e ônibus local sazonal junho–outubro. Não é tempo até a margem do lago; última milha completa e retorno exigem verificação.
- Tarifas e política de reserva de verão 2027 ainda anunciadas para o primeiro trimestre de 2027. Não transportar preços de 2026 como cotação 2027; enviar esta fonte à FIN07B para evitar duplicação.

## Tentativas sem confirmação
- https://www.sncf-connect.com/train/horaires/selestat/epernay e https://www.sncf-connect.com/train/horaires/saverne/epernay não acessíveis nesta consulta. Não concluir ausência de serviço.
- Os 14 candidatos direcionais acima incluem referências históricas, amostras sem IDs e possível duplicação com matriz; nenhum constitui incremento validado. Fila por par, confirmação de escopo e cruzamento de dados precedem qualquer admissão.
