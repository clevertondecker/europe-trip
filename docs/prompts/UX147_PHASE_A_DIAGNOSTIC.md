# UX147 — Fase A: diagnóstico inicial (14/12/2026)

**Status: parcial / não aprovado.** Base main 5bb9202, proposta 688e5e0, FIN14 #471 aberta no HEAD 1f2bfb1. Capturas do mantenedor + inspeção estática de main e branch; não equivalem à execução em navegador. O ambiente local não resolve github.com e não tem Streamlit instalado. Não houve medição de contraste, CSS computado, cliques ou tempo executada localmente. O commit de QA b48bf20 instrumenta o workflow Visual QA existente, com fixtures isoladas, para obter evidências reais. Confirmar execução, cobertura, imagens e medições antes de concluir o gate; falha ou ausência de evidência é bloqueio, não aprovação. Nenhuma mudança produtiva autorizada pela Fase A.

## Matriz inicial (decisões provisórias)

| Review | Evidência atual | Decisão inicial / alternativa |
|---|---|---|
| 1–2 objetivo e hierarquia | app.py, ramo Simulações; captura real mostra subtotal e vários avisos antes de Despesas por etapa | Aceitar objetivo; adaptar ordem visual mantendo evaluation order e containers dos widgets. Não ocultar pendências materiais. Medir rolagem até tabs e subtotal de cada etapa. |
| 3 CSS | assets/styles.css 265–299 já define tabs com fundo selecionado, min-height 48px, foco e regra mobile; captura mostra aparência nativa quase sem destaque | Inconclusivo quanto à causa; rejeitar novo segmented control por padrão. Investigar DOM e cascata; corrigir seletor/escopo se necessário, manter tabs nativas e estado. |
| 4 ação Personalizar | app.py ux127_custom_simulation e controles; financial_comparison_ui.py mantém ação de consultar cotações | Adaptar: destacar edição existente e contexto, não criar segundo modo ou botão concorrente. Avaliar rótulo e handoff. |
| 5 categorias | financial_comparison_ui.py 200–254 chama stage_expense_distribution_ui e italy_expense_distribution_ui; expense_disclosure_ui.py expense_row_markup já usa numerais tabulares, valor à direita, max-width 920px, details nativo e barra compartilhada; stage_expense_distribution_ui combina estados de linhas | Já resolvido parcialmente; preservar estrutura e denominador, melhorar composição dos detalhes e linguagem; não criar novo renderer independente ou reclassificar cobertura. Investigar espessura e foco do summary. |
| 6 largura | componente compartilhado já tem limite 920px; captura mostra áreas vazias no resumo/agenda | Adaptar somente onde medição comprovar; rejeitar max-width global e limitação adicional indiscriminada. |
| 7–8 Cotações e quarta seção | financial_quotes_ui.py 260–299: três tabs, checkbox fin06c3_quote_context; projeção italiana e coleção privada compartilhada com moradia; quote_research_ui.py 98–127 tem carga explícita, projection_quote_collection separado | Aceitar diferença de finalidade; inconclusivo sobre quarta tab. Preferir acesso contextual claro sem antecipar execução de referências gerais. Avaliar renderização de tabs e preservação de estado antes de mudar. |
| 9–11 imóveis | financial_quotes_ui.py 194–255 já reúne tabela/fontes em expander e detalhe selecionado com preço original, valor conhecido, janela, condições, caução, ação de revisar em Simulações; QA navigation.py já valida seleção e correspondência preço/fonte | Já resolvido parcialmente; adaptar para reduzir distância e repetição de lista/selector; não reconstruir catálogo nem misturar unidades. FIN14 ainda aberta: só exibir acesso/localização/custo combinado quando campos canônicos existirem. |
| 12–13 agenda | ux_planning_journey_ui.py 288–405 usa review_agenda, agrupamentos, data, ações próximas do nome, detalhes em popover, experiências; CSS 1677–1705 já define coluna 6.4rem (4.9rem mobile), gaps, divisores e toque mobile | Adaptar alinhamento e hierarquia, não trocar por cartões. Diagnosticar wrappers Markdown/flex. Limitar extensão das linhas quando benefício comprovado. |
| 14–15 datas e salvar | render_review 406–444 informa organização opcional, status confirmado pelo servidor ou hint; continuidade global possui ação própria | Já resolvido em boa parte; rejeitar novo botão de salvar global e tornar flexível um erro. Avaliar texto de pendências sem alterar semântica. |
| 16–18 entrega, tarefas, arquitetura | QA global já tem fixtures e cenários Simulações, Cotações, Meus destinos, handoff, mobile e ultrawide | Aceitar três incrementos condicionados ao gate; reutilizar testes/cenários, medir esforço real, manter contratos. Não impor redução artificial de componentes. |
| 19 | seção 0 do prompt | Entrega parcial: matriz e plano iniciais; validação em navegador e aprovação da solução ainda necessárias. |

## Esboços conceituais (não são capturas reais)

Simulações: contexto do roteiro e subtotal parcial + pendência material → tabs nativas com estado visível → subtotal da etapa → categorias em linhas → personalização contextual existente → evidências. Categoria Moradia: nome / valor / estado curto; ao expandir, linhas nome + valor, fontes ligadas à respectiva rubrica. Caução separada. Não repetir total da viagem como subtotal de etapa.

Cotações: pesquisa e janela → navegação clara → lista comparável sem duplicação → referência selecionada (preço original, unidade, valor conhecido, localização, condições e ação) → auditoria. Geral deve ser fácil de localizar, porém o checkbox existente pode ser preferível a uma quarta tab eager se o comportamento real confirmar risco.

Agenda: estado de salvamento existente → agrupamento do período → data/estado | destino e ação contextual | detalhes → experiências abaixo, com reflow no mobile. Salvar e organizar continuam distintos.

## Componentes e riscos

Candidatos: app.py apenas organização de containers e rótulos; assets/styles.css corrigir seletor comprovado, escopar; expense_disclosure_ui.py / stage_expense_distribution_ui.py / italy_expense_distribution_ui.py para apresentação; financial_comparison_ui.py para contexto; financial_quotes_ui.py / quote_research_ui.py somente onde redundância comprovada; ux_planning_journey_ui.py para alinhamento. Verificar outros consumidores de helpers antes de editar. Riscos: desmontagem de widgets, alteração de tab/handoff, duplicação de valores agregados, esconder ausência de preço, perda de fontes, carregar coleção privada ou projeção sem intenção, rascunhos/CAS, regressões de foco e tema, ordenação e salvamento da agenda. Mitigar com contratos atuais, testes de paridade, fixtures sintéticas, QA de navegação e verificação de CSS; não alterar produtores/persistência.

## Próximos passos do gate

1. Inspecionar resultados do QA do commit b48bf20 ou posterior. As medições registram DOM, geometria, estilos computados, seleção, scroll e screenshots; não provam por si sós causa da cascata nem usabilidade humana. Conferir erros ux147_baseline_error, imagens, seletor efetivo e contexto. Complementar cenários faltantes (Geral de Cotações efetivamente aberto, agenda com datas definidas, busca/paginação, foco, 200% e tema escuro) e medir tarefas do review com mesmas fixtures.
2. Comparar alternativas, revisar matriz, detalhar esboços e submeter abordagem para aprovação. Se bloqueios persistirem, informar ao mantenedor; não declarar gate concluído.
3. Após aprovação explícita: incremento Simulações; incremento Cotações (coordenar FIN14); incremento agenda. A cada incremento, validar paridade, contratos, visual e tarefas. Review formal e CI final; sem merge automático.

A instrução de iniciar o trabalho foi atendida na fase de diagnóstico e preparação do QA; não é aprovação de uma solução ainda não apresentada.
