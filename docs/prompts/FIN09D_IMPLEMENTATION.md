# FIN09D — Consolidação financeira e reserva recomendada

Atue como Staff Software Engineer Python/Streamlit. Base bca0c39 (FIN09B mergeada); respeitar AGENTS.md. Um PR incremental, draft até revisão formal e CI. Não mergear automaticamente.

## Objetivo
Entregar um envelope de caixa indicativo e auditável para dois adultos, separado do ledger de despesas: subtotal considerado, provisões, lacunas, faixas de incerteza, reserva geral, margem italiana residual, risco cambial e caução. R$80 mil é apenas referência, nunca alvo. Não prometer custo final, suficiência ou disponibilidade em 2027.

## A — Auditoria e baseline
Inspecionar financial_dashboard_model.planning_reserve_summary, dashboard_projection, financial_dashboard_ui, route_budget_model, budget_composition_model, stay_financial_projection.housing_planning_summary, italy_financial_projection.italy_lodging_planning_summary, consumidores Orçamento/Simulações/Cotações/comparação de duração e FIN08 replay. Reusar contratos canônicos, sem outro ledger, persistência, motor ou catálogo. Identificar provisão herdada de passeios versus faixa FIN04A explicitamente informada, margem italiana já incluída, taxas conciliadas, caução desconhecida e origem cambial. Registrar replays Sélestat 45/50/65 dias, 15 Itália, férias 30, EUR6,30/CHF7,10, Obernai/Basel/Interlaken, sem hotel e com uma noite atribuída: subtotais FIN09B 88974,90/94870,97/103457,34 e +1491,00 quando aplicável; caução 630. Preservar dez baselines FIN09A e casos manuais/adotados.

## B — Reconciliação
Evoluir planning_reserve_summary, não substituir. Separar despesas consideradas das reservas e margens já no ledger; recompor provável, conservador e caixa recomendado com ponte aritmética verificável. Complemento de passeios = max(0, provisão herdada - parcela já contabilizada) apenas se pendente; nunca dizer que representa preço pesquisado. Se FIN04A tiver faixa confirmada, tratar como alternativa explícita ao complemento, não somar duas provisões do mesmo escopo; conservar a faixa separada se escopo incompatível. Não repor provisão removida por escolha manual sem explicar. Não tratar ausência como zero ou cobertura total. Faixas de aluguel/Itália só com escopo e valor reconciliados; margem italiana absorve alta compatível antes de adicionar residual; preservar taxas e créditos sem duplicar. Avaliar pernoite FIN09B: ponto médio já no ledger, eventual dispersão apenas delta para mesma unidade/noites, nunca outro quarto. Caução recuperável fora de despesas; desconhecida não vira zero; caixa com caução conhecida não afirma cobertura de todas as cauções.

## C — Risco cambial
Reusar câmbio e proveniência do ledger; expor cenário de sensibilidade explicitamente hipotético EUR/CHF (por exemplo +5/+10%, não previsão). Reprecificar apenas parcelas cuja moeda, quantidade e taxa são demonstráveis; distinguir BRL fixo, manual/adotado com taxa preservada, parcelas sem base cambial e reconciliações. Preferir reexecutar a projeção canônica quando inputs idênticos disponíveis; não aplicar percentual ao total BRL, nem somar cenário de stress à margem como se fosse despesa. Mostrar escopo parcial, exposição por moeda, delta e limitações. Sem novas configurações obrigatórias. Não alterar taxa oficial, decisão ou orçamento ao simular.

## D — Apresentação
Evoluir painel existente Quanto reservar para a viagem?, com hierarquia legível: subtotal canônico, custo provável indicativo, conservador parcial, caixa recomendado indicativo, caução à parte. Mostrar ponte com complementos, aumentos de faixas, reserva geral e margem residual; distinção entre estimativa, provisão, pesquisa pendente e hipótese. Mesmos dados/semântica nas telas que apresentam envelope; Simulações e duração devem usar escopo real da alternativa, nunca substituir o plano salvo. Não confundir Cotações com total recomendado; não apresentar ranking de subtotais incompletos. Preservar navegação, keys, privacidade, responsividade e fluxos de adoção.

## E — Testes e entrega
Testes dirigidos: reserva zero/positiva, margem italiana maior/menor que alta, pernoite zero/um/dois, faixa FIN04A ausente/explícita, despesas desconhecidas, caução zero/desconhecida, manual/adotado, moedas misturadas, BRL fixo, dados incompletos, arredondamento, não mutação. Replays integrados e paridade por rubrica para mesmo cenário; preservar golden values, gates e testes existentes. Registrar valores observados versus esperados, fontes reutilizadas e limitações em docs/audits/FIN09D_RESERVE.md. CI integral, benchmark e QA visual no HEAD final. Review formal de dupla contagem, contratos e UX; não declarar concluído sem confirmação. Não pesquisar novamente preços sem lacuna material, não fazer redesign geral, não implementar otimização/novas entidades/reservas reais.

## Sequência
1. Auditoria e ponte reconciliada no produtor existente.
2. Complementos e risco cambial com testes de escopo.
3. Integração visual e paridade de consumidores.
4. Replays, review, correções e validação final.
