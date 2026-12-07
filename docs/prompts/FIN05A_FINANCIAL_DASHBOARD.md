## FIN05A — Prompt revisado

**Status:** planejamento em draft. Não implementar, marcar ready ou mergear sem aprovação explícita. Base auditada: main `7b9503d`.

### Contexto e decisão de produto
Atue como Staff Software Engineer Python/Streamlit e UX Designer. O casal precisa entender quanto a viagem poderá custar, o que pesa no orçamento e o que ainda merece pesquisa. Jornada reversível: Entender (Visão financeira), Pesquisar (Cotações), Simular (Simulações), sem wizard. Definir desde já a arquitetura de informação dessas três atividades. Cotações só vira tarefa pública quando FIN05D entregar conteúdo funcional; memória de cálculo permanece secundária. Reaproveitar navegação pública/legada e design system. Esta entrega incorpora os insights essenciais de FIN05B e fundação de navegação de FIN05E; não depende deles.

### Auditoria e fontes de autoridade
- `route_budget_model.py`: current_itinerary_projection, itinerary_projection_inputs, route_budget_projection; `budget_composition_model.py`: ledger reconciliado; `unified_budget.py`, `official_budget_model.py`: cálculo e referência histórica; `budget_sections_ui.py`, `route_budget_ui.py`, `app.py`: consumidores. CONS01 já compartilha a projeção. Não recalcular despesas nem criar outro motor.
- `quote_research_ui.py`: UX38 já tem CRUD privado, comparações e prévia simples de hospedagem. A jornada de cotações será FIN05D; não duplicar.
- `housing_finance_ui.py`: FIN02 já adota moradia; `italy_budget_ui.py` e ITA03 já sustentam hipótese italiana.
- `ux64_navigation_model.py` tem 2 tarefas públicas e `ux_navigation.py` tem Detalhamento legado: definir destino de cada CTA e manter rotas antigas. Não publicar tarefa vazia.

### Interface e implementação
1. Cabeçalho enxuto: dois adultos, cidade-base real, dias totais, dias na Itália e na base, noites de hospedagem conforme housing_window. Hero: subtotal das despesas consideradas (inclui reserva), valor sem reserva, reserva incluída, indicação de estimativa parcial. Caução separada, inclusive desconhecida; faixa adicional FIN04A válida perto do subtotal sem duplicação, nunca mínimo garantido/custo final.
2. Um gráfico horizontal legível de distribuição das despesas, com valores BRL visíveis e percentuais apenas se denominador adequado. Agrupar cada linha reconciliada exatamente uma vez, usando chaves e rótulos canônicos; preservação de deduções, ajustes, taxas já cobertas, resíduos, fontes mistas e valores desconhecidos. Gráfico proporcional não apropriado quando negativos ou incompletude impedem interpretação; mostrar barras assinadas ou tabela. Não ocultar parcelas negativas. Soma em centavos igual ao subtotal, sem reserva = subtotal - reserva. Não fabricar detalhamento de snapshot.
3. Contexto italiano e europeu em blocos compactos: duração e hipótese/provisão italiana (alertar divergência), cidade, noites, moradia e destinos/passeios. Não alocar voos, seguro, taxas ou reserva transversal a uma etapa arbitrariamente.
4. Até três ou quatro insights essenciais, com fato, por que importa e ação: moradia ainda provisionada; Itália com duração divergente; passeios selecionados com preços parciais; maior rubrica ou outra pendência pertinente. Não inventar oportunidades de economia; não usar sensibilidade genérica de 10%. Exibir apenas os estados compreensíveis necessários: Provisão, Pesquisado (documentado, não necessariamente incorporado), Hipótese utilizada, A pesquisar. Múltiplas origens ficam explícitas; referência parcial não promove a rubrica inteira. Reserva não é evidência de preço; caução não é despesa. Sem score, LLM, motor genérico ou contagem misturada de mensagens. Classificação conservadora com os contratos atuais; acrescentar metadado apenas se necessário.
5. CTAs contextuais funcionais para Simulações, hipótese italiana e pesquisas/cotações acessíveis hoje, usando rotas/handoffs existentes; quando FIN05D integrar Cotações, atualizar CTA. Se não houver rota confiável, indicar ação textual em vez de botão morto. Memória de cálculo e referência histórica acessíveis, mas secundárias. Evitar expansores aninhados, redundância, grandes espaços e rótulos internos.
6. Reutilizar `ux_shared_ui_presentation.py`, estilos, money_brl/money_units. Modelo puro de apresentação apenas se justificar agrupamento e regras simples; UI específica conforme necessidade, não wrappers. Preparar uma projeção reconciliada por contexto, mantendo uma única montagem dos widgets FIN04A e escopo REC03A. Se projeção indisponível, mostrar estado real e referência histórica separada.
7. Preservar quote summary até FIN05D, sem prejudicar consulta privada; não carregar cotações automaticamente. Não alterar fontes, fórmulas, armazenamento, TripPlan, hipóteses ou identidade.

### Aceite e testes
- Cenário representativo: Strasbourg, 15 dias Itália + 60 na base, casal, apartamento inteiro, trabalho remoto, passeios parcialmente precificados. Usar dados do projeto e hipóteses explicitadas; sem inventar preços. Incluir variantes Metz, Mulhouse, Colmar, fonte snapshot/live, zero/None, negativo, origens mistas, fora da França, sem passeios, seleção indisponível.
- Primeiro viewport comunica subtotal e prioridades; distribuição imediatamente acessível; memória técnica secundária. Validar desktop e viewport estreito, contraste, labels e CTAs. Capturar antes/depois se ambiente permitir; registrar limitações, não confundir AppTest com navegador.
- Testes unitários de agrupamentos, centavos, reserva/caução, insights, estados; AppTest de consumidores reais, paridade Planejar/Visão/Simulações/Detalhamento, faixa válida/inválida, navegação e imutabilidade. Preservar FIN04A/B, UX84/127 e CONS01, CI completa e review.
- Sem trabalho de adoção novo (FIN05D), comparação de dois cenários (FIN05C), nova persistência ou pesquisa de preços. FIN05B e E só são reconsiderados após jornada completa.

### Implementação inicial
- Dashboard isolado ao contexto da Visão financeira; projeção reconciliada FIN04A única, agrupamentos de apresentação e insights determinísticos, reserva e caução separados. Sem alteração de fórmulas, origens ou rotas públicas.
- Memória de cálculo, faixa e histórico continuam acessíveis; botão existente de Simulações preservado. Cotações privadas continuam opt-in e no fluxo atual até FIN05D.
- Distribuição textual e barras de participação somente com valores não negativos; quando existem deduções, mantém distribuição assinada sem proporções. Testes de modelo e consumidores; inspeção em navegador ainda não executada.

### Correções após review
- Distribuição e prioridades lado a lado; CTA nativo de Simulações junto às prioridades, com instrução de personalização. Uma única montagem do CTA e dos widgets da faixa.
- Barras em escala comum (maior parcela absoluta), eixo zero para valores líquidos negativos e valores/ajustes explícitos. Percentuais somente se não houver negativos ou desconhecidos. Origem perto do subtotal.
- Prévia UX38 explicitamente histórica; suprimir delta quando duração da base divergir da duração histórica. Integração canônica de cotações fica no FIN05D.
- Priorizar incompatibilidades de duração e custos desconhecidos, depois impacto das parcelas consideradas, sem score. Preservar cálculos, reserva e caução.

- Testes adicionais: fixture sincronizada baseada no FIN03A, deduções de centavos, renderização assinada, estimativa indisponível, acesso ao fluxo de cotações sem login, supressão de delta histórico por duração e CTA real para Simulações no UX127. CI do commit anterior afd2a5d integralmente aprovada; nova CI necessária.
