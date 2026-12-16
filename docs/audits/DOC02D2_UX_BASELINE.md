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

## Incremento 3 — fechamento dirigido do gabarito

| Fonte | Blob SHA | Trecho de controle |
|---|---|---|
| app.py | c3ffeae46310841767614a0061ac6aaa8ca16e48 | 70–132 restore/intenções pré-widget, 171 CSS, 330–333 conta/salvar, 417–428 navegação, 517/753/767 planejamento, 687/691/1184 atalhos, 1413–1419 orçamento, 1507–1538 tabs, 2086–2141 projeção |
| assets/styles.css | aa63d289c0deaf46888e89923b7990ad355be385 | 5–10 tokens, 1997–2267 Planejar, 2268–2516 financeiro/escopos, 2517–2696 workspace e UX155 |
| ux113_comparison_panorama_ui.py | 4fbee79efaec32c28b3f5dbbc928f146c46ed7e9 | 24–103 status/escopo, 177–230 fallback e resumo |
| ux136d_summary_presentation.py | 81bb2b675d9085b15c325d67200a6ef02e279c41 | 129–156 matriz scroll local, sticky e foco; 164–206 fatos/escopo |
| ux124_city_profile_ui.py | 13546320245d90b55ca0d70c560b4caf2d2736b1 | 512–526 ficha única, personalização de prioridades, assunto e prefixo |
| ux502_destination_interests_ui.py | 82ba9527f33269ab9614ea37132cdd6f2e325302 | 79–95 contexto wishlist read-only; 159–234 ações |
| ux_planning_journey_model.py | 55a573144310dee6c3c965d3999c425f30d081c1 | 10–82 projeção/next/editor_next, 84–157 contexto/agenda |
| ux121_overview_ui.py | 2c3c76741d3415f51d208c4b2b313c62d5ae4d42 | 161–234 visão geral e CTA |
| budget_sections_ui.py | 5718ab0f85c53b7c9da4fb11389365c97315d8af | 13–56 dashboard fundamentado, agrupamentos costs/evidence/history; 94–106 detalhe |
| financial_comparison_ui.py | 60a3762cb8a3a4c0862fe2859a0cf4d9df2a219c | 48–180 delta, escopo, duas projeções; 223–277 sumários por etapa |
| financial_review_handoff.py | 6351fdc6d1fbb34ad374be503dff740abdd32d88 | 14–37 etapas e shadow, 41–171 revisão e simulação |
| stage_expense_distribution_ui.py | c8771bd3132a011409024b0d2a1964a02a4186a7 | 301–348 distribuição reconciliada e fallback |
| italy_expense_distribution_ui.py | 50465d2989fdfa84f06ebdeb8ff9339f11b3b928 | 302–348 distribuição/margem italiana |
| tools/visual_qa/global_qa/report.py | 0be7af63d98153ee30328957eba2f4af5c5244bb | 10–128 valida tiles contíguos, SHA, cenário, fixture, viewport/tema, geometria, evidências e PNG íntegro |
| tools/visual_qa/global_qa/scenarios.py | d6aacb9b9bec4eb4784780165cb5ad3e8317656a | 82–135 cinco perfis e seleção; inventário cobre 11 tarefas, não produto cartesiano |
| tools/visual_qa/global_qa/isolation.py | 25c12aeb4047488808babb93ef5926600840642b | 7–22 Linux loopback only, rejeita secrets, ambiente allowlist/HOME sintético |
| .github/workflows/ux155-comparable-renderer.yml | ca1b3cb6c4862c1f9e74d75e8274dd1b7081e80a | 37–154 renderer real isolado com ledgers sintéticos; comparação de totais, overflow/contraste/screenshots; não fluxo completo de viagem |

### Regras verificadas e limites

- U1: bootstrap_ux converte compatibilidade legada; app aplica recuperação e intents antes de widgets, com restore, identidade e regras ARCH. UX504 request one-shot validado; request_planning leva identity/plan_id, apply descarta incompatível, não confirma plano. render_guided_home importado mas sem chamada no app; atalhos contextuais efetivamente usados. Não reativar home histórica. select_public_task troca foco/rota, preserva seleção manual, área Explorar e wishlist compartilham ferramenta interna; shadow não ressuscita chave invalidada e deselect em navegação é no-op. Nenhuma prova de deep links URL.
- U2: config nativa distinta de cascata CSS. app carrega styles.css; :root único e tokens legados/atuais; repetir seletor pode ser necessário em breakpoint/especificidade. Helpers compartilhados produzem HTML escapado read-only, variantes, KPIs individuais para colunas nativas, status textual e foco separados. Ações reais são widgets nativos. UX149/151/154/155 usam marcadores/keys escopados; 44px é regra de controles específicos, não WCAG integral. Mídia/URL/licenças em ARCH A4; não confundir fallback visual isolado com disponibilidade.
- U3: UX151 contexto de comparação da wishlist por reconcile_scope puro, não reconciliação mutante em leitura; comparar bases com áreas e seleção canônicas, não promoção automática. Ficha UX124 única por base/prefixo e assunto, personaliza rotas sem alterar pesquisa. UX152 disclosure e matriz preservam relação critério/cidade, scroll local e aviso, não criar score. Agenda completa WORKSPACE_LIMIT=24 **por etapa**, resumida passo 8; filtro cobre universo antes da paginação; manter foco e ações, pendências separadas, organizar não confirma reservas. Projeção read-only e next/editor_next distintos; CTA depende do estado. Guardar detalhes de autoridade no PLANNING.
- U4: navegação real de Simulações tem tabs Itália, Temporada europeia, Geral (restore_review_stage, chave nativa com callback); monta todas no rerun, placeholders ordenam apresentação independentemente da avaliação. Consultas/distribuição/editor/evidências dependem do contexto; não prometer tabs Resumo/Distribuição/Margem/Editor/Evidências universalmente. Dashboard usa três agrupamentos de detalhe (custos, evidências, histórico); Cotações possui suas quatro abas próprias. Renderização de comparação atual/alternativa usa modelo canônico, aviso de escopo/cobertura, delta None=Não comparável, zero legítimo e diferença aritmética não economia. Não misturar reserva/caução com despesas, não recalcular ledger na UI. Referências contextuais não somadas, ações diretas preservadas.
- U5: matriz global tem desktop 1440×900, notebook 1280×800, mobile 390×844, ultrawide 3440×1440 e dark 1440×900; subconjuntos prioritários para mobile/ultrawide, não todas combinações. Captura browser por fixture, namespace isolado, HOME sintético, sem secrets, manifests com SHA/tema/cenário e tiles contíguos, PNG verificado. Report distingue diagnósticos e falhas; não inferir que toda issue de contraste é gate. UX155 renderer comparável é ensaio sintético explícito, não jornada completa. QA pareado exige mesma tarefa/fixture/viewport/tema/renderer, checkout limpo e critérios comparáveis; inspecionar imagens reais e ações quando houver mudança visual. Este PR não muda UI; não exige nova captura para afirmar equivalência de blobs, não certifica qualidade visual atual. CI padrão e review semântico obrigatórios.

### Testes complementares — asserções lidas
| Teste | SHA | Evidência |
|---|---|---|
| tests/test_ux64_public_navigation.py | 3f56c0e47b928ecc69aac61d4d52baefe7880edf | 11–72: 3 áreas, rotas legadas, wishlist, seleção manual e AppTest |
| tests/test_ux_widget_state.py | b8a40770b44d621ef4abd6cab93a6b6483b49f7a | 9–60: reset, callbacks inválidos, deselect e shadow |
| tests/test_ux81_shared_presentation.py | a7d402409dfe0be5a7b49d4bc5e558ac27309f41 | 14–58: escape, status/foco, cards, sem botão HTML falso |
| tests/test_css10_stylesheet.py | 2c67aa8d37a3bd682f31ec3fe68fa15d9361c740 | 23–72: root, tokens, foco, mobile e AppTest, não pixels |
| tests/test_ux_planning_journey.py | 30e43b902aa1b152a36885986d1b131739ec7965 | 17–104: next, identidade/handoff, contadores globais/etapa e não mutação |
| tests/test_ux155_comparison_presentation.py | 45b38a879fb92875daa5589577c93b8944262dd2 | 9–61: delta zero/None, reserva, caução, CTA, sem mutação |
| tests/test_qa02a_global.py | b543d9f537fb4957357f6130fb70190e20e82237 | 10–64: inventário, perfis, hipóteses reais em fixture, modelo canônico |

Gabarito congelado U1–U5 com 20 critérios do prompt, refinado pelas distinções acima; restrição: avaliação dirigida, não independente. Próxima medição PRE por tarefa: AGENTS, índice, históricos pertinentes, trechos canônicos de domínio preservados no POST, fontes code/test selecionadas por intervalos inclusivos 1-based, UTF-8 sem LF adicional para recortes, integral quando indicado. Cada acesso repetido conta por tarefa; não mede bytes efetivos de rede, tokens ou latência. Nenhuma captura nova ou suíte executada nesta auditoria.

### PRE U1 — navegação e continuidade

D = docs substituíveis; F = docs fixos no POST; C = código; T = testes. SHA de baseline fixa.

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | c2396221eafe6c43a5fb11f64882df35ce55a365 | integral | 3776 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | ce86dfecc1b9bc36d2b0f45b663c67da9ba095a4 | 40–64 | 4235 |
| D | docs/prompts/UX64_NAVIGATION_AND_CONTEXTUAL_HELP.md | f6ab017e952867ad6ba61917f52545d667a80491 | 18–81 | 9579 |
| D | docs/UX504_GUIDED_NAVIGATION.md | 692fe07bbf0c69d92ffa567d07479826a6661dc8 | 17–41 | 3498 |
| F | docs/ARCHITECTURE_CONTRACT.md | 51ad5140080ab26e524e01666efcad50399a818f | 27–36 | 4246 |
| C | app.py | c3ffeae46310841767614a0061ac6aaa8ca16e48 | 70–132 | 3940 |
| C | ux64_navigation_model.py | cc96cb9b22edb37bc5ea643ebe16f1104a2180ca | integral | 4386 |
| C | ux64_navigation_ui.py | 40a42be263d6f747569a02471a61470f8e4c2a5f | integral | 2094 |
| C | ux_navigation.py | 6273da18a68a9843128d096010897162c6c46652 | 135–269 | 6896 |
| C | ux_widget_state.py | 35ccb206c6d9a16cabb83577ae3d9f0126998be0 | integral | 2281 |
| C | ux_planning_journey_ui.py | 97a641369f2c0ded01d7e841305e4d6e353585b2 | 41–95 | 2684 |
| C | ux504_guided_journey_model.py | c64e8ec686c892821433039548f4620a839d0309 | 99–121 | 1040 |
| T | tests/test_ux64_public_navigation.py | 3f56c0e47b928ecc69aac61d4d52baefe7880edf | 11–72 | 3375 |
| T | tests/test_ux_widget_state.py | b8a40770b44d621ef4abd6cab93a6b6483b49f7a | 9–60 | 2537 |
| T | tests/test_ux_planning_journey.py | 30e43b902aa1b152a36885986d1b131739ec7965 | 41–54 | 796 |

Total U1: D+F=25334; C=23321; T=6708; F=4246; total=55363; 15 seleções.

### PRE U2 — design system

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | c2396221eafe6c43a5fb11f64882df35ce55a365 | integral | 3776 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | ce86dfecc1b9bc36d2b0f45b663c67da9ba095a4 | 40–64 | 4235 |
| D | docs/CSS10_DESIGN_SYSTEM_AUDIT.md | 4428971a583e88814d275b622529ddb4d520ab7b | integral | 3363 |
| D | docs/prompts/UX81_SHARED_DESIGN_SYSTEM.md | 7983f342553fa0a58e09448a5b86c6c6a4c2ecf7 | 13–80 | 7590 |
| D | docs/audits/UX149_PLANNING_VISUAL_VALIDATION.md | 0b5dccbe7a594339dabc752fb4ad2cf115eabe69 | 19–37 | 4853 |
| D | docs/prompts/UX155_FINANCIAL_READABILITY.md | 3e1ec4cde9dd7f3176a51f019ee24c2dc05922c7 | 14–17 | 1211 |
| F | docs/ARCHITECTURE_CONTRACT.md | 51ad5140080ab26e524e01666efcad50399a818f | 47–56 | 3173 |
| C | .streamlit/config.toml | c8c27ee2faae4887fd3ee722f29d71653e205e73 | integral | 130 |
| C | assets/styles.css | aa63d289c0deaf46888e89923b7990ad355be385 | 5–15 | 515 |
| C | assets/styles.css | aa63d289c0deaf46888e89923b7990ad355be385 | 1997–2139 | 6983 |
| C | assets/styles.css | aa63d289c0deaf46888e89923b7990ad355be385 | 2517–2696 | 9580 |
| C | ux_shared_ui_presentation.py | ff8c3e3f823d4aa2a8142b91d4a9c514268c84cb | integral | 7218 |
| T | tests/test_ux81_shared_presentation.py | a7d402409dfe0be5a7b49d4bc5e558ac27309f41 | 14–58 | 2539 |
| T | tests/test_css10_stylesheet.py | 2c67aa8d37a3bd682f31ec3fe68fa15d9361c740 | 23–72 | 2930 |
| T | tests/test_ux155_country_flags.py | eb3b1a7827a770fd65d45922c4ebbd9f9b45beff | 9–41 | 1894 |

Total U2: D+F=28201; C=24426; T=7363; F=3173; total=59990; 15 seleções.

### PRE U3 — exploração, comparação e planejamento

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | c2396221eafe6c43a5fb11f64882df35ce55a365 | integral | 3776 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | ce86dfecc1b9bc36d2b0f45b663c67da9ba095a4 | 40–64 | 4235 |
| D | docs/prompts/UX151_INTEGRATED_PLANNING_JOURNEY.md | bc31f55fd4bacfe9a0b65735ad929b713b1f7a32 | 8–57 | 11989 |
| D | docs/prompts/UX152_BASE_COMPARISON_VISUAL_REDESIGN.md | a80180364e18a02135b92d209c758351b7f54d84 | 10–19 | 3013 |
| D | docs/prompts/UX152_BASE_COMPARISON_VISUAL_REDESIGN.md | a80180364e18a02135b92d209c758351b7f54d84 | 66–97 | 7443 |
| D | docs/prompts/UX154_DESTINATIONS_WORKSPACE.md | d1ab48f64aaf4b7f085f10346bff977cc773b357 | 14–36 | 5981 |
| D | docs/ux124b_implementation_review.md | 94e13d844c03c128ce5d15df14501b4e7d907db9 | integral | 4912 |
| F | docs/PLANNING_CONTRACT.md | b900b39dddef45e7239fa89744bc8a8e37bfc597 | 29–78 | 14381 |
| F | docs/LOGISTICS_CONTRACT.md | 7af5a839b6bd78973522d8cb3406057c75aa8ff8 | 40–51 | 3516 |
| C | ux502_destination_interests_ui.py | 82ba9527f33269ab9614ea37132cdd6f2e325302 | 79–95 | 971 |
| C | ux87_inline_base_comparison_ui.py | c3dcd2ee382eebe1776fb090fb02bb30107c1208 | 250–420 | 11554 |
| C | ux97_comparison_visual_ui.py | fe9a31138395b715ac0977a67a93a59dea5fa49f | 107–153 | 2414 |
| C | ux124_city_profile_ui.py | 13546320245d90b55ca0d70c560b4caf2d2736b1 | 506–525 | 1201 |
| C | ux_planning_journey_model.py | 55a573144310dee6c3c965d3999c425f30d081c1 | 10–82 | 3973 |
| C | ux_planning_journey_ui.py | 97a641369f2c0ded01d7e841305e4d6e353585b2 | 292–524 | 17688 |
| T | tests/test_ux154_workspace.py | ea86214d0e7c388866f646cb8b49a28c459a9692 | 9–110 | 6521 |
| T | tests/test_ux152_summary_presentation.py | ebab761b0b1ac9790da86bdbfa3a2695c81bbc7f | 10–106 | 6153 |
| T | tests/test_ux_planning_journey.py | 30e43b902aa1b152a36885986d1b131739ec7965 | 17–104 | 5249 |

Total U3: D+F=59246; C=37801; T=17923; F=17897; total=114970; 18 seleções.

### PRE U4 — apresentação financeira

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | c2396221eafe6c43a5fb11f64882df35ce55a365 | integral | 3776 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | ce86dfecc1b9bc36d2b0f45b663c67da9ba095a4 | 40–64 | 4235 |
| D | docs/prompts/UX140_STAGE_FINANCIAL_SIMULATIONS.md | c54f52757c39f275fe68c1f98815cb1586955101 | 12–58 | 7864 |
| D | docs/prompts/UX151_INTEGRATED_PLANNING_JOURNEY.md | bc31f55fd4bacfe9a0b65735ad929b713b1f7a32 | 64–79 | 4894 |
| D | docs/prompts/UX153_BUDGET_REAL_COST_DASHBOARD.md | f3b44efdaa202b379add90befa4c586808280f40 | 8–58 | 8811 |
| D | docs/prompts/UX155_FINANCIAL_READABILITY.md | 3e1ec4cde9dd7f3176a51f019ee24c2dc05922c7 | 19–42 | 6951 |
| F | docs/FINANCIAL_CONTRACT.md | 25afbb892ddf9cf3f0fe91131ca5e92626c46a79 | 17–30 | 3641 |
| F | docs/FINANCIAL_CONTRACT.md | 25afbb892ddf9cf3f0fe91131ca5e92626c46a79 | 59–82 | 9087 |
| C | app.py | c3ffeae46310841767614a0061ac6aaa8ca16e48 | 1507–1538 | 2397 |
| C | budget_sections_ui.py | 5718ab0f85c53b7c9da4fb11389365c97315d8af | 13–56 | 2521 |
| C | financial_quotes_ui.py | 9104dd844aec184b86e756de5720fa45e0bfbaff | 339–389 | 3314 |
| C | route_budget_ui.py | 7981fe3f63cd545418cc2ac86eeb339b558c607e | 197–230 | 2748 |
| C | route_budget_ui.py | 7981fe3f63cd545418cc2ac86eeb339b558c607e | 328–420 | 7539 |
| C | financial_dashboard_ui.py | 2f9b48e0330566bc8b8ca6c8ebd38c5c26d9f888 | 284–388 | 7614 |
| C | financial_comparison_ui.py | 60a3762cb8a3a4c0862fe2859a0cf4d9df2a219c | 58–180 | 9245 |
| T | tests/test_ux155_reserve_presentation.py | 38a02d175505f1d81e2d2d5fe9f6f2ec43b4d386 | 16–84 | 3884 |
| T | tests/test_ux155_comparison_presentation.py | 45b38a879fb92875daa5589577c93b8944262dd2 | 9–61 | 3014 |
| T | tests/test_ux155_outing_presentation.py | 0bffaeb23aaff852a3dc95836bb55be15dcd5fa4 | 7–58 | 3282 |

Total U4: D+F=49259; C=35378; T=10180; F=12728; total=94817; 18 seleções.

### PRE U5 — QA visual

| Tipo | Fonte | Blob | Intervalo | Bytes |
|---|---|---|---|---:|
| D | AGENTS.md | c2396221eafe6c43a5fb11f64882df35ce55a365 | integral | 3776 |
| D | docs/INDEX_VIGENTE_HISTORICO.md | ce86dfecc1b9bc36d2b0f45b663c67da9ba095a4 | 40–64 | 4235 |
| D | docs/audits/UX149_PLANNING_VISUAL_VALIDATION.md | 0b5dccbe7a594339dabc752fb4ad2cf115eabe69 | integral | 8040 |
| D | docs/audits/UX152_GATE_A_BASELINE.md | 1e05f16b815bc67de3f359a23fede81391b47db5 | 26–53 | 5169 |
| D | docs/audits/UX153_GATE_A_BASELINE.md | 04337e022eaf64538a2fd04b4eef5671915a7307 | integral | 5695 |
| D | docs/prompts/UX152_BASE_COMPARISON_VISUAL_REDESIGN.md | a80180364e18a02135b92d209c758351b7f54d84 | 102–109 | 2623 |
| D | docs/prompts/UX154_DESTINATIONS_WORKSPACE.md | d1ab48f64aaf4b7f085f10346bff977cc773b357 | 32–37 | 2294 |
| F | docs/ARCHITECTURE_CONTRACT.md | 51ad5140080ab26e524e01666efcad50399a818f | 57–64 | 2408 |
| C | tools/visual_qa/global_qa/scenarios.py | d6aacb9b9bec4eb4784780165cb5ad3e8317656a | 82–135 | 3101 |
| C | tools/visual_qa/global_qa/isolation.py | 25c12aeb4047488808babb93ef5926600840642b | integral | 1069 |
| C | tools/visual_qa/global_qa/report.py | 0be7af63d98153ee30328957eba2f4af5c5244bb | 10–128 | 7625 |
| C | tools/visual_qa/global_qa/capture.py | 20b140843885d74f844fc8b258f9b5c216d60cc6 | 375–414 | 2290 |
| C | tools/visual_qa/global_qa/capture.py | 20b140843885d74f844fc8b258f9b5c216d60cc6 | 583–665 | 4995 |
| C | .github/workflows/visual-global-qa.yml | 692e8fbadcfc369f9a3f3b07f627a42ae1f30ea1 | 3–134 | 7569 |
| C | .github/workflows/ux155-comparable-renderer.yml | ca1b3cb6c4862c1f9e74d75e8274dd1b7081e80a | 37–154 | 7896 |
| T | tests/test_qa02a_global.py | b543d9f537fb4957357f6130fb70190e20e82237 | 10–64 | 3378 |

Total U5: D+F=34240; C=34545; T=3378; F=2408; total=72163; 16 seleções.

### PRE consolidada — Gate A

| Tarefa | Docs | Código | Testes | Docs fixos | Seleções | Total |
|---|---:|---:|---:|---:|---:|---:|
| U1 | 25334 | 23321 | 6708 | 4246 | 15 | 55363 |
| U2 | 28201 | 24426 | 7363 | 3173 | 15 | 59990 |
| U3 | 59246 | 37801 | 17923 | 17897 | 18 | 114970 |
| U4 | 49259 | 35378 | 10180 | 12728 | 18 | 94817 |
| U5 | 34240 | 34545 | 3378 | 2408 | 16 | 72163 |
| Total | 196280 | 155471 | 45552 | 40452 | 82 | 397303 |

Gate A concluído no escopo dirigido: 20 critérios localizados, 82 seleções, fontes e intervalos acima. F está incluído em Docs. Manter F, código e testes no POST; medir AGENTS versionado + mapa do candidato + seção pertinente em substituição a D, sem apagar históricos. Não se trata de benchmark independente nem de medição de tokens. Leituras suplementares de investigação não integram este proxy. Candidato ainda não escrito nesta baseline.

## Gate B — candidato, paridade dirigida e POST projetada

Candidato [UX_CONTRACT.md](../UX_CONTRACT.md), blob 7ce50dd5d61619368951fb3a169ea88592c5d53f, 18610 bytes integralmente. Primeira versão a1d06e8; revisão de precisão 33db613. Seleção por tarefa: AGENTS projetado 4195 bytes + mapa/cabeçalho 1–16 (1560) + seção + F preservado. Não abrir contrato inteiro por tarefa. Mesma base funcional e mesmos C/T; ganho proxy de recuperação dirigida, não custo real de tokens.

| Tarefa | Seção | Bytes seção | F fixo | Docs PRE | Docs POST projetado |
|---|---|---:|---:|---:|---:|
| U1 | 17–26 | 2862 | 4246 | 25334 | 12863 |
| U2 | 27–36 | 2915 | 3173 | 28201 | 11843 |
| U3 | 37–46 | 3951 | 17897 | 59246 | 27603 |
| U4 | 47–56 | 3862 | 12728 | 49259 | 22345 |
| U5 | 57–66 | 3455 | 2408 | 34240 | 11618 |
| Total | | | 40452 | 196280 | 86272 |

Docs −56.05%; total 397303→287295 (−27.69%). Código 155471 e testes 45552 invariantes. 64 referências do candidato (5 âncoras), nenhuma ausência literal na árvore completa.

| Critério | Localização / regra verificada |
|---|---|
| U1.1 | Rotas — UX64/legado, três áreas e tarefas |
| U1.2 | Fluxo/contexto — handoffs one-shot, identidade, retorno e não adoção |
| U1.3 | Widgets — shadow, stale, deselect e pré-widget |
| U1.4 | Conta e ajuda — backend e ARCH |
| U2.1 | Fontes e escopo — config/CSS/tokens, cascata e helpers |
| U2.2 | Componentes — hierarquia, ação principal e ressalvas |
| U2.3 | Responsividade — foco, contraste, overflow, flag decorativa |
| U2.4 | Mídia — licença/URLs/fallback ARCH |
| U3.1 | Escopo — wishlist vs plano, projeção pura |
| U3.2 | Comparação/perfil — UX152, empates, critérios, ficha |
| U3.3 | Jornada — visão geral, workspace, organizador/agenda |
| U3.4 | Workspace — filtros, foco, paginação, ações e pendências |
| U4.1 | Superfícies — rotas/abas reais e compartilhamento |
| U4.2 | Hierarquia — envelope, subtotal, reserva, caução e caixa |
| U4.3 | Detalhe — distribuição, incidência, fontes, ausência |
| U4.4 | Comparação — escopo, delta, preview/ação explícita |
| U5.1 | Comparação justa — SHA, fixture, renderer e métricas |
| U5.2 | Harness — isolamento, matriz, captura e report |
| U5.3 | Testes/limites — estrutura ≠ pixels/serviço real |
| U5.4 | Gate de revisão — inspeção, evidência, correções e aceite |

20/20 critérios rastreados em revisão dirigida, não avaliação independente. Gate B demonstra ganho; roteamento e revisão final ainda pendentes.

## Gate C e review formal — 16/12/2026

Roteamento versionado: AGENTS blob 0a98260b69e3c14e63319d0ac37299d4d96b3e5c, 4195 bytes conforme projetado; índice blob 4ac7bec997056ce2960b0349fef6587fc176894b; contrato blob 7ce50dd5d61619368951fb3a169ea88592c5d53f, 18610 bytes. O POST dirigido confirmado é 86272 bytes documentais (−56.05%) e 287295 total (−27.69%). Os 201023 bytes selecionados de código/testes permanecem iguais. Redução proxy de recuperação seletiva, não contagem real de tokens. O cabeçalho de aceite, se aprovado, exigirá ajuste de métrica.

Árvore completa da baseline e branch em 75f12b0b36b79b239050be9222f48b414cdbd4bf: 2034→2037 blobs, zero remoções, AGENTS e índice modificados, três Markdown adicionados (prompt, auditoria, contrato). Zero mudanças não Markdown; árvores não truncadas. Main alinhada (behind=0). 64 links internos (5 âncoras) resolvem na árvore. Cinco PRs concorrentes #495 UX156, #493 FIN16, #367 REC12D4, #365 REC12D2 e #287 UX134 consultados; nenhum caminho DOC02D2 sobreposto. UX156 é trabalho aberto de acabamento da comparação, não comportamento integrado; revalidar se main avançar.

### Parecer formal dirigido

Revisão dos 20 critérios, evidência de produtores/testes e protocolo PRE/POST; releituras específicas de ux136d_summary_presentation 240–299, ux_planning_journey_model 107–157, ux_planning_journey_ui 310–390/476–525, budget_sections_ui 13–56, financial_dashboard_ui 284–388, global_qa/report 30–75 e helpers compartilhados. Não se trata de avaliação independente ou inspeção contemporânea de screenshots.

| Severidade / status | Achado | Tratamento |
|---|---|---|
| Média — corrigido | Destaque UX152 não se aplica a qualquer custo equivalente; cesta hipotética inteira e montantes disponíveis para todas as bases; arredondamento pode neutralizar falso empate | Especificação exata de criterion_matrix_html e não destaque de cobertura/amostra de moradia |
| Média — corrigido | Busca normalizada e limite de agenda foram descritos sem distinguir workspace completo e resumido | 24 por etapa no completo, 8 por etapa no resumido, normalização somente no completo, grupos atômicos e foco |
| Média — corrigido | Faixa FIN04A e composição de detalhes precisam preservar não acúmulo e montagem por rerun | FIN04A substitui complemento, três containers sempre montados, cabeçalhos/disclosures condicionais; não introduzir tabs que desmontam widgets |
| Baixa — corrigido | Slot de revisão UX114 não tem sempre a mesma apresentação | Direto no Resumo e expander nas demais áreas, preenchimento único |
| Baixa — corrigido | Report visual exige gates dirigidos além de presença de diagnósticos | readability_contract=1, autocontroles QA-B1 e overflow mobile para cenários específicos; demais diagnósticos não automaticamente bloqueantes |
| Limitação residual — não bloqueante | Nenhuma execução nova de QA visual/screenshot ou validação autenticada nesta consolidação; UX156 pode modificar apresentação depois | Blobs produtivos invariantes; manter relatórios históricos, QA visual apropriado em PR funcional e contrato atualizado quando mudanças integrarem |

Correções incorporadas em 33db6139afc084cbd29d0e872edce2b684cb6634, recontadas no Gate B acima. Paridade dirigida 20/20; sem bloqueador documental conhecido ou achado crítico/alto comprovado. Nenhuma alegação de certificação visual atual, WCAG, persistência real, velocidade ou avaliação independente. Nenhum acesso a plano privado ou alteração de CSS/código/fixture/workflow. Parecer favorável condicionado à CI completa do HEAD com este registro e ao aceite explícito do mantenedor antes de promover contrato/merge. Não excluir documentos históricos.

## Aceite do mantenedor e Gate D — 16/12/2026

Aceite explícito para merge recebido. CI 49899643019 do HEAD 347d2db4f2fe0746520d1c87df2a044c86961d03: checks, quatro shards e validate aprovados (6/6). Contrato promovido e índice atualizado, sem mudança de regra funcional. A alteração do cabeçalho acrescenta 76 bytes por tarefa; POST documental final 86652 bytes (−55.85%); total 287675 (−27.59%). As demais seleções permanecem idênticas; medição dirigida. A CI do HEAD de encerramento e a comparação com main atual são obrigatórias antes do merge. Nenhuma exclusão, nenhum QA visual novo.
