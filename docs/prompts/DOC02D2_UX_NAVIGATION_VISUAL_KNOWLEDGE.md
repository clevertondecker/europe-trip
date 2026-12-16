# DOC02D2 — UX, navegação, legibilidade e QA visual

## Escopo e autoridade

Continuação DOC02 (#484), C1 (#489), C2 (#491), D1 (#492), integrados. Baseline congelada `4253005404c5038bc6e210902a23af3714389876` (2034 blobs, 550 Markdown, árvore não truncada). Atue como Staff Engineer Python/Streamlit com foco em UX, acessibilidade e regressão: consolidar decisões vigentes em orientação curta e seletiva, **sem implementar redesign neste PR**. Código/testes integrados prevalecem; uma proposta ou captura histórica não prova estado atual. Reutilizar AGENTS, índice, contratos [FIN](../FINANCIAL_CONTRACT.md), [LOG](../LOGISTICS_CONTRACT.md), [PLANNING](../PLANNING_CONTRACT.md), [ARCHITECTURE](../ARCHITECTURE_CONTRACT.md). Não duplicar regras de domínio, autorização ou persistência. D3 cobrirá pesquisa/qualidade de dados, E remoções individuais, F auditoria global.

Concorrência inicial: FIN16 #493, REC12D4 #367, REC12D2 #365, UX134 #287. Conferir sobreposição literal e semântica a cada gate, não promover trabalho aberto a comportamento vigente. Sem mudança de código, CSS, assets, testes, workflows, dados, dependências ou configurações; sem exclusões, sem abrir planos privados/segredos. Não executar fluxos autenticados nem publicar dados; usar fixtures sintéticas e evidências existentes.

## Protocolo

1. Inventariar documentos e produtores de UX por domínio, não apenas número do prompt. Reutilizar DOC02A e manifestos DOC01. Separar histórico, vigente, parcial, supersedido, proposta ativa e evidência única; rastrear consumidores, testes, scripts de captura e relatórios. Não presumir equivalência entre UX81–84, UX137, UX149–155 ou telas atuais sem leitura de implementação.
2. Congelar gabarito U1–U5 abaixo refinado por código/testes antes do candidato. Registrar refs/blob/intervalos e bytes UTF-8 por seleção repetida, separar docs/código/testes; mesmo código/teste e mesmos contratos de domínio na comparação. Preferir avaliação independente se disponível; se não, declarar método dirigido. Não alegar economia real de tokens ou latência.
3. Investigar conflitos e regressões visuais; registrar proposta funcional separada quando necessário. Nenhuma captura inventada: diferenciar inspeção de código, AppTest, DOM/computed style, captura real, review humano e CI. Não declarar conformidade de acessibilidade integral ou visual por teste estrutural.
4. Consolidar entrada canônica única se justificar ganho; manter evidências originais e links; só atualizar AGENTS e índice após paridade e métrica. Sem novos componentes/design system paralelos.

## Gabarito inicial — cinco tarefas, vinte critérios

### U1 — Navegação e continuidade da jornada
1. Identificar áreas/tarefas públicas atuais, ordem, aliases legados, fonte única de rota, bootstrap e despacho; não inferir a navegação pelo README antigo.
2. Contexto global vs local, origem/retorno de handoffs, atalhos e estado exploratório, deep links se efetivamente suportados; uma jornada não deve duplicar tela/autoridade.
3. Callbacks, rerun, widget keys, valores shadow e mudança pré-widget; preservar filtros, abas e foco válidos, invalidar contexto obsoleto; testes de transição.
4. Conta, ajuda, salvar e recuperação: acesso consistente e rótulos sem falsa confirmação; link ARCHITECTURE; preservar estado oficial na navegação.

### U2 — Design system e hierarquia visual
1. Theme Streamlit, CSS compartilhado, componentes reutilizáveis e tokens existentes; localizar produtores/consumidores, não introduzir CSS ad hoc indiscriminado.
2. Hierarquia título/contexto/KPIs/decisão/ações/evidências, contraste e separação, tipografia, espaçamento, alinhamento; distinguir padrão realmente integrado de esboço ou preferência histórica.
3. Legibilidade desktop/mobile, overflow, tabelas, cartões e estados de vazio/erro/ausência; ícones e bandeiras se comprovadamente integrados; nomes/contraste/foco acessíveis sem alegar certificação WCAG.
4. Fotos, mapa, créditos e fallback, escaping/URLs e limites de carregamento; link ARCHITECTURE A4, não duplicar política de licença ou criar representações concorrentes.

### U3 — Explorar, comparar e planejar
1. Descoberta/wishlist e comparações por escopo; navegação e apresentação mantêm seleção, prioridades e decisões separadas; link PLANNING P1–P3.
2. Comparação de bases, ficha única e detalhe progressivo; indicadores de distância/tempo/evidência/ausência não viram ranking ou promessa logística; link LOG.
3. Jornada de planejamento: visão geral, organização, destinos, grupos, agenda/revisão; UX149/151/154/155 efetivamente integradas, sem recriar painéis redundantes; confirmar ações reais e superfícies.
4. Filtros, busca, paginação, expansão, seleção, edição e estado vazio; preservar plano, datas, destinos e contexto ao navegar; não trocar commit explícito por interação visual.

### U4 — Orçamento e apresentação financeira
1. Resumo de viagem, despesas, simulações e cotações: localizar cada tarefa/aba, produtor e autoridade; ordem atual e diferenças entre consulta, editor, evidência, adoção.
2. UX150/151/153/155: hierarquia do envelope, valores relacionados sem dupla incidência, distinção recomendação/despesa/margem/caução/caixa; link FIN F1/F4, não recalcular valores na camada visual.
3. Progressive disclosure, abas e organização das cotações por etapa/rubrica; evitar excesso de texto e repetição, preservar controles e referências importantes; validar ordem/labels atuais por código/teste.
4. Rastrear diferença entre oficial/simulação, dados incompletos, estimativa, evidência, status e ações; manter antes/depois e impacto financeiro sem confundir preview com adoção; link FIN e PLANNING.

### U5 — Como validar uma alteração de UX sem regressão
1. Definir baseline/candidato na mesma jornada, fixture, viewport, tema e renderer; capturas desktop/mobile, estados e ações; separar screenshots históricas de resultado atual.
2. Identificar scripts e workflows reais, cenários, artefatos/reports, gates e isolamento; DOM, computed styles, contraste, overflow e ações verificáveis; sem inferir execução por existência de workflow.
3. Testes de navegação, estado/ação e contratos; AppTest vs navegador real, mock vs serviço autenticado; sem alegar visual aprovado só por CI verde.
4. Review formal por severidade, inspeção de evidência visual quando necessária, correções, comparação de resultados e limites; nenhum dado privado, nenhuma regressão aceita silenciosamente. Gate de merge separado.

## Mapa inicial localizado na árvore
- `ux_navigation.py`, `ux64_navigation_model.py`, `ux64_navigation_ui.py`, `ux_widget_state.py`, `ux504_guided_journey_{model,ui}.py`, `app.py`.
- `assets/styles.css`, `.streamlit/config.toml`, `ux_shared_ui_presentation.py`, `docs/CSS10_DESIGN_SYSTEM_AUDIT.md`, UX81–84/137.
- UX47/501–504, UX124B, UX152, UX149/151/154, UX150/153/155; confirmar documentos, código e consumidores atuais.
- `tools/visual_qa/` e `tools/visual_qa/global_qa/`, workflows visual-qa, visual-global-qa, UX148–155 e capturas dirigidas. Preservar evidências e limitações. Não inventar pipeline obrigatório para todo PR.
- `docs/audits/UX149_PLANNING_VISUAL_VALIDATION.md`, UX150 phase A, UX152/153 gate A, relatórios/fixtures associados; classificar cronologia.

## Gates
A. Inventário dirigido, gabarito refinado e baseline por tarefa congelada antes do candidato.
B. Candidato enxuto com paridade 20 itens, links, métricas antes/depois e ressalvas; se ganho não demonstrado, manter fontes/ajustar roteamento.
C. Roteamento AGENTS/índice após paridade; comparar árvores contra main sincronizada, preservar blobs não Markdown e originais; revisar concorrência.
D. Review formal por severidade, correções, CI completa do HEAD (checks, quatro shards, validate), aceite e autorização explícita do mantenedor. Draft até aceite; nenhuma exclusão. QA visual real exigida para mudança funcional posterior, não prometer nova aparência neste PR documental.
