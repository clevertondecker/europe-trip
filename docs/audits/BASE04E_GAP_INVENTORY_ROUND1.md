# BASE04E — Lote A: inventário inicial (16/12/2026)

Sincronizada com main f80f8fe (BASE04D mergeada). Releitura de BASE04A/B/C e FIN15B; snapshot persistido de 340 pares e registro de 221 serviços /21 direções. Nenhuma nova consulta externa ou admissão nesta rodada. Contagem de amostras padrão a partir dos 340 pares do snapshot, não cobertura operacional.

| Candidata | Ida em ≥1 data | Volta em ≥1 data | Par de ≥4h em ≥1 data | REC10 utilizável (baseline) | Ida / volta / pareados no núcleo 30 |
|---|---:|---:|---:|---:|---:|
| Benfeld | 65 | 52 | 21 | 4 | 29 / 28 / 16 |
| Brumath | 63 | 52 | 27 | 4 | 29 / 28 / 20 |
| Rouffach | 64 | 51 | 27 | 3 | 29 / 28 / 19 |
| Barr | 64 | 49 | 18 | 2 | 29 / 27 / 13 |
| Châtenois | 61 | 37 | 20 | 0 | 28 / 26 / 16 |

Total: 317/340 com ida, 241/340 com volta, 113/340 com par de amostras de ≥4h em pelo menos uma data; não necessariamente mesmo conjunto para ida/volta. Núcleo comum 30 destinos, escolhido pelo catálogo público, não por wishlist privada. 144/150 com ida, 137/150 com volta, 84/150 com par. Os pares não são retorno verificado. Os 13 destinos avaliáveis não são 21 relações direcionais.

Prioridade de qualificação: Benfeld–Colmar, Haguenau, Obernai e Basel; Brumath–Haguenau, Obernai, Basel, Colmar e Mulhouse; Rouffach–Sélestat, Basel, Belfort; Barr–Obernai (só retorno corroborado), Colmar e Mulhouse; Châtenois–Sélestat (feeder), Colmar, Strasbourg, Obernai, Mulhouse. Todos os exemplos vêm de amostras preliminares do snapshot, não de novos dados. Paris permanece prioritária em cada base. Conferir cadeias, transferência, calendário e fontes antes de admitir; não usar duração mínima amostrada como mínimo publicado.

Implementado gerador de fila por 340 pares, com categoria REC10, direções, fontes de artefatos, terminais, datas, flags, modalidades, lacunas e núcleo prioritário, validação de paridade com BASE04B e teste de escopo. Workflow dedicado exporta JSON completo. Execução pendente. Próximo lote: recuperar capturas brutas pinadas e qualificar cadeias de menor esforço; investigar primeiro o contrato REC06 para trajetos compostos. Zero alteração de motor ou dados produtivos.
