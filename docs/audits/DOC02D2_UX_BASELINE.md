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
