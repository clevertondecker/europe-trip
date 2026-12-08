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

## Validação inicial e revisão pós-implementação
CI 48041592145 (914bf5b): seis jobs aprovados. Resultados do primeiro HEAD, antes dos ajustes: A 94/102 com pelo menos um sentido classificável (45 bilaterais aproximados, 38 somente ida, 11 com sentidos incompatíveis, 8 desconhecidos); A+B 162/192 (83 bilaterais aproximados), imperdíveis A 31/31 classificáveis, 19/31 bilaterais aproximados. Metas informativas atingidas. Cobertura documental permanece 127/438; não confundir com esforço aproximado. Primeira versão: 194/257 comparações com ao menos uma direção quantitativa; 533 ocorrências direcionais comparáveis, 92 no cenário bilateral-only, 64 sem amostras/opções. Esses números não são a validação dos ajustes abaixo.

Correções: diferença quantitativa de >=30 min relevante mesmo dentro da classe; contrastes qualitativos e descritivos separados, sem diferença numérica fabricada; sem classe conjunta para semânticas diferentes/desconhecidas; interpretar rótulos históricos exclusivamente no escopo do produtor de mínimos; estabilidade explícita por comparação; decisão derivada de apoio entre pares do grupo A (dois imperdíveis comuns e ao menos uma direção quantitativa, critério editorial de suficiência para C3, não condição de conclusão ou exclusão); lacunas ligadas às referências de pares concorrentes, sem inferir duração ausente. Os quatro retornos imperdíveis faltantes da primeira execução (Paris→Belfort, Strasbourg→Mulhouse, Obernai→Sélestat/Strasbourg) já consumiram duas estratégias cada. Nenhuma nova estratégia verificada ou execução autorizada. Critério não garante que uma cidade seja superior. Não estreitar shortlist automaticamente. A nova CI deverá medir os resultados corrigidos e orientar a conclusão final.
