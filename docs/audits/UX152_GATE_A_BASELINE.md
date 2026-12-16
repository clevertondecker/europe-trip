# UX152 — Gate A: diagnóstico e baseline da comparação de bases

## Autorização e ponto de partida
Implementação incremental autorizada pelo mantenedor após os ajustes P1/P2. Main sincronizada em `1f33c7260b920e6577ce8fe364ab1e57ca7d975b`, incluindo UX150. A branch continha somente o prompt; ele foi reaplicado byte a byte (blob a80180364e18a02135b92d209c758351b7f54d84) sobre a main. O histórico anterior foi preservado em `ux152-before-main-sync-59b1055`; o ref foi atualizado com lease do HEAD anterior. UX151 continua independente. Nenhuma alteração produtiva.

## Diagnóstico estático inicial
- `ux87_inline_base_comparison_ui.py`: único fluxo ativo por assunto, 2–5 bases, projeção canônica, reconciliação DATA47E, fallback documental e slot UX114. Não reestruturar a navegação.
- `ux113_comparison_panorama_ui.py::_render_summary`: já fornece a projeção econômica, preview, origens, amostras, logística prática e contexto de trabalho remoto ao consumidor. Preservar falhas independentes e o carregamento por área.
- `rec09_base_fit_ui.py::render_decision_summary`: composição real de Resumo (cards → seleção de par e trade-offs → pendências → detalhes). É o melhor ponto de reorganização; não é necessário novo produtor.
- `ux136d_summary_presentation.py`: helpers puros para cards, fatos logísticos, comparações de pares e pendências. Há CSS responsivo e semântica `data-base`/`data-field` existentes. Cards têm distribuição logística, faixa de moradia, subtotal equivalente e rotina; repetição de informações e alinhamento entre 2–5 cidades devem ser julgados nas capturas. Preservar UX138A, UX139A e os limites visíveis.
- `comparison_cost_presentation.py`: `equivalent_amounts`, `scope_label`, `housing_range_text`, `housing_track_html`. O subtotal DATA47E pode ser parcial; faixa de aluguel de 30 noites pró-rata é contextual. Não é reserva FIN13, caixa ou custo integral. Não incluir esses últimos em cards se não forem fornecidos por produtor equivalente já utilizado no fluxo.
- Logística: `logistics_facts` contém universo e contagens, mas um denominador comum não garante cobertura ou semântica equivalente. `contrast_rows` é a fonte de comparações válidas; `_indicative_candidates` não autoriza delta/ganhador. Preservar as pendências de imperdíveis e distinção ida/retorno. Não usar volume de anúncios para premiar bases.
- Proposta refinada **preliminar**: concentrar B1/B2 no resumo existente, aproveitar o mesmo HTML e helpers (não criar segunda comparação). Avaliar cabeçalhos e alinhamento por linha de métricas, limitar conteúdo repetido, preservar trade-offs por par e detalhes acessíveis. Manter Custos/Logística/Rotina sem mudança se satisfatórias. Não adicionar reserva/caixa nem novos cálculos apenas para completar o esboço.

## Baseline em execução
Workflow específico `ux152-comparison-baseline.yml` na branch, checkout fixo da main acima, harness original sem overlay, fixtures públicas. Capturar Resumo de 2/3/5 bases, seleção densa e parcial, Logística/Custos/Rotina e cenários densos representativos. Cinco perfis: desktop, notebook, mobile, ultrawide, dark. Rede isolada durante captura, sem credenciais privadas. Reutilizar inventário e gates existentes; guardar manifest, logs e proveniência. O workflow não implementa redesign e não comprova resultado até conclusão e inspeção manual das imagens.

## Gate A
- [x] Autorização e sincronização da branch.
- [x] Mapa estático inicial de produtores e consumidores.
- [x] Capturas e inspeção representativa; altura de conteúdo registrada. Medição específica da posição do primeiro indicador e acessibilidade final permanecem na validação comparativa.
- [x] Refinar layout inicial; mapa integral de critérios e contraexemplos P2 em B2.
- [ ] B1/B2/B3/B4, testes e review final.
Nenhuma aprovação visual reivindicada. Não iniciar alteração produtiva antes de inspecionar baseline. Sem merge automático.

## Gate A — resultados da captura e inspeção (16/12/2026)
Baseline [49691395513](https://github.com/clevertondecker/europe-trip/actions/runs/49691395513): 5/5 jobs aprovados, 50/50 cenários sem erros reportados; 287 imagens no total (desktop 52, notebook 63, mobile 88, ultrawide 32, dark 52). ZIPs 16951305692,16950429157,16950464090,16950593815,16950593780 baixados, SHA256 coincidente com digest publicado, manifests com SHA 1f33c72 e fixture/perfil corretos. Inspeção visual de amostras das páginas do cenário de cinco bases nos cinco perfis, também do resumo de duas bases no ultrawide. Não alegar inspeção manual de todas as imagens. As capturas mostram cards extensos, repetição de tabelas de proximidade e explicações por cidade, custo abaixo de detalhes logísticos; no mobile a comparação por cidade exige rolagem extensa, e a própria navegação/seletores ocupa parte da primeira tela. Dark mantém contraste legível nas capturas examinadas. Nenhum defeito de dados demonstrado.

| Altura de conteúdo (px, manifest) | 2 bases | 3 bases | 5 bases |
|---|---:|---:|---:|
| Desktop | 2949 | 3434 | 4464 |
| Notebook | 3136 | 3972 | 5109 |
| Mobile | 4981 | 6070 | 8304 |
| Ultrawide | 2753 | 2976 | 3890 |
| Dark | 2949 | 3434 | 4464 |

Decisão B1: manter `summary_cards_html` e suas chaves, identidade e layout responsivo legado; mover a tabela detalhada de faixas ida/retorno para disclosure HTML nativo dentro do próprio card, após faixa de aluguel, subtotal e rotina. Mantêm-se visíveis a proporção de proximidade, distribuição, retornos, candidatos a pernoite, destinos locais e imperdíveis pendentes. Evitar disclosure vazio em escopo local/sem dados; borda discreta na identificação e área financeira, sem CSS global novo. Esta é uma primeira compactação, não entrega da matriz de B2. B2 deverá comparar os indicadores existentes por linha e evitar duplicação, com destaque apenas quando o produtor sustenta equivalência. O subtotal DATA47E não é reserva nem caixa FIN13; não importar esses valores do esboço. Não alterar navegação, produtor ou seleção.

B1: commits 4e9a1b4, b3c0e2d, f3d4aa3, b821a12, 702edfa, 416c05b. Novos testes sintéticos de preservação de dados e interação em fixture densa; workflow candidato usa os mesmos dez cenários e cinco perfis, com mudança do harness exclusivamente para verificar a expansão real. QA do candidato e medidas após implementação ainda pendentes. Gate A da intervenção inicial encerrado com baseline aprovado; diagnóstico dos demais componentes evoluirá em B2/B3. Sem aprovação de B1 antes dos resultados.

## B1 — validação concluída; B2 em implementação (16/12/2026)
QA candidato [49793664332](https://github.com/clevertondecker/europe-trip/actions/runs/49793664332), HEAD 416c05b: cinco perfis aprovados (50 casos), artefatos 16998295549,16997203514,16997111923,16997091625,16996497201. ZIPs baixados, digest e SHA de manifests conferidos; imagens representativas de cinco cidades inspecionadas nos cinco perfis. Comparação de altura do conteúdo (px), fixture e cenário iguais:
| Perfil | 2 bases baseline→B1 | 3 bases | 5 bases |
|---|---:|---:|---:|
| Desktop | 2949→2755 | 3434→3160 | 4464→3996 |
| Notebook | 3136→2942 | 3972→3619 | 5109→4561 |
| Mobile | 4981→4511 | 6070→5364 | 8304→7127 |
| Ultrawide | 2753→2594 | 2976→2817 | 3890→3573 |
| Dark | 2949→2755 | 3434→3160 | 4464→3996 |
O ganho é real, porém insuficiente para comparar cinco cidades no mobile sem percorrer cards extensos. B2: matriz semântica principal por critério dentro do mesmo summary_cards_html; detalhes originais por cidade sob disclosure único, preservando acesso e QA das associações. Limitações essenciais permanecem acima da matriz. Não montar nova projeção ou alterar navegação. Grupos Financeiro (faixas e subtotal existente), Logística (proximidade, retornos, pernoites e imperdíveis pendentes) e Rotina; denominadores e ausência explícitos. Faixas amostrais, cobertura logística e quantidade de referências ficam neutras. Destaque de menor custo somente na cesta hipotética integralmente equivalente, sem exclusões e com valores válidos; empates reais tratados conjuntamente; empate aparente por arredondamento neutraliza destaque. Subtotais parciais continuam legíveis sem realce; texto de par com diferença em rubricas equivalentes permanece qualificado. Removida afirmação de vantagem por contagem bruta de proximidade: mesmo universo não comprova cobertura, denominadores nem semânticas iguais. Destaques canônicos por rota/sentido preservados.

Implementação B2: d83bb74, af7438e, 74a9914, 57fba9d. Testes de equivalência, empates, zero, ausências, cobertura e ordem; QA de colunas, rolagem local e abertura de cards, contraste escuro. [QA candidato B2](https://github.com/clevertondecker/europe-trip/actions/runs/49794612927) em execução. Não afirmar validação visual de B2 até inspecionar resultados. Ainda faltam contraexemplos P2 restantes e validação da responsividade, paridade e revisão final; não alterar custos, ledger, fontes, ranking ou plano. 
