# DOC02D2 — Inventário e baseline de UX (em investigação)

Baseline funcional congelada `4253005404c5038bc6e210902a23af3714389876`. Árvore completa: 2034 blobs, 550 Markdown. [Gabarito inicial](../prompts/DOC02D2_UX_NAVIGATION_VISUAL_KNOWLEDGE.md). PR #494. Escopo exclusivamente documental; sem exclusões. Concorrentes no início: #493 FIN16, #367 REC12D4, #365 REC12D2, #287 UX134. Não abrir planos privados.

## Inventário inicial por responsabilidade

| Domínio | Fontes localizadas | Tratamento inicial |
|---|---|---|
| Navegação | ux_navigation.py, ux64_navigation_model.py, ux64_navigation_ui.py, ux_widget_state.py, ux504_guided_journey_model.py, ux504_guided_journey_ui.py, app.py; UX64, UX504, UX52 | Rastrear autoridade, aliases, callbacks, handoffs e restore; não assumir labels históricos |
| Design system | .streamlit/config.toml, assets/styles.css, ux_shared_ui_presentation.py; CSS10, UX81–84 e UX137A–F | Confirmar cascata e componentes realmente consumidos; preservar evidência de decisões |
| Explorar/comparar | UX47/501–504, UX85–88, UX124B, UX152; comparação e ficha única | Rastrear layout, escopo, ações e estados de ausência; PLANNING/LOG governam domínio |
| Planejar | UX63, UX148, UX149, UX151, UX154; journey/editor/grupos/agenda | Confirmar abas, ações, filtros e distinções de foco/estado; não recriar painel redundante |
| Financeiro | UX145–147, UX150, UX153, UX155; FINANCIAL_CONTRACT | Comparar ordem de abas, agrupamentos, hierarquia, rótulos e evidência; não duplicar cálculo |
| QA visual | tools/visual_qa, tools/visual_qa/global_qa, workflows visual-qa/visual-global-qa e UX148–155, UX149_PLANNING_VISUAL_VALIDATION, UX150_PHASE_A_CRITICAL_REVIEW, UX152/153_GATE_A_BASELINE | Separar evidência histórica, scripts, resultados reais e limites; não declarar screenshots revisadas nesta rodada |

## Primeiras verificações de código

| Fonte | Blob SHA | Intervalo / achado |
|---|---|---|
| ux64_navigation_model.py | cc96cb9b22edb37bc5ea643ebe16f1104a2180ca | 8–92: três áreas públicas e tarefas atuais; mapeamento ao router legado; comparação inicia sugestões, handoffs podem sobrescrever intencionalmente; explorar conserva filtros quando aplicável |
| ux64_navigation_ui.py | 40a42be263d6f747569a02471a61470f8e4c2a5f | 10–47: evento obsoleto de outra área/chave ignorado; ferramenta secundária usa chave separada; deselect não altera rota; seleção canônica restaurada antes de montar widget |
| ux_navigation.py | 6273da18a68a9843128d096010897162c6c46652 | 9–309: localizado router interno, quatro áreas, aliases, bootstrap/apply/set_task; leitura integral pendente |
| ux_widget_state.py | 35ccb206c6d9a16cabb83577ae3d9f0126998be0 | 5–48: shadow, validação e guard de callback para chaves removidas; confirmar consumidores e testes |
| ux504_guided_journey_model.py | c64e8ec686c892821433039548f4620a839d0309 | 29, 99–121: projeção e intenção one-shot localizada; sem inferir efeitos além do código lido |
| ux_shared_ui_presentation.py | ff8c3e3f823d4aa2a8142b91d4a9c514268c84cb | 131–186: status textual separado de foco; bandeiras decorativas por país explícito, conflitos/ausência omitem flag, identidade canônica mantida; confirmar consumidores UX155 |
| .streamlit/config.toml | c8c27ee2faae4887fd3ee722f29d71653e205e73 | tema nativo configurado; não deduzir cores finais sem CSS/cascata |
| docs/CSS10_DESIGN_SYSTEM_AUDIT.md | 4428971a583e88814d275b622529ddb4d520ab7b | histórico: CSS único, tokens e preservação de especificidade/breakpoints; não certificou pixels; conferir estado atual |
| .github/workflows/visual-global-qa.yml | 692e8fbadcfc369f9a3f3b07f627a42ae1f30ea1 | 3–132: triggers e perfis condicionais, Chromium Playwright, namespace isolado, artefatos e report; não é gate obrigatório para todo PR |
| tools/visual_qa/global_qa/capture.py | 20b140843885d74f844fc8b258f9b5c216d60cc6 | 29–45, 375–414, 583–665: servidor por fixture, perfil/tema, browser, capturas e falhas; examinar isolamento e verificador de report integralmente |

### Navegação pública confirmada
Explorar: Descobrir, Minha lista, Comparar bases, Cobertura dos dados, Mapa.
Planejar: Visão geral, Meus destinos, Organizar.
Orçamento: Visão financeira, Cotações, Simulações.
O router interno mantém Minha viagem/Meu roteiro separados; camada de apresentação não cria autoridade concorrente. Ferramentas secundárias podem não ter tarefa pública selecionada. Não converter compatibilidade de aliases em garantia de deep link URL.

### Lacunas para próximo incremento
Rastrear testes de navegação e shadow, despacho e ordem de bootstrap, componentes compartilhados/CSS atual, UX149–155 e consumidores de bandeiras, ordem real das abas/estados de cotações, scripts/fixtures/reports de QA e evidências existentes. Medir PRE somente após fechar gabarito dirigido. Nenhum screenshot inspecionado ou gerado, nenhum teste executado nesta rodada; nenhuma certificação visual, WCAG ou serviço autenticado. 

## Incremento 2 — UX149–155, produtores e amostra de asserções

A baseline funcional permanece 4253005404c5038bc6e210902a23af3714389876. Os prompts são especificações e relatos de fase, não comprovação integral de implementação. Não transcrever esboços como interface vigente nem converter referência Tripbase em requisito de copiar o produto externo.

| Fonte | Blob SHA | Natureza / trecho investigado |
|---|---|---|
| docs/prompts/UX151_INTEGRATED_PLANNING_JOURNEY.md | bc31f55fd4bacfe9a0b65735ad929b713b1f7a32 | diagnóstico 8–15, acabamento 64–79; preservar autoridade e reduzir densidade |
| docs/prompts/UX152_BASE_COMPARISON_VISUAL_REDESIGN.md | a80180364e18a02135b92d209c758351b7f54d84 | 10–19, 66–109: comparação, escopo, comparabilidade e QA pareado |
| docs/prompts/UX153_BUDGET_REAL_COST_DASHBOARD.md | f3b44efdaa202b379add90befa4c586808280f40 | 8–34: diagnóstico e esboço, não screenshot |
| docs/prompts/UX155_FINANCIAL_READABILITY.md | 3e1ec4cde9dd7f3176a51f019ee24c2dc05922c7 | 14–42: bandeiras, envelope, comparação, detalhe financeiro |
| docs/audits/UX149_PLANNING_VISUAL_VALIDATION.md | 0b5dccbe7a594339dabc752fb4ad2cf115eabe69 | 3–37: evidência histórica, inspeções parciais, falhas e correções dark, não certificação atual |
| ux_planning_journey_ui.py | 97a641369f2c0ded01d7e841305e4d6e353585b2 | 292–475: busca/filtro/foco/paginação, agenda e bandeira, detalhes e ações |
| ux_planning_journey_presentation.py | c1f2691022aa95d4204a995149948377cd307976 | símbolos 12, 140–169 localizados; leitura de semântica pendente |
| ux87_inline_base_comparison_ui.py | c3dcd2ee382eebe1776fb090fb02bb30107c1208 | 250–420: projeção, áreas, slot de revisão e fallback |
| ux97_comparison_visual_ui.py | fe9a31138395b715ac0977a67a93a59dea5fa49f | 30–153: célula, ressalva visível e tabela com largura mínima |
| financial_dashboard_ui.py | 2f9b48e0330566bc8b8ca6c8ebd38c5c26d9f888 | 284–388: envelope único, promovido/não promovido, memória e ressalvas |
| route_budget_ui.py | 7981fe3f63cd545418cc2ac86eeb339b558c607e | 197–230: slots de recomendação, cobertura e caixa; 328–560 funções/consumidores localizados |
| financial_quotes_ui.py | 9104dd844aec184b86e756de5720fa45e0bfbaff | 339–389: abas de referência/cotações e snapshot privado compartilhado |

### Contratos parcialmente rastreados
- U3.2: render_inline_comparison usa projeção canônica e assunto Resumo/Logística/Custos/Rotina via ux135_area+shadow. Candidatas em pesquisa têm avisos explícitos de incompletude e fluxo próprio, não total comparável inventado. Revisão de base tem outlet preenchido pelo chamador UX114, resumo direto e detalhes em expander. Falha de comparação prática preserva referências documentais, matriz/ressalvas e fontes; não equivale a retorno verificado. Ainda ler ux113/panorama e produtor de destaque UX152.
- U3.3/4: _workspace_matches normaliza acentos/case e usa organized canônico, filtro de etapa/status/busca; edição focal permanece visível e desabilita filtros. Agenda agrupa por etapa, conserva foco além do limite e oferece organizar/editar, detalhes com país, fotos e custos opt-in; bandeira decorativa aria-hidden vem do país de timing apenas no workspace completo. Não inferir país pelo nome. Teste WORKSPACE_LIMIT >=24, fixture 18 destinos todos disponíveis sem botão mostrar mais e uma ação de salvar com store mock; a versão resumida possui passo de oito, limite por etapa; confirmar implementação do passo completo antes de fixar número. Busca e navegação não alteram plano ou grupos. Estado de salvação real continua ARCHITECTURE.
- U4.1: Cotações gerais (financial_quotes_ui 365–389) tem abas Moradia · referências, Minhas cotações, Lua de mel · referências, Geral. Não confundir com abas de detalhe de rubrica; report Itália compartilhado com demais consumidores, coleta privada explícita e exceção de leitura autoritativa para ponteiros ativos conforme FIN. st.tabs não significa execução preguiçosa. A ordem interna das etapas/rubricas ainda requer verificação.
- U4.2: dashboard fundamentado usa recommendation_slot, coverage_slot e cash_slot, recomendação indicativa sem caução dominante e subtotal secundário; aviso material precede caixa. render_planning_reserve chama planning_reserve_summary uma vez e distingue envelope indisponível, zero e desconhecido; caução da referência pode divergir da do envelope; modo promovido não repete KPI, não promovido tem próprio detalhe; memória e sensibilidade separadas. Não confundir subtotal sem reserva geral com despesas sem margens, nem cenários com probabilidades. FIN é autoridade dos valores.
- U2.3/4: bandeiras via helper country_flag / destination_flags, conflito de país ou ausência deixa nome sem bandeira, nomes/IDs mantidos; route_budget_ui usa para linhas/cabeçalhos de destino, não assume país de grupo. CSS scoped e tema nativo não são prova de geometria/pixels.
- U5: UX149 documenta timeout de rerun e checkout sujo no comparativo, contraste 2,42:1 em textos operacionais dark e 1,18:1 na sidebar antes de correções; esses números são históricos e não diagnóstico atual. Não copiar arquivos produtivos/harness para baseline de forma a violar checkout limpo. Diferenciar renderer equivalente controlado de overlay que adultera produto; examinar workflows específicos. Placeholders de imagens remotas bloqueadas por design em fixtures não provam falha em produção. Inspeção de algumas capturas não cobre todas.

### Testes — asserções de amostra efetivamente lidas
| Teste | Blob SHA | Evidência |
|---|---|---|
| tests/test_ux154_workspace.py | ea86214d0e7c388866f646cb8b49a28c459a9692 | 9–110: busca sem acentos, organized, vazio, foco, plano/grupos preservados, 18 destinos e store mock, sem duplicar ação de salvar |
| tests/test_ux155_country_flags.py | eb3b1a7827a770fd65d45922c4ebbd9f9b45beff | 9–41: países/aliases, conflitos omitidos, nomes e dados intactos |
| tests/test_ux155_reserve_presentation.py | 38a02d175505f1d81e2d2d5fe9f6f2ec43b4d386 | 16–84: escape, precisão, unknown≠0, um produtor por consumidor, memória/FX/issues, sem mutação |
| tests/test_ux152_summary_presentation.py | ebab761b0b1ac9790da86bdbfa3a2695c81bbc7f | 10–106: disclosure de proximidade, ordem, limites, destaque só custo completo comparável e empates, denominador comum não certifica vantagem logística |
| tests/test_ux155_outing_presentation.py | 0bffaeb23aaff852a3dc95836bb55be15dcd5fa4 | 7–58: unidade/incidência/data/fonte, contexto de transporte sem adoção, detalhe preservado |

Nenhuma suíte executada neste incremento, nenhum screenshot inspecionado. Próximo: completar U1 navegação/handoffs e testes, U2 CSS/componentes/consumidores, U3 panorama/ficha/organizador e jornada, U4 rubricas e comparação financeira, U5 contrato do report/fixtures/artefatos. Congelar PRE apenas após rastrear os 20 critérios; sem candidato nesta rodada.
