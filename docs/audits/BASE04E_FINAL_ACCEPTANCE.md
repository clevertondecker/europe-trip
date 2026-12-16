# BASE04E — resultado consolidado e auditoria de aceite

## Resultado confirmado (16/12/2026)

Replay REC10 [49886715221](https://github.com/clevertondecker/europe-trip/actions/runs/49886715221), 14 testes aprovados. Artefato 17041556259, SHA256 f66cde6f00859e35b959fadf82a4f49f9f536460a0ffe2e14cd606714c7c6ff8. 177 direções documentais novas no overlay candidato, sem sobrescrita do registro histórico. Escopo integral 39×68 e núcleo comum 39×30, com pesos uniformes e ponderação distinta; paridade exata das 34 bases tradicionais.

| Base | Antes /30 | Depois /30 | Depois /68 | Categoria uniforme | Categoria ponderada | Paris (referência) |
|---|---:|---:|---:|---|---|---|
| Barr | 2 | 20 | 20 | promissora | insuficiente | 195 min |
| Benfeld | 4 | 23 | 23 | promissora | insuficiente | 159 min |
| Brumath | 4 | 22 | 22 | promissora | insuficiente | 152 min |
| Châtenois | 0 | 12 | 12 | insuficiente | insuficiente | sem referência admissível |
| Rouffach | 3 | 22 | 22 | promissora | promissora | 188 min |

Núcleo: 13 → 99/150 (8,7% → 66%, +86 pares avaliáveis). Catálogo completo das cinco: 13 → 99/340 (3,8% → 29,1%). Todas insuficientes no catálogo integral; nenhuma automaticamente adotada ou excluída. Apenas Benfeld e Brumath têm referência de Paris <=180 min; não implica operação nem ida/volta confirmada. Quatro bases atingiram 20–30 pares; Châtenois não, por feeder P811, conexões mais longas e lacunas remanescentes (Paris inclusive). Meta exploratória, não quota. Permanecem 51 lacunas prioritárias: 31 com amostras bidirecionais sem par compatível, 2 somente direcionais, 8 com calendário coberto sem amostra limitada, 10 fora do novo replay, conforme triagem 49870953785; essas classes descrevem a triagem pré-admissão, não impedimento permanente. Nenhuma dessas lacunas foi promovida por inferência. A pesquisa de janeiro de 2027 é documental, não confirmação para outono de 2027; semana alemã parcialmente coberta e apenas primeiro fim de semana adicional com calendário alemão.

## Gates

1. Inventário e fontes: fila comum, reprocessamento, calendários, ida e retorno, terminal, modalidade, hashes e capturas preservados; cobertura acima e auditorias por lote. Lote D condicional: não declarar concluída uma nova pesquisa de moradia/tarifa; revisar materialidade com FIN15B antes de encerrar.
2. Replay: aprovado, paridade 34 bases, 39×68/39×30 e cenário ponderado. Benchmark mediano 234,23 → 273,63 ms (integral), 96,61 → 151,08 ms (prioritário), 111,63 → 173,35 ms (ponderado), amostras de CI, não SLA. Testes de isolamento, integridade, duplicação, direção, modalidade e conflito; regressão completa já aprovada no head ca9080c.
3. Limites: tests/test_base04d_evaluation.py comprova capability de avaliação sem cenário, adoção, orçamento detalhado ou plano oficial; handoff rejeita as cinco candidatas sem mudar plano. Lista de arquivos alterados não inclui plano, ledger, wishlist ou política REC10. CI [49886762432](https://github.com/clevertondecker/europe-trip/actions/runs/49886762432) e Visual QA [49886762453](https://github.com/clevertondecker/europe-trip/actions/runs/49886762453) verdes no head ca9080c; inspeção visual focalizada e revalidação no head final ainda necessárias.
4. Review: auditoria de aceite preliminar concluída. Review formal final de código/fontes, decisão do lote D e revalidação do head final pendentes. Comparação com main ec261ea identificou 33 commits de atraso e 101 exclusivos da branch no head ca9080c; PR mergeable, mas conferir CI contra main atual e integração de alterações concorrentes antes de autorizar merge. Não mergear automaticamente.

## Decisão de coleta

Encerrar expansão logística indiscriminada: 25/25 pares internacionais identificados foram revisados e integrados, além das 15 vilas. Novas consultas só se justificam se resolverem lacuna material específica; não ampliar escopo nem fabricar amostras para atingir meta. Manter os cinco candidatos em avaliação, sem alterar o roteiro ativo.
