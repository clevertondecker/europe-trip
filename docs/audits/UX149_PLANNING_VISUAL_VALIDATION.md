# UX149 — Registro incremental de validação

## Etapa 03: Meus destinos — primeira entrega
- HEAD de produto: `8c1452273ef363d10cc6bea6cd1a36cfb0bbe36f`.
- [QA pareado de agenda](https://github.com/clevertondecker/europe-trip/actions/runs/49354121834): sucesso nas seis configurações (desktop, ultrawide, intermediário, mobile 360/390, dark). O contrato verificou conteúdos/ações, geometria, alvos de toque, contraste sem novas falhas, foco, cancelamento e ordenação.
- [Validação Streamlit](https://github.com/clevertondecker/europe-trip/actions/runs/49354121878): sucesso. [QA de comparação](https://github.com/clevertondecker/europe-trip/actions/runs/49354121822): sucesso.
- Inspeção humana/visual nesta rodada: comparações base/head de `initial-01.png` desktop, dark e mobile 390; e `head/initial-02.png` desktop, com etapa europeia e agrupamento. Fundo/superfície/data/região mais distinguíveis; ações continuam visíveis. Não inspecionadas individualmente todas as imagens dos seis perfis.
- Mantidos botões nativos de edição e detalhes; datas destacadas como rótulos, não como falsos botões. Etapas abertas para preservar foco e comportamento; data e mês mantidos no rótulo original. Fixture sintético usa Mulhouse e não representa o roteiro privado.
- Ainda não concluído o aceite visual do módulo inteiro: falta inspecionar as outras abas antes de alterá-las e comparar o candidato final.

## Próximo gate: baseline e proteção das demais áreas
O workflow UX149 usa o runner visual existente, dois checkouts independentes e cenários sintéticos idênticos; não copia produto, dados ou CSS entre versões. Capturas direcionadas por risco em Planejar (todos os modos), Explorar e Orçamento, claro/escuro e resoluções de interesse. O gate verifica a execução e a paridade de cenário/fixture/viewport/tema; **não substitui a inspeção visual efetiva dos artefatos**, nem é evidência de navegação cruzada na mesma sessão. Registrar achados, corrigir diferenças e repetir no HEAD final. Nenhuma mudança de produto nesta etapa.

## Rodada seguinte — diagnóstico e sincronização de navegação
- QA anterior: [49356306265](https://github.com/clevertondecker/europe-trip/actions/runs/49356306265), 7/8 jobs aprovados. Explorar/Orçamento desktop e dark, Planejar notebook/mobile/dark aprovados; desktop falhou exclusivamente em organize-europe.
- Inspecionada a captura failure.png: Visão geral ainda ativa ao procurar o seletor flow_active_stage. Logs indicam timeout de 35 s, não erro de regra de negócio. Hipótese de corrida do rerun; evitar reset redundante de área e exigir destino real antes de interagir. Mesmo harness QA nos dois checkouts, sem copiar produto; não reduzir cobertura nem suprimir falha. Confirmação pendente de nova CI.
- Inspecionadas capturas desktop de referência das seis superfícies e cartão de etapas da visão geral. Indicadores estavam soltos, cabeçalhos grandes e sem superfície distinta; seleção da aba pouco contrastada. Implementação pontual de navegação pública e visão geral, mantendo os mesmos dados/ações, imagens e estado. Organizar ainda não alterado.

## Rodada Organizar — correções e apresentação
- Run [49358977307](https://github.com/clevertondecker/europe-trip/actions/runs/49358977307): candidato desktop passou os dez cenários, inclusive organize-europe; sete de oito execuções do candidato sem erros. O comparativo inteiro falhou porque copiar navigation.py para o checkout base violou a exigência de checkout limpo. Removida a cópia; cada versão executa seu harness versionado, sem alterar guardas nem critérios. Não declarar paridade até nova execução.
- Manifest dark do candidato: contraste 2,42:1 nas legendas operacionais da próxima ação, resumo de visitas, resumo e ações de grupos. Correção escopada ao marcador Planejar, com superfícies e texto dark compatíveis. Teste não foi relaxado.
- Inspeção das capturas desktop: visão geral com cabeçalhos de etapa distintos; cards de visitas, viagens e fins de semana ainda pouco separados; calendário semanal já tem grade adequada; calendário completo é uma ferramenta de consulta distinta e mantém sua estrutura. Aplicados ajustes de superfície, resumo/estado de visitas, cabeçalhos de grupos, células e estados semanais exclusivamente derivados da projeção existente. Calendário completo mantém layout e conteúdo, recebe somente a identidade contextual de Planejar. Não foram alterados modelos, ordem de pendentes, chaves de widgets existentes ou callbacks.
- Capturas finais, revisão de contraste dark, smoke cruzado na mesma sessão e testes ainda pendentes.

## Gate de isolamento na mesma sessão
- Adicionado smoke Playwright em claro/escuro: Explorar → Orçamento → Visão geral → Meus destinos → Organizar → Explorar → Orçamento → Visão geral. Verifica marcador e tokens locais apenas em Planejar, paridade de fundo/tokens na revisita das outras áreas e hashes do plano/grupos e interesses via observador sintético existente. Capturas e JSON são anexados ao mesmo artefato do QA pareado. Nenhuma alteração de produto nesta rodada; execução pendente de CI.
