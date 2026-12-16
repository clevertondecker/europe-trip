# UX153 — Painel financeiro e custo real da viagem

## 1. Objetivo e papel
Atue como Staff Software Engineer, especialista em Python, Streamlit, arquitetura pragmática, UX de planejamento financeiro e acessibilidade. Transformar Orçamento → Visão financeira em um painel de decisão, inspirado na hierarquia e visualização de custo total do Tripbase (https://www.tripbase.com/tools/true-cost-calculator/) e nos padrões já entregues pela UX152 (#483). Não copiar a aplicação externa, importar preços, scores, fórmulas ou integrar widgets externos. O usuário precisa entender em poucos segundos quanto a viagem tende a custar, o que compõe esse valor, o que ainda falta pesquisar e onde vale atuar para melhorar o orçamento.

Baseline documental: main 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2. Revalidar HEAD antes de implementar. Este documento é uma proposta para aprovação, não uma declaração de implementação ou validação visual.

## 2. Diagnóstico estático inicial e limites
A inspeção inicial identificou:
- `budget_sections_ui.render_budget_summary` já delega a projeção fundamentada a `route_budget_ui.render_route_budget(... context="dashboard", grounded=True)`; a referência histórica é recolhida. O detalhamento também usa esse produtor. Não criar uma segunda projeção.
- `route_budget_ui` controla subtotal, faixa complementar condicional, estado dos widgets e contextos. `financial_dashboard_ui.render_financial_dashboard` declara explicitamente ser apresentação; recebe report e view e já renderiza cards de despesas, reserva, caução, prioridades e duas etapas.
- `financial_dashboard_model` já tem dashboard_projection, grupos, estados, insights, currency_sensitivity e planning_reserve_summary. Investigar contratos reais antes de reaproveitar qualquer campo. `official_budget_model` e composição histórica não são substitutos da projeção fundamentada.
- UX150 (#480) simplificou histórico, cotações e fontes; FIN15B (#479) consolidou referências de hospedagem com limitações documentadas; UX152 (#483) entregou matriz comparável, hierarquia e responsividade. UX151 (#481) está em proposta de integração de jornada; DOC02 (#484) trata de consolidação documental. Revalidar situação e evitar sobreposição.
- Não houve execução de interface, screenshot ou teste nesta abertura. Os esboços abaixo são conceituais, não capturas do app. Gate A deverá verificar a experiência real e questionar a necessidade de cada mudança.

## 3. Escopo visual e funcional (apresentação)
### 3.1 Cabeçalho e leitura imediata
Exibir contexto do roteiro ativo (viajantes, período/duração, base e blocos Itália/França conforme plano real), projeção fundamentada e status de completude. Subtotal deve ter o rótulo semântico correto: não chamar de custo final/garantido quando há lacunas. Agrupar valor principal, faixa quando sustentada e meta/margem apenas se houver meta explicitamente definida. Não assumir R$80 mil, 65 dias, dois viajantes ou uma base fixa por código; são exemplos de fixture, não defaults novos.
Diferenciar visualmente despesas sem reserva, reserva já incluída, subtotal e caução fora do subtotal. Exibir necessidade de caixa somente se já houver contrato canônico correspondente; distinguir depósito desconhecido de zero. Não somar a reserva duas vezes nem equiparar adiantamento/caução a despesa.
Cenários econômico/provável/conservador são uma inspiração visual, não exigência de fabricar três números. Só exibir cenários/faixas quando houver produção existente, escopo compatível e semântica comprovada. Faixa FIN04A condicional não é intervalo probabilístico nem faixa total observada; não renomear limites como percentis, cenários de mercado ou estimativa central. Se não houver três cenários defensáveis, mostrar a projeção e a faixa condicional com rótulos reais, ou ausência explícita. Novo cálculo exige outra proposta.

### 3.2 Distribuição do custo
Dar visibilidade à distribuição das despesas por categoria, usando grupos canônicos de dashboard_projection e componentes compartilhados. Preferir barras horizontais compactas, valores em BRL e percentuais somente se o denominador estiver definido e reconciliar com as parcelas exibidas. Usar um único componente de visualização por finalidade; não duplicar cards, gráficos e tabelas com os mesmos números. Categorias de referência histórica não devem se misturar com despesas fundamentadas.
Priorizar moradia e logística dos passeios quando materialmente relevantes; alimentação, passagens, seguros e demais grupos conforme dados reais. Não ocultar categorias não pesquisadas ou exibir custo desconhecido como zero. Indicar pendências e itens excluídos do subtotal perto do total, mesmo com detalhes recolhidos. Barras não devem sugerir completude em orçamento parcial. Percentuais são participação no subtotal/grupo conhecido identificado, nunca participação em custo final desconhecido.

### 3.3 Duas etapas e despesas comuns
Tornar visível a distinção lua de mel na Itália / temporada na cidade-base, com duração e moradia/passeios quando sustentados. Reaproveitar o bloco existente e verificar se a cobertura autoriza subtotais de etapas. Mostrar despesas compartilhadas e reserva separadamente; não ratear passagens, seguro, impostos ou logística arbitrariamente. Provisões italianas com duração incompatível devem continuar identificadas; não fingir recálculo por dia. Base fora da França não deve herdar rótulo França ou custos locais confirmados. Se custo diário for exibido, identificar casal/pessoa, duração e escopo; não tratar média de subtotal parcial como gasto diário esperado. Não somar o resumo de etapas à distribuição.

### 3.4 Onde agir e transparência
Reorganizar prioridades/insights já existentes para mostrar maiores componentes e pendências materiais, com ação contextual para cotações, moradia, passeios ou detalhamento quando já suportada. Evitar afirmar economia com evidência insuficiente ou escopos incompatíveis. Não criar ranking financeiro, novo algoritmo de prioridades ou recomendações com falsa precisão.
Evidências sob demanda: unidade, período, moeda, data, proveniência, quantidade de amostras e status apenas quando disponíveis e semanticamente corretos. Distinguir preço observado, estimativa/provisão, adoção explícita, hipótese e lacuna. Preservar memória de cálculo, rastreabilidade e handoffs UX150; não transformar fontes históricas em preços contratados para 2027. Não misturar preço mensal e estadia, encargos separados e inclusos, dias/noites, pessoa/casal. A FIN15B não deve ter sua suficiência comercial presumida pelo merge.
Preservar navegação e tabs visíveis, resumo antes de distribuição, margem quando aplicável, editor e evidências sob demanda conforme função da tela. Evitar duplicar ou mover widgets que alteram o roteiro. Preservar Detalhamento, Cotações, Simulações e histórico avançado; ajustar somente o mínimo necessário à coerência visual/contratos.

## 4. Esboço conceitual (sem valores fictícios no produto)
```
Visão financeira                       [contexto da viagem]
[ Projeção fundamentada / subtotal ]   [ Faixa condicional, se válida ]
[ Estado da cobertura e pendências materiais ]
[ Despesas sem reserva | Reserva incluída | Caução separada ]
[ Meta e margem se definidas, com ressalvas de completude ]
-------------------------------------------------------------
Distribuição das despesas — barras + valor + estado
[ Hospedagem | Alimentação | Transporte | ... conforme ledger ]
-------------------------------------------------------------
Itália | Temporada em [base] | Despesas comuns
(duração, componentes suportados; não ratear arbitrariamente)
-------------------------------------------------------------
Onde agir — prioridades existentes, links contextuais
[Detalhes e memória de cálculo] [Histórico e conciliação]
```
A ordem exata deve ser refinada após inspeção de desktop/mobile. Usar padrões visuais/tokens do app e UX152, divisões perceptíveis sem excesso de caixas, contraste claro/escuro, legibilidade e densidade controlada. Preferir widgets e componentes existentes, CSS escopado, sem dependência nova injustificada, sem hardcode de cores incompatíveis com tema. Não depender exclusivamente de cor para estados. Tratar viewport estreito, números longos, traduções e rótulos acessíveis.

## 5. Não objetivos e contratos protegidos
- Sem alteração dos cálculos, ledger, produtores oficiais, categorias contábeis, dados de pesquisa, regras de FX, projeções, faixa FIN04A, seleção de cotações, adoção, itinerário, persistência ou ranking.
- Sem novo simulador de duração/câmbio/aluguel, comparação de custo efetivo entre bases (auditar UX152 antes de propor), novo dashboard de cotações, coleta de preços, APIs externas ou mudanças no catálogo. São possíveis PRs futuros independentes.
- Sem alterações no fluxo Explorar/Minha lista/Comparar bases/Planejamento (UX151/152) além de compatibilidade indispensável aprovada. Sem reforma global de CSS ou navegação.
- Respeitar UX147 e UX150: leitura privada somente no fluxo autorizado, sem auto-load, gravação/adoção implícita, vazamento de dados privados para fixtures, logs, screenshots ou PR. Não alterar plano ativo durante leitura, simulação ou troca de aba.
- Consultar AGENTS.md e índice vigente/histórico; preservar snapshots e evidências; não ampliar inventário documental sem necessidade. Ao encerrar, consolidar contratos duráveis e classificar a especificação como histórica conforme política DOC01/DOC02.

## 6. Etapas e gates
**Gate A — diagnóstico crítico e baseline, antes de código produtivo.** Mapear call graph e campos reais de report/view, subtotal, grupos, faixas, reserva, caução, margens, etapas, handoffs, históricos, dependências privadas e consumidores/testes. Ler prompts/auditorias UX150, UX152 e FIN15B e contratos vigentes. Capturar a tela real com fixtures públicas no desktop, notebook, ultrawide e mobile, claro/escuro, estados completos/parciais/indisponíveis, meta ausente e presente. Medir altura/dobra, repetição, principais ações, legibilidade e performance. Registrar matriz manter/reorganizar/remover/adiar e justificar cada exclusão, alternativas e riscos. Se a captura não for viável, declarar bloqueio; esboço não substitui validação. Apresentar layout refinado para aceite explícito antes de B1. A IA deve investigar e questionar estas sugestões, evitar criar componentes para informações já bem apresentadas; mudanças materiais fora do escopo exigem aprovação.
**B1 — cabeçalho, hierarquia e semântica financeira.** Reorganizar slots e componentes de apresentação, sem mover responsabilidade de produtores. Testar reserva/caução/faixas/metas e fallbacks.
**B2 — distribuição e etapas.** Reusar grupos, barras, estados e detalhamento; provar reconciliação, ausência de duplicidade e comparabilidade. Testar rótulos, valores e categorias.
**B3 — prioridades, evidências, ações e responsividade.** Preservar handoffs, foco/teclado, scroll, legibilidade, temas, estado da sessão e links. Validar navegação, ausência de mutação, acessibilidade e integração UX150/152/151.
**B4 — validação integrada.** Replay diferencial baseline vs candidato para o mesmo conjunto de planos/fixtures: ledger/linhas, valores monetários exatos, estado e proveniência, FX, faixas, reserva/caução, margens, projeções e adoções. Usar checks existentes (UX127, FIN05A/B/C, FIN06A/B, UX84, UX94, UX147, UX150, FIN08/13/15B onde aplicável); não enfraquecer oráculos para acomodar layout. AppTest, browser QA global e direcionado, capturas antes/depois efetivamente inspecionadas, benchmark com baseline equivalente, CI completa no HEAD final. Registrar deltas e review formal, corrigir e repetir validação. Sem merge automático.

## 7. Matriz mínima de aceite
- Total reconcilia com as linhas consideradas; distribuição e reserva não duplicam parcelas. Caução conhecida/desconhecida/zero distinta; necessidade de caixa não confundida com despesa.
- Meta ausente/definida/ultrapassada; margem nominal com pendências não é dinheiro livre; nenhuma meta nova automática.
- Sem faixa / faixa condicional válida / faixa inválida após rerun; sem valor stale; nenhuma precisão ou confiança inventada.
- Projeção indisponível, dados parciais e fallback histórico, base não francesa, sem passeios e custos de ida/retorno ausentes; zero legítimo distinto de pendente.
- Durações Itália/França diferentes das referências, períodos e moedas distintos, custos de etapas compartilhados; não ratear nem converter arbitrariamente.
- Adoção explícita e fonte desatualizada; não carregar ou alterar estado privado por inspeção; preservação dos editores e ações.
- Cabeçalho responde o que é o valor, escopo e pendência; distribuição legível sem rolagem horizontal da página; detalhes acessíveis; comparação visual em 390/1366/1440/ultrawide ou perfis já padronizados, claro/escuro; limites registrados.
- Nenhuma regressão financeira, de navegação ou performance relevante; limites de benchmark definidos no Gate A. CI verde não substitui review semântico e visual.

## 8. Entrega esperada
Relatório de diagnóstico, esboço aprovado, implementação incremental de apresentação, testes, evidências visuais e revisão final com resultados verificáveis, limitações e decisão explícita de merge. Não declarar melhoria visual quantitativa antes das medições. Nesta abertura: apenas proposta documental.
