# REC11B/C — auditoria de qualidade e finalidades

REC11A (#308, CI 46528559723) confirmou 249 documentados e 238 utilizáveis em 374 pares. A auditoria é explícita e independente da recomendação: `python -m tools.audit_rec11_evidence` imprime dois inventários (overlay congelado DATA39A aplicado ao motor atual e live). Use `--pairs` para diagnóstico individual. Não é executada pela UI nem pelo motor. Uma falha diagnóstica é visível na auditoria, não interrompe a escolha de bases. Erros dos contratos originais continuam propagando normalmente.

## Classificação da evidência selecionada

| Nível | Requisito |
|---|---|
| A | Serviço oficial direto datado, endpoints identificados, com corroboração do mesmo serviço por fonte declaradamente independente. |
| B | Serviço oficial direto datado, íntegro entre endpoints declarados; não exige segunda fonte. Corroboração de feed compartilhado não é independência. |
| C | Referência indicativa selecionada, sem demonstração suficiente para A/B (mínimos, históricos, opções publicadas sem amostra datada). |
| D | Sem referência selecionada, ou contrato de identidade/proveniência inválido. |
| local | Mesmo município; não é tempo ferroviário. |

A/B exigem identidade explícita do serviço, data, horários coerentes, endpoints distintos, duração de serviço e zero trocas. Se o ID existir somente na observação oficial selecionada do contrato exato REC06, ele é usado apenas após verificar correspondência integral. Para corroboração exata, ambas as observações devem corresponder ao serviço selecionado, inclusive modo, ID, data, horários, duração, transferências, estações e captura atual; não se aceita equivalência cidade-estação. A segunda fonte deve ter provedor e URL distintos e relação de feed coerente com o contrato. Independência é a registrada na evidência validada, não uma nova verificação externa. Contrato exato contraditório é D, não promoção para B. O contrato REC06 ferroviário legado continua exigindo corroboração/reconciliação; o adaptador de ônibus oficial permite B sem segunda fonte quando há amostra explícita. Os ônibus reais atualmente selecionados não possuem data explícita na amostra e continuam C. Nenhuma nova pesquisa ou promoção foi feita.

O relatório conserva a família, tipo, duração e URL selecionados, amostra datada quando demonstrada, relação de corroboração, tipo de concordância e diagnóstico. Não duplica a procedência/integridade/temporalidade em enumerações genéricas: tipo de referência e amostra já descrevem essas dimensões. D distingue os resultados canônicos REC10 (unknown, disputed, inconclusive, partial) e flags compartilhadas com REC11A, inclusive falhas de contrato. Uma evidência anexada não altera a seleção.

## Finalidades

- `indicative_planning`: A/B/C/local, com as limitações dos respectivos registros.
- `rail_service_sample`: A/B com amostra exclusivamente ferroviária datada; não é mínimo publicado nem comparação entre bases autorizada.

Não há comparação estrita nem confirmação operacional implementadas: estas exigem equivalência de métricas e endpoints, datas da viagem, retorno e operação real. Não emitir estruturas por par com valores invariavelmente falsos. Não há novo ranking, média ou cobertura oficial. O REC10 continua utilizando a mesma duração e precedência; `select_integral_option` devolve família e registro selecionados e o acessor de duração permanece compatível. A auditoria consulta o mesmo seletor, sem apagar anexos para reconstruir precedência.

## Validação e próximos passos

`PYTHONPATH=tests:. python -m unittest test_rec11a_qualification_audit test_rec11b_evidence_levels -v`

Os testes comparam a baseline histórica com o checksum CRC32 dos 374 registros do CI aprovado do #308 (campos de presença, resultado, fonte, duração e tipo), além dos totais e cenário de três pares do REC11A. Não é checksum de autenticidade nem congelamento de todas as projeções: as demais fontes e o motor continuam atuais; diferenças intencionais exigem revisão explícita. Os testes antigos de paridade por mock da própria implementação foram removidos. O teste de isolamento provoca erro na auditoria e confirma que a recomendação funciona sem ela. Os testes de corroboração exercitam identidade, endpoints, horários, data, transferências, duração, mesmo feed e amostra oficial sem segunda fonte. O inventário esperado é A=0, B=5, C=229, D=136, local=4; indicativo=238, amostra ferroviária=5. A execução do novo CI confirma ou refuta a expectativa; não há ganho esperado de cobertura.

REC11D deve validar os três pilotos de Haut-Koenigsbourg com contrato proporcional às evidências reais (identidade das pernas, calendário/direção, embarque/desembarque público, continuidade, transferências e conflitos materiais) antes de decidir a admissão indicativa. Não utilizar o contrato direto atual para simular múltiplas pernas. O ganho hipotético 238→241 continua somente na auditoria REC11A.
