# UX137F — Orçamento e simulações

## Fase 6 — objetivo e problema do usuário
Compreender total considerado, limites, pendências e efeito de alternativas, preservando a composição financeira e os dados.
## Escopo, dependências e não objetivos
PR #420; F01–F08. Gate anterior aprovado: predecessores necessários integrados ou dispensados com evidência e aprovação; eventual reordenação autorizada. Base temporária QA02B enquanto não integrado; sincronizar/retarget main antes de executar. Arquivos de partida: budget_sections_ui.py, route_budget_ui.py/model, financial_quotes_ui.py, app.py, official_budget_model, FIN06B/B1/B2/C1/C2/C3, LOG01D e ledger FIN04A. Não ampliar escopo, alterar regra de negócio ou abrir PR extra; outras fases têm seus próprios gates.
## Gate de necessidade e protocolo comum
Ler [QA02B — roadmap, gates, QA e protocolo](../qa/QA02B_VISUAL_AUDIT.md). Não iniciar implementação sem revalidar IDs, confirmar causa/sobreposição, apresentar escopo residual e obter aprovação. Implementar, reduzir, converter em regressão ou dispensar; respeitar gate anterior e autorização de merge/avanço. Usar registro do módulo em `docs/qa/implementation/UX137F.md` para resultados/evidências, não duplicar auditoria. Critérios abaixo são para problemas residuais ou regressão; não obrigam redesign. Comparar jornada/interações/contexto antes/depois, não apenas scroll/altura.

## Subetapas de implementação (somente após gate de necessidade)
1. Reconciliar F01–F08 com FIN06B/B1/B2/C1/C2/C3 e FIN04A. B2 já consolidou subtotal/KPIs/distribuição/revisão; C2 já tem referências e transferência explícita. Só corrigir problemas comprovados, não reconstruir dashboard.
2. QA-B2 antes da refatoração se não antecipado: inicial oficial, alternativa real por base/duração, projeção e hipótese atualizadas, TripPlan íntegro, reset e retorno conforme contrato FIN06B1. Não exigir diferença monetária artificial.
3. Valores íntegros; subtotal/pendências compreensíveis, reserva uma vez, caução fora das despesas, ação contextual, pesquisa/provisão/hipótese/adoção distintas. Reusar ledger/read models e controles existentes.
4. Atual e alternativa, premissas alteradas, impacto por categoria, diferença e despesas desconhecidas próximos dos controles; avançados por categoria com resumo das hipóteses ativas recolhidas. Preservar rascunhos/consentimentos/FIN06B1, transferência FIN06C2 e persistência. Subtotais incompletos não comprovam economia.
5. Paridade financeira com mesmas entradas, ausência de dupla contabilização, testar revisão/reset/cancelamento. F pode ser reduzido ou convertido em regressão; mesmo assim, após gate 6 aprovado e autorização, fase 7 permanece neste PR. Sem motor financeiro, ledger, mecanismo de adoção ou PR de validação novo.

## Critérios específicos e rastreabilidade
| ID (achado no QA02B) | Comportamento esperado / critério de aceite | Teste/regressão |
|---|---|---|
| F01 | Valores monetários integrais em 390px, incluindo extremos e zero; ausente distinto, sem arredondamento silencioso. | D/M finance; QA-B1; valores de fixture e novos dados sem fixar R$ antigo. |
| F02 | Subtotal, reserva incluída, caução separada e pendências identificáveis juntos; preservar ledger e revisar duplicação com FIN06B2. | D/M finance; paridade rubricas/reserva/caução, FIN06C2. |
| F03 | Rubrica com valor/status/ação contextual e proporção verdadeira; parcial não implica custo integral; reaproveitar linhas FIN06B2. | D/U finance; paridade distribuição e links de revisão. |
| F04 | Preço original, conversão, janela, fonte e aplicabilidade acessíveis em 390px; preservar privacidade e histórico. | D/M quotes, private somente fixture segura/autorizada; filtros e origem. |
| F05 | Oficial/alternativa distinguíveis, alteração base/duração e resultado próximos; reset restaura contexto, não TripPlan. | QA-B2, D/M simulations/alternative/custom; read model e snapshot. |
| F06 | Controles aplicáveis e hipóteses ativas claros; ajustes avançados acessíveis; alternativa persiste e não há exclusão de opção. | D/M/U custom; ativar/desativar, navegar, revisar categoria e retornar. |
| F07 | Diferença aritmética não é economia se parcial; escopo comparável e lacunas junto do valor; paridade com fontes e composição. | D/M simulations, fixture equivalente/incompleta/ausente; ledger e FIN06. |
| F08 | Reusar renderizadores e evitar repetição semântica; FIN06B1 e transferência complementar C2 preservam rascunho e confirmação. | D finance/custom; adoção por direção, faixa adicional, revisar/reset/cancelar, paridade. |
## Condição de encerramento — Gate Fase 6
QA-B2 corrigido antes da simulação; orçamento legível, modos funcionalmente distintos e escopo claro, paridade de cálculo e ausência de dupla contagem. Gate Fase 6 separado do final Fase 7.
Registrar resultados/evidências por ID, testes, justificativa dos não implementados, riscos e decisão de gate conforme QA02B. Escopo reduzido/dispensado exige aprovação explícita; não avançar nem mergear automaticamente.

## Fase 7 — validação integrada (gate separado, neste PR)
Após aprovação explícita do gate 6, mesmo se o escopo financeiro for reduzido, repetir a jornada inicial do QA02B em sessão coerente e comparar as mesmas tarefas/premissas. Usar protocolo e gate final definidos no QA02B; consolidar 48 IDs com links aos registros e evidência, demonstrar problemas eliminados, etapas simplificadas, atrito, funções preservadas, regressões e pendências. Não criar novo PR, não declarar todos resolvidos pela CI, não encerrar sem autorização.
