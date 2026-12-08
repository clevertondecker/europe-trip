# DATA51C2A — Auditoria pragmática de esforço logístico

Implementação inicial: reutiliza DATA51A/DATA51C1, sem novas buscas, contratos, ranking ou alterações produtivas. O resultado editorial distingue duração selecionada por sentido, contexto, esforço bilateral aproximado, incompatibilidade e desconhecido. Soma apenas quando as semânticas são compatíveis e estações conhecidas; mínimos rotulados como mínimos. Datas diferentes não são veto automático. Comparação por destino/direção e semântica; nenhuma ausência é vantagem. Sensibilidade em quatro cenários independentes, sem simulação combinatória.

Executar:
```bash
python -m tools.audit_data51c2a_practical_trip_readiness --format summary
python -m tools.audit_data51c2a_practical_trip_readiness --format json
python -m tools.audit_data51c2a_practical_trip_readiness --original-scope
```

A baseline documental conhecida é 344/438 idas e 127/438 bilaterais; não equivale às classes editoriais. Os testes de integração emitem DATA51C2A_RESULT para registrar números efetivos. Resultados editoriais ainda não medidos neste commit; não confundir com as metas. Contextos 2B/3A/3B preservados sem promoção. Nenhuma nova estratégia de pesquisa foi verificada: lacunas obrigatórias são diagnósticos, não tarefas autorizadas. Shortlist não forçada. A decisão inicial é conservadora/inconclusiva; revisar com base nos resultados reais da CI.

Revisão e resultado final pendentes da execução dos testes.
