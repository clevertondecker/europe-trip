# UX137A — Fundação visual compartilhada

## Fase 1 — objetivo e problema do usuário
Reduzir o atrito transversal e garantir leitura e ações utilizáveis nas 11 atividades, sem reconstruir o frontend.
## Escopo, dependências e não objetivos
PR #415; A01–A10. Gate Fase 0 aprovado e QA02B integrado após autorização. Base temporária QA02B enquanto não integrado; sincronizar/retarget main antes de executar. Arquivos de partida: app.py, ux_shared_ui_presentation.py, ux64_navigation_ui.py, planning_context_ui.py, continuity_ui.py, sidebar_account_ui.py. Não ampliar escopo, alterar regra de negócio ou abrir PR extra; outras fases têm seus próprios gates.
## Gate de necessidade e protocolo comum
Ler [QA02B — roadmap, gates, QA e protocolo](../qa/QA02B_VISUAL_AUDIT.md). Não iniciar implementação sem revalidar IDs, confirmar causa/sobreposição, apresentar escopo residual e obter aprovação. Implementar, reduzir, converter em regressão ou dispensar; respeitar gate anterior e autorização de merge/avanço. Usar registro do módulo em `docs/qa/implementation/UX137A.md` para resultados/evidências, não duplicar auditoria. Critérios abaixo são para problemas residuais ou regressão; não obrigam redesign. Comparar jornada/interações/contexto antes/depois, não apenas scroll/altura.

## Subetapas de implementação (somente após gate de necessidade)
1. Investigar app.py, navegação, ux_shared_ui_presentation.py, estilos e consumidores reais. Verificar QA-B1; se não antecipado na Fase 0, corrigir antes de UI com negativos/positivos conforme QA02B.
2. Hierarquia consistente, ação principal perto do início, espaçamento/alinhamento, responsividade de cards/KPIs/controles e valores monetários; reduzir redundância administrativa mantendo recuperação e alertas. Usar page_header, kpi_cards, section_heading, next_action/status_indicator se adequados.
3. Corrigir contraste/foco/legibilidade nos componentes afetados; azul/petróleo como referência, não recoloração abrangente. Extrair componente apenas se houver reutilização concreta, sem framework CSS, camada genérica ou design system paralelo.
4. Preservar callbacks, keys, handoffs, estado; validar 11 atividades. Registrar problemas locais para seus donos, não refatorar todos os módulos aqui.

## Critérios específicos e rastreabilidade
| ID (achado no QA02B) | Comportamento esperado / critério de aceite | Teste/regressão |
|---|---|---|
| A01 | Área, tarefa e ação principal precedem ajustes secundários; em desktop 900px início da tarefa visível quando viável, sem omitir contexto. | D/overview, organize, discover, italy-route; conferir ordem DOM e clique/retorno. |
| A02 | Título de tarefa inequívoco, sem duplicação semântica; níveis e espaçamentos coerentes com variantes existentes. | D/overview, research-tasks, comparison-summary, coverage; headings e tokens. |
| A03 | 390px: texto/CTA/valor essencial integral, sem quebra letra a letra; main scrollWidth ≤ clientWidth+2; scroll local indicado permitido. Resolver compartilhado; B/C/F donos dos resíduos. | QA-B1 negativo/positivo; M/discover, finance, logistics; clique e leitura. |
| A04 | U: colunas analíticas legíveis e alinhadas, rótulo junto ao valor; não exigir preencher toda largura ou esticar texto. | U/comparison-five, simulations-custom; D/M regressão; medir largura útil e colunas. |
| A05 | Uma indicação por estado/propósito; recuperação, conta e erro crítico acessíveis, sem falsa promessa de salvar. | D/overview, wishlist-empty; anônimo e autenticado autorizado/fixture; backup/restore. |
| A06 | Fonte, ressalva material e ação acessíveis no contexto; detalhes secundários sob demanda, nenhum campo essencial removido. | D/finance, comparison-costs, italy-housing; abrir detalhes e conferir paridade. |
| A07 | Reusar tokens e azul/petróleo como referência; foco/alerta/seleção distinguíveis; contraste texto sólido alterado ≥4,5:1 normal ou ≥3:1 grande, exceções justificadas. | D/coverage e summary, teste de teclado e contraste; não recolorir sem benefício. |
| A08 | Mídia e fallback proporcionais à tarefa, créditos/licença mantidos; recurso externo bloqueado não prova defeito produtivo. | D/discover-filtered, M/destinations/map; imagem local/ausente, externo autorizado. |
| A09 | Ação principal distinguível e KPIs íntegros no mobile; ações secundárias acessíveis e estado preservado. | M/overview, finance, organize; clique/retorno vazio/preenchido. |
| A10 | QA-B1 identifica largura/truncamento de elemento específico, registra evidência e falha controlada; positivo passa; não usar somente scrollWidth/altura. | Testes unitários do detector e Playwright focado; smoke das 11 atividades. |
## Condição de encerramento — Gate Fase 1
QA-B1 validado antes da refatoração; 11 atividades e navegação/retornos testados, sem regressão funcional, sem alteração de regra; contratos visuais reutilizáveis mínimos e resíduos atribuídos a B–F.
Registrar resultados/evidências por ID, testes, justificativa dos não implementados, riscos e decisão de gate conforme QA02B. Escopo reduzido/dispensado exige aprovação explícita; não avançar nem mergear automaticamente.
