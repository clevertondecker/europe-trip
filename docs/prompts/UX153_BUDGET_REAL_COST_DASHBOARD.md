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

## 9. Revisão crítica independente — abordagem vigente (16/12/2026)

**Precedência:** esta revisão refina as seções anteriores; em caso de divergência, prevalecem as decisões abaixo. Escopo reduzido: aprimorar a compreensão do dashboard existente, não construir outro. HEAD revisado 8e0140ff87ac0fe14d80cd4f4c1f7f6c54119f70, main confirmada 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2. Inspeção estática de produtores, renderizadores, chamada oficial e testes existentes. Checkout local bloqueado por DNS (git ls-remote: Could not resolve host github.com); nenhuma execução de Streamlit, captura, medição ou teste novo nesta revisão. Gate A visual permanece aberto. Não confundir risco identificado estaticamente com defeito visual reproduzido.

### 9.1 Matriz de avaliação das sugestões recebidas

| Sugestão | Classificação | Evidência no HEAD revisado | Solução mínima | Risco |
|---|---|---|---|---|
| Objetivo: responder quanto estimado, quanto reservar, composição e ações | Concordo | budget_sections_ui:14–37 já chama a projeção oficial fundamentada | Reorganizar essa tela, sem novo dashboard | Baixo |
| Promover recomendação | Concordo | financial_dashboard_ui:272–295: recomendação e três cenários ficam no expander fechado; route_budget_ui:192–197: subtotal visível | Dar protagonismo à recomendação indicativa sem caução; subtotal secundário igualmente legível, sem confundir grandezas | Médio, interpretação como teto |
| Trocar expressão custo real | Concordo | planning_reserve_summary retorna complete=False (model:491–504); subtotal parcial | Rótulos explícitos, manter nome do PR/contratos internos | Baixo |
| Duas perspectivas de caução | Concordo | UI:349–351 usa report; model:468–495 escolhe maior caução conservadora quando disponível | Caução de planejamento e caixa lado a lado do mesmo envelope; referência do ledger nos detalhes, explicar divergência, não duplicar se igual | Alto se misturar escopos |
| Reserva geral e margem italiana | Concordo | dashboard_projection: total - reserve; model:367–375: subtotal - reserva - margem italiana; 453–455: margem residual | Se mantido KPI, rótulo 'Subtotal sem reserva geral'; reconciliação da margem italiana em detalhes. Avaliar recolher KPI redundante | Alto se equiparar valores |
| Coerência de rerun | Concordo | route_budget_ui:135–140 limpa estado por escopo; 217–220 reserva slots; 395–420 valida faixa e reconstrói report; 513–525 renderiza faixa e envelope ao fim | Um único cálculo do envelope após validação usando report final; preencher slot superior e disclosure de detalhes a partir do mesmo objeto local | Alto |
| Separar cenários e FIN04A | Já implementada | model:456–467 e UI:284–339 já separam alternativa, cenários e stress | Preservar semântica; melhorar exposição, não construir novos cenários nem alterar provisão | Alto |
| Reutilizar distribuição | Já implementada | dashboard_projection agrupa e reconcilia linhas; UI:61–82, 140–228 usa escala, barras e ações | Manter renderizador, só ajustar densidade após B1 e medir; sem gráficos concorrentes | Médio |
| Promover etapas | Concordo parcialmente | UI:370–376 já mostra Itália, base, moradia/passeios e aviso despesas comuns; não há garantia de subtotal integral por etapa | Manter bloco inicialmente; se QA provar benefício, promover resumo curto dos campos sustentados; sem novo rateio/agrupamento | Médio/alto |
| Investigar meta | Concordo | budget_sections_ui:23–24 não passa target; route_budget_ui:74–77 default None e 256–260 só mostra se não None; test_ux127_budget_parity_ui:303–310 testa meta opcional de simulação sem mudar subtotal | Omitir no dashboard oficial; não importar estado de simulação ou teto histórico. Qualquer meta canônica futura exige contrato separado | Alto |
| Simplificar prioridades | Concordo parcialmente | UI:235–270 já exclui a primeira dos cards compactos, mostra até duas adicionais e orientação completa em expander; ações nas rubricas 185–228 | Manter prioridade material próxima ao resumo e ações existentes; auditar repetição real antes de suprimir; não duplicar botões/handoffs | Médio |
| Questionar novos componentes | Concordo | Todos os elementos listados possuem produtores/renderizadores existentes; falta observar hierarquia real | Reutilizar, reposicionar ou recolher antes de adicionar; não criar gráficos, motores, cache ou estados | Baixo |
| B1 primeiro, B2/B3 condicionais | Concordo | Escopo B1 enfrenta as ambiguidades verificáveis; benefício de B2/B3 não medido | Stop/review após QA B1; só avançar quando ganho residual demonstrado | Baixo |
| Critérios adicionais / proteção de contratos | Concordo | Produtores com invariantes e consumidores existentes (FIN05/06, UX127, UX150, FIN04A) | Testes de apresentação e paridade com fixtures idênticas, sem trocar oráculos monetários | Alto se regressão |
| Capturas e validação de interface | Inconclusiva | Checkout bloqueado por DNS; nenhum comportamento observado novo | Gate A com workflow/fixtures públicas e artefatos visualmente inspecionados, antes de código produtivo | Médio |

### 9.2 Decisões semânticas e de arquitetura

- Subtotal considerado é a soma das linhas do ledger, inclui reserva geral e, quando aplicável, margem italiana. Não é custo final nem limite inferior garantido. Quanto reservar é recommended_brl do envelope parcial, sem caução; em destaque por responder à decisão de caixa, não por ter maior certeza. Se indisponível, exibir estado e manter subtotal válido, sem fallback inventado. Não usar três cards de cenários no cabeçalho: os três valores já existem, mas ficam nos detalhes da recomendação, com os rótulos indicativos/parciais e condições atuais.
- Caução para planejamento = envelope.deposit_brl; caixa com caução conhecida = envelope.cash_with_known_deposit_brl. Ambos do mesmo envelope. Preservar None vs Decimal(0). Mostrar caixa indisponível se caução desconhecida. Se report.deposit_brl difere, mostrar referência do roteiro na composição com nota de escopo; se desconhecida mas envelope usa referência conservadora conhecida, não promover a primeira a conhecida. Se iguais, evitar repetição visual. Não somar valores em apresentação nem alterar a metodologia.
- dashboard_projection.expenses_brl exclui apenas reserva geral; não equivale a envelope.expenses_before_margins_brl. Evitar rótulo genérico 'despesas sem reserva' se sugerir exclusão de todas margens. Detalhar margem italiana original, alta absorvida e margem residual usando campos existentes. Não duplicar reserva geral, margem ou caução. A composição detalhada deve manter acesso aos valores e condições da referência do relatório, inclusive quando o envelope falha.
- FIN04A: recomendação principal continua independente da hipótese explícita. A alternativa substitui o complemento provisório; faixa do subtotal com adicionais e faixa alternativa de caixa são grandezas distintas. Sensibilidade cambial continua stress parcial separado, nunca somado automaticamente. As limitações materiais (cobertura parcial, condições de moradia, passeios não precificados, preços de 2027 a validar) não podem ficar apenas em expander. Não inventar economia ou cobertura.
- Meta: não há meta passada à chamada oficial examinada; omitir no resumo, preservar o recurso de meta opcional no contexto de simulação e a meta histórica rotulada. Não fazer novo acesso a estado privado.

### 9.3 Rerun — desenho mínimo

Manter render_route_budget como orquestrador. Na passagem do dashboard, reservar o contêiner de resumo no ponto superior (preservar identificadores/semântica úteis aos consumidores) e preencher após a seção de controles FIN04A, junto à faixa condicional e ao envelope. Alternativa: manter o subtotal no slot atual, inserir o slot existente fin09d_reserve dentro/ao lado dele, preenchido no final. Escolher no Gate A a menor alteração que evita duplicação e preserva layout/ordem visual, keys e recuperação de erro. Extrair apenas se necessário um renderer de apresentação que receba envelope já calculado; manter compatibilidade de render_planning_reserve nos outros contextos. Não chamar planning_reserve_summary uma vez para card e outra para expander (o produtor pode carregar pesquisa pública de moradia e calcular sensibilidade). Não introduzir cache, persistência, nova consulta ou nova projeção. Reaproveitar o fluxo inicial e a segunda projeção já existente quando faixa válida. A distribuição deriva do mesmo ledger; demonstrar que a FIN04A só altera campos condicionais; se não demonstrável, alimentar os consumidores sensíveis com o report final sem recalcular produtores desnecessariamente. Preservar criação de slots vazios a cada rerun, clear por scope, try/except e fallback. Validar ativação, edição, faixa invertida/vazia, desativação, navegação/troca de escopo, retorno à tela e envelope indisponível, com contagem de chamadas ao produtor no fluxo testado.

### 9.4 Esboço refinado (conceitual, não captura)

```
ORÇAMENTO DA VIAGEM
[contexto real: duração / base / etapas]
┌──────────────────────────┬──────────────────────────┐
│ QUANTO RESERVAR           │ SUBTOTAL CONSIDERADO     │
│ [recommended_brl]         │ [partial_total_brl]      │
│ Indicativo, sem caução    │ Inclui reservas          │
└──────────────────────────┴──────────────────────────┘
Estimativa parcial • pendências materiais • preços a confirmar
[Caução para planejamento]   [Caixa com caução conhecida]
[Entender a recomendação ▾]  cenários, margens, stress, condições
[Hipótese FIN04A, se válida]  alternativa separada

Distribuição das despesas (existente; ações nas rubricas)
[Prioridade principal e demais ações, sem repetir]
[Etapas da viagem ▾]
[Composição, condições, fontes e conciliação ▾]
```

Mobile: empilhar mantendo recomendação/subtotal e ressalvas próximos; não forçar colunas estreitas. Se o envelope for indisponível, subtotal permanece com aviso; se a projeção for indisponível, preservar fluxo de recuperação e histórico isolado. O detalhe de caução do roteiro e as reservas/margens ficam reconciliáveis, sem criar uma quarta métrica concorrente. Refinar posição de FIN04A e detalhes com capturas reais. Nenhum valor fictício no produto.

### 9.5 Plano incremental revisado e aceite adicional

1. Gate A ainda aberto: executar baseline real com fixtures públicas em tema claro/escuro e perfis padrão (mobile/desktop/notebook/ultrawide); medir hierarquia, densidade e performance. Inspecionar screenshots, identificar ações, validar contratos e alternativa de slots. Aprovação explícita do esboço/diagnóstico visual antes de B1.
2. B1 é a menor implementação proposta: promover recomendação, subtotal, caução/caixa reconciliados, corrigir rótulos e manter avisos relevantes; separar alternativa FIN04A e cenários; reusar renderer e slots. QA dirigido, invariantes e capturas após B1. Não criar três cards de cenários, novo gráfico, meta, simulador, rateio por etapa ou novo motor.
3. Checkpoint pós-B1: comparar screenshots e métricas com baseline. Se objetivos de UX atendidos, ir diretamente a B4. B2 (densidade da distribuição existente) e B3 (etapas/prioridades) são condicionais a evidência de ganho residual; registrar decisão e obter aprovação para qualquer ampliação. Não redesenhar áreas vizinhas por conveniência.
4. B4: além dos gates originais, fixtures com cauções distintas, iguais, desconhecidas, zero e envelope conservador conhecido enquanto referência atual desconhecida; caixa reconciliado; reserva geral e margem italiana diferentes; envelope None/erro; cenários parciais; FIN04A válida, inválida, desativada, vazia, mudança de escopo e alternativa abaixo da provisão; alvo ausente ou apenas simulação; despesas compartilhadas, adoções e referências incompatíveis, lacunas, deduções, base fora da França, cesta vazia. Testar que subtotal, recomendações, cenários, cauções, caixa, projeções, proveniência, decisões e estado privado permanecem iguais antes/depois; verificar ausência de chamadas extras ao envelope, projeção ou pesquisas desnecessárias. Preservar testes monetários existentes; atualizar somente seletores/rótulos com evidência de equivalência. AppTest, Playwright, CI, benchmark e review formal, capturas reais inspecionadas. Não declarar aprovação do gate sem execução.

Status: revisão documental estática concluída; Gate A visual pendente, sem implementação funcional e sem merge. Aguardar aprovação explícita da abordagem revisada.
