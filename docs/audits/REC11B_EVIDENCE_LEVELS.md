# REC11B/C — qualidade documental e elegibilidade (shadow)

REC11A #308 confirmou 249 documentados, 238 utilizáveis em 374 pares. REC11B/C não altera essa seleção, a classificação REC10 ou a aritmética REC02/REC07. evaluate_matrix expõe evidence_quality após qualify_candidates, sem consumo pela UI. ARCH15E permanece intacto.

## Dimensões independentes

- Procedência: tipo oficial/secundário/histórico/indeterminado/local; nunca inferida pelo domínio.
- Integridade: serviço direto verificado entre endpoints declarados, opção publicada integral, resumo publicado/histórico, parcial ou não demonstrada.
- Corroboração: relação de fonte independente, feed compartilhado, ausência, pendência ou fora do contrato REC06; preserva tipo de concordância.
- Temporalidade: serviço datado, referência datada, histórica, sem data demonstrada ou não aplicável.

| Nível | Contrato |
|---|---|
| A | Serviço oficial datado integral entre endpoints declarados e corroboração independente do serviço exato validada. |
| B | Serviço oficial datado integral entre endpoints declarados, sem exigir segunda fonte. Feed compartilhado não equivale a independência. |
| C | Referência selecionada com limitações: mínimo publicado, histórico, resumo ou opção integral publicada que não demonstra o contrato A/B. |
| D | Sem referência selecionada ou insuficiente para o contrato; não altera elegibilidade legada. |
| local | Mesmo município, sem tempo ferroviário artificial. |

O adaptador inicial admite os contratos REC06 de serviço ferroviário direto exato e ônibus oficial direto datado. Exige identidade explícita do serviço, endpoints distintos, data da amostra, duração de serviço (não mínimo), horários coerentes e zero trocas. Não deduz identidade ou data a partir de notas, URL, fonte secundária ou coincidência de minutos. O contrato ferroviário legado conserva sua exigência de reconciliação e corroboração; o novo nível B não depende disso para um ônibus oficial que satisfaça os requisitos. Os registros de ônibus atuais não têm data explícita de serviço e permanecem C. Mínimos oficiais também permanecem C; não são promovidos só pela autoridade da fonte. Nenhum dado novo é inserido.

A expansão para múltiplas pernas pertence ao REC11D (identidades, calendário, acesso público, continuidade, margens, regras direcionais e conflitos materiais). Três pilotos DATA39B ainda não são promovidos. A/B não confirmam acesso à atração, retorno, tarifa, frequência ou funcionamento em 2027.

REC11A e REC11B compartilham diagnostic_flags. D preserva a partição canônica REC10 em disputed, inconclusive, partial, unknown, o status da projeção e os sinais documentais; flags de anexos são diagnósticas e não vetam a fonte selecionada. Histórico esperado: 113 unknown, 11 disputed, 10 inconclusive e 2 partial.

## REC11C — finalidades distintas

| Campo | Admissão |
|---|---|
| indicative_planning | A/B/C e local, com limitações. |
| rail_service_sample | A/B somente para amostra ferroviária datada de duração do serviço; não mínimo publicado. |
| strict_rail_comparison | Não autorizada por uma evidência isolada. Exige equivalência entre métricas, datas e endpoints das amostras a comparar, fora do escopo desta etapa. |
| operational_confirmation | Nenhum par: data efetiva, ida/retorno e operação da viagem ainda não confirmados. |

Nenhum cálculo de ranking, média, comparação ou cobertura oficial novo. Cobertura por finalidade explicita IDs e denominador, incluindo locais e ausências. C não significa incorreta; D não implica novo veto REC10.

## Validação

Reproduzir: `PYTHONPATH=tests:. python -m unittest test_rec11a_qualification_audit test_rec11b_evidence_levels -v`.

REC11B_PAIR e REC11B_INVENTORY mostram níveis, dimensões, corroboração, escopo e bloqueios no histórico e live. REC11C_PURPOSE_COVERAGE distingue insumo de autorização de comparação. A expectativa histórica continua A=0, B=5, C=229, D=136, local=4; indicativo=238, amostra ferroviária=5, comparação estrita autorizada=0, operacional=0. São expectativas até confirmação de CI, não ganho de dados.

REC11C_PARITY compara toda a saída legada com a extensão REC11 desativada por mock, em cesta histórica, cesta de três destinos e Paris isolada, com e sem Paris imperdível; remove somente evidence_quality antes da igualdade e registra tempos observados sem limite de tempo frágil. Não é execução do binário anterior; o diff do motor contém apenas a integração aditiva. Testes sintéticos verificam nível B sem corroboração para ônibus oficial datado e rejeitam data, identidade, duração ou transferências insuficientes, sem inserção nos datasets.
