# UX145 — Inventário inicial da jornada (base f4bde87)

Auditoria estática inicial, sem modificar widgets ou produtores. A validação visual e de tarefas será feita após integração das dependências.

| Bloco atual | Responsabilidade | Local proposto / cuidado |
|---|---|---|
| app.py:1430–1460, enter_simulations, restore_simulation, review_focus, modo e prompt de conflito | edição/confirmação | preservar antes dos widgets; não trocar modo implicitamente |
| app.py:1460–1515, ux137f_result/controls, fin05c_comparison, fin04b_primary_estimate, slots UX140 | decisão e montagem | resultado antes dos formulários também na edição; manter ciclo de montagem/execução e paths estáveis |
| app.py:1507+, Moradia e condições, Alimentação, Transporte, Geral | edição | controles por etapa, sob demanda; manter handoff/focus |
| housing_finance_ui.render_housing_evidence | pesquisa, preparação, confirmação | apresentação por identidade comprovada; tabela técnica em detalhes; não alterar produtor ou consentimento |
| financial_quotes_ui._render_housing / render_financial_quotes | pesquisa | Cotações como ponto principal; manter encaminhamento e retorno |
| app.py:1893, ux137f_active_assumptions | estado da edição | mover informações relevantes para categorias sem perder estados de hipóteses e câmbio; preservar placeholder italiano até relatório estar pronto |
| app.py:1960–2050, referência histórica, render_budget_composition, origins/composition | auditoria e dependência de cálculo | recolher em auditoria, mas continuar produzindo composition/origins exatamente uma vez: usados na projeção alternativa; não condicionar ao open do expander |
| app.py:2060–2100, render_route_budget, render_financial_comparison, render_stage_summaries | decisão | preencher slots após avaliação; preservar relatório indisponível e timing_conflicts |
| financial_comparison_ui.render_financial_comparison | decisão/pendências/auditoria | manter cards e delta somente quando comparável; compactar prioridades do produtor, manter diferenças, condições e memória acessíveis |
| route_budget_ui.render_route_budget | decisão/auditoria | composição/passeios/pendências/faixas no contexto; não perder evidência global |
| app.py:2100+, remember_simulation e conciliação histórica | persistência de rascunho/auditoria | não alterar remember_simulation; reunir origem e metodologia |

## Dependências confirmadas
- UX144 #467: apresentação compacta, em implementação; integrar antes de alterar os componentes comuns.
- FIN12A #465: A1 reatividade, A2 equivalência/memória/contrato transitório, A3 vínculos; draft. A UX145 não assume contratos futuros nem implementa equivalência, memória de moradia ou comparação antes/depois. Estabilizar os contratos necessários antes de suas partes dependentes.
- FIN12B #466: impacto de decisões, draft; depende de FIN12A. Não antecipar nesta UX.
- UX134 #287: backlog, sem múltiplos planos.

## Riscos e verificação
A ordem visual de controls/result muda por modo na UX140; há comentário explícito sobre remount de tabs quando desaparece o prompt de conflito. Não mover widgets sem verificar paths e restauração. A hipótese aérea depende da italiana e pode ser invalidada. O resultado histórico, ainda que recolhido, fornece composition/origins ao cálculo fundamentado. As mesmas chaves devem continuar disponíveis para handoffs e QA. Confirmar nos fluxos reais: consulta, editar, seleção de referência, retorno de Cotações, cancelar, revogar e restaurar. Medir interações e conteúdo inicialmente visível nas mesmas fixtures antes/depois; não confundir ocultação com redução de tempo de execução.

Estado: inventário inicial; implementação de UX145 ainda não iniciada, aguardando integração/revisão das dependências.