# DOC02E — Revisão individual e gate de remoção

Baseline imutável `8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f`. Inventário 557 Markdown, 4.982.384 bytes; 2044 blobs. [Plano](../prompts/DOC02E_SELECTIVE_DOCUMENTATION_CLEANUP.md). Nenhuma exclusão autorizada. Classificação dirigida não é equivalência final.

## Lote 01 — 12 especificações curtas, 16/12/2026

Leitura integral dos 12 prompts no commit fixo; PRs integrados localizados por título, ainda não comprovada autoria de cada blob por diff. Consultadas as âncoras de contrato e testes indicadas, auditorias DATA43A, LOG01C2 e LOG01D. Parte da confirmação de código e de cada teste permanece pendente; testes não executados neste lote. Cada permalink de origem e SHA constam do manifesto preliminar. Candidatos condicionais são hipóteses de destinação, não lista Gate E.

| Prompt | PR integrado (título) | Estado | Destino/evidência a confrontar | Conhecimento e pendência |
|---|---:|---|---|---|
| [CI01A_PARALLEL_VALIDATION](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/CI01A_PARALLEL_VALIDATION.md) | #359 | hold_unique_baseline | ARCH A5; validate.yml; test_ci01a_sharding.py:7–34 | Baseline temporal 2043 testes/766,560 s, pesos 317/318, 3 skips e meta de 50%; preservar registro antes de provar outro destino histórico. Não tratar meta como resultado. |
| [DATA43A_ROUTING_QUALITY](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/DATA43A_ROUTING_QUALITY.md) | #318 | conditional_candidate | RESEARCH Q1/Q2/Q5; docs/audits/DATA43A_ROUTING_QUALITY.md; tools/transitous_quality.py | Auditoria detalha estados, controles, heurísticas, métricas, CLI, nenhuma admissão e limitações; reparar link do plano. Revalidar produtor/consumidores. |
| [DATA8_1_CONTRACT](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/DATA8_1_CONTRACT.md) | #128 | conditional_candidate | RESEARCH Q3; data8_attraction_evidence_model.py; tests/test_data8_attraction_evidence_model.py:25–97 | Identidade, esquema, candidato não conciliado, null, gratuito, projeção pura; confirmar equivalência integral e dependências DATA8.2–5. |
| [DATA8_3_ACCESS](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/DATA8_3_ACCESS.md) | #130 | conditional_candidate | LOG L4; data8_local_access_model.py; tests/test_data8_local_access_model.py:8–59; data/data8_local_access_2026_11.json | 14 registros/7 atrações, direção/estação/entrada, método editorial não oficial, Baden-Baden sem inferência; confirmar snapshot e negativa explícita. |
| [DATA8_4_COSTS](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/DATA8_4_COSTS.md) | #131 | conditional_candidate | FIN F5; RESEARCH Q3; data8_couple_cost_model.py; tests/test_data8_couple_cost_model.py:21–113; data/data8_cost_reference_2026_11.json | Escopo casal, tour opcional Aachen €8,50 histórico, faixas assumidas, desconhecido, FX manual, uma tarifa por destino; confirmar dado original e semântica do produtor. |
| [LOG01C2_PROVISIONAL_PLANNING](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/LOG01C2_PROVISIONAL_PLANNING.md) | #347 | conditional_candidate | LOG L3; docs/audits/LOG01C2_PLANNING.md; tests/test_log01c2_planning.py | Modo opt-in, primário vs qualificado, limites editoriais, integral/pernoite separados, 612 pares e histórico auditado; verificar código e referências. |
| [LOG01D_FARE_EVIDENCE_PLANNING](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/LOG01D_FARE_EVIDENCE_PLANNING.md) | #349 | conditional_candidate | LOG L4; docs/audits/LOG01D_FARE_EVIDENCE_PLANNING.md; log01d_fare_planning_model.py; tests/test_log01d_fare_planning.py | Precedência calendário, moeda/unidade/sentido, grupo e elegibilidade, escopo REC08 e DATA47E, revisão de contagens preservada na auditoria. Não confundir link da auditoria com prompt homônimo. |
| [UX129A_ORGANIZE_VISIT_HOTFIX](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/UX129A_ORGANIZE_VISIT_HOTFIX.md) | #267 | conditional_candidate | UX U1/U3; tests/test_ux120_organizer.py:41–100; ux_planning_journey_ui.py | Reprodução do hotfix com formulário aberto, foco correto, sem mutação e clique sem formulário; confirmar callback atual e PR original. |
| [UX132C4_COMPARISON_SCOPE_GATE](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/UX132C4_COMPARISON_SCOPE_GATE.md) | #275 | conditional_candidate | UX U1/U3; PLANNING P2/P3; tests/test_ux132c3_navigation.py:83–137 | Seletor após confirmação, deselect no-op, shadow preservado; confirmar edit/cancel, escopo stale e ordem atual no produtor. |
| [UX133_COMPARISON_FILTERS](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/UX133_COMPARISON_FILTERS.md) | #279 | conditional_candidate | UX U1/U3; tests/test_ux133_comparison_filters.py:32–84; rec03a_suggestions_ui.py | País/cidade dinâmica, catálogo e paginação, filtros sem afetar CHOICE; conferir reset, shadows e comportamento atual após UX156. |
| [UX143_ITALY_FINANCIAL_SIMPLIFICATION](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/UX143_ITALY_FINANCIAL_SIMPLIFICATION.md) | #464 | conditional_candidate | FIN F5; UX U4; tests/test_ux143_lodging_city_view.py:37–148 | Faixas parciais, ledger, impostos, valores adotados, privacidade e replays; conferir UI/editor e auditorias originais antes de equivalência. |
| [FIN02_HOUSING_FINANCIAL_INTEGRATION](https://github.com/clevertondecker/europe-trip/blob/8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f/docs/prompts/FIN02_HOUSING_FINANCIAL_INTEGRATION.md) | #301 | conditional_candidate | FIN F2/F4; RESEARCH Q3; tests/test_fin02_housing_finance.py:27–218 | Substituição, taxas/caução, escopo, janela, hipótese, cotação privada e revisão; link direto no contrato FIN precisa recuperação imutável. |

### Referências literais verificadas por leitura direta

15 arquivos de entrada, contratos e auditorias DOC02/implementação examinados por caminho e nome exatos (não análise global). Ocorrências no texto:

- CI01A_PARALLEL_VALIDATION.md: nenhuma nesses 15 arquivos (não prova ausência global)
- DATA43A_ROUTING_QUALITY.md: docs/audits/DATA43A_ROUTING_QUALITY.md:3
- DATA8_1_CONTRACT.md: nenhuma nesses 15 arquivos (não prova ausência global)
- DATA8_3_ACCESS.md: nenhuma nesses 15 arquivos (não prova ausência global)
- DATA8_4_COSTS.md: nenhuma nesses 15 arquivos (não prova ausência global)
- LOG01C2_PROVISIONAL_PLANNING.md: nenhuma nesses 15 arquivos (não prova ausência global)
- LOG01D_FARE_EVIDENCE_PLANNING.md: docs/audits/DOC02C1_LOGISTICS_BASELINE.md:56; docs/LOGISTICS_CONTRACT.md:58
- UX129A_ORGANIZE_VISIT_HOTFIX.md: nenhuma nesses 15 arquivos (não prova ausência global)
- UX132C4_COMPARISON_SCOPE_GATE.md: nenhuma nesses 15 arquivos (não prova ausência global)
- UX133_COMPARISON_FILTERS.md: nenhuma nesses 15 arquivos (não prova ausência global)
- UX143_ITALY_FINANCIAL_SIMPLIFICATION.md: nenhuma nesses 15 arquivos (não prova ausência global)
- FIN02_HOUSING_FINANCIAL_INTEGRATION.md: docs/FINANCIAL_CONTRACT.md:47

Links relativos vigentes e referências históricas em auditorias precisam de tratamento individual; preservar snapshots mediante permalink, sem reescrever resultados históricos. Busca indexada mcp GitHub retornou zero para os 12 nomes, inclusive FIN02 com referência conhecida em FINANCIAL_CONTRACT.md:47. API search/code retornou total_count=0 e incomplete_results=true para FIN02, DATA43A e UX129A. Controle positivo falhou: não usar esses resultados para concluir ausência de dependência. Clone local via git ls-remote falhou por DNS github.com. Sem acesso a checkout local integral, a varredura reprodutível de todo texto e padrões dinâmicos ainda não executada; manter candidatos bloqueados. Planejar varredura por leitura direta de blobs ou ambiente autorizado de checkout, sem alterar workflow funcional neste PR. Não acessar/exportar conteúdo privado. Escopo de referências externas permanece explicitamente limitado.

### Status

12/160 especificações iniciais lidas integralmente nesta rodada (7,5%); 12/557 documentos com triagem semântica dirigida nesta fase (2,15%); 11 candidatos condicionais, um retido por baseline única ainda não reconciliada. Zero equivalências finais aprovadas, zero exclusões. Não confundir classificação preliminar de 557 com revisão individual. Prosseguir por lotes e fechar verificação de dependências antes de propor lista de remoção.
