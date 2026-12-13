# UX142 — Distribuição visual da temporada europeia e despesas compartilhadas

Status: revisão complementar aprovada; implementação incremental em draft. Base auditada: main 9166843 (UX141 integrada). Sincronizar com a main antes de implementar.

## Objetivo e composição visual

Completar a experiência da UX141 nas duas abas restantes de Simulações financeiras, usando o mesmo padrão de leitura: resumo oficial e alternativa, distribuição das despesas efetivamente consideradas, valores fora do subtotal e pendências, editores existentes, detalhes técnicos recolhíveis. Não criar outro simulador ou outro cálculo.

### Temporada europeia

- Resumo compacto do roteiro salvo e da alternativa, com cidade-base e duração efetivamente correspondentes ao relatório, quando disponíveis. Não criar uma segunda seleção de cidade ou duração.
- “Para onde vai o dinheiro na temporada europeia?”: quatro grupos canônicos housing (Moradia), food (Alimentação e consumo), transport (Transporte urbano) e outings (Passeios europeus). Ordenar pela materialidade dos valores conhecidos, preservar desconhecidos e não selecionados. Barra proporcional ao maior valor conhecido, com legenda de escala, sem percentuais de cobertura.
- Cada linha tem valor, estado de cobertura/origem e detalhes recolhíveis. Moradia detalha aluguel, taxas e utilidades somente quando existentes no ledger; alimentação detalha supermercado e restaurantes; transporte e passeios mostram apenas parcelas e proveniência efetivamente consideradas. Usar os detalhes de destinos/grupos que já pertençam ao relatório e sejam compatíveis, sem reconstruir itinerários ou somar estimativas externas.
- Não somar taxas novamente por exibi-las no detalhe de Moradia. Não criar categoria “Outras despesas locais” sem classificação canônica; instalação, seguro e demais despesas agregadas continuam no Geral.
- Caução reembolsável separada, fora do subtotal. Distinguir desconhecida, conhecida (inclusive zero) e não aplicável quando o contrato comprovar. Avisos sobre inclusões, taxas e condições da moradia devem permanecer acessíveis, inclusive quando a linha possui valor.
- Manter duração, cidade-base, moradia, alimentação, transporte e passeios abaixo da visão financeira; preservar Cotações, encaminhamento de imóvel, preservação e adoção de hipóteses, reset e navegação.

### Geral

- Distribuição mais compacta, sem duplicar a visão financeira global: Passagens e deslocamentos aéreos (flight) e Instalação, seguro e demais despesas (other). Caso esta última seja agregada, manter agregada, sem inventar decomposição de seguro/instalação. Se houver detalhes canônicos, permitir expansão.
- Reserva de emergência em bloco separado, protegida, não despesa de consumo. Ajustes de conciliação em linha separada com sinal e explicação; não são receita, desconto comercial ou despesa. Evitar repetir textos do roteiro salvo e alternativa: apresentar valores lado a lado quando houver espaço, com rótulos inequívocos; empilhar em mobile. Mostrar igualdade sem ocultar o escopo.
- Não incluir câmbio como rubrica de despesa, nem margem italiana, caução ou gastos de outras etapas. Câmbio, passagens, reserva, meta e controles avançados permanecem nos seus editores atuais.
- A conciliação pode incluir covered_fees (dedução de taxas já provisionadas ou alocação de provisão histórica) e diferenças de fonte/projeção. A moradia apresentada na temporada é o valor bruto das rubricas; não aplicar o crédito na temporada e outra vez em Geral. Quando pertinente, indicar junto à moradia que existe ajuste separado em Geral, sem apresentar economia líquida não certificada. Preservar os ajustes no ledger e exibir uma única vez no total consolidado.

## Arquitetura

Auditar financial_comparison_ui.render_stage_summaries(), _stage_amount(), _STAGE_GROUPS, financial_dashboard_model.dashboard_projection(), _state, financial_dashboard_ui._bar, italy_expense_distribution_ui (UX141), budget_composition_model.compose_budget() e os slots stay_summary/general_summary em app.py.

- Usar a projeção já reconciliada de cada relatório em render_stage_summaries. Oficial em consulta; alternativa efetivamente aplicada em edição. Não ler preços de catálogos, reconstruir hipóteses ou usar valores ainda não aplicados. Não executar projeção por grupo. Preservar a UX141.
- Reusar o renderer de barras, escapes, detalhes recolhíveis e tradução de unidades/fontes da UX141 quando possível. Extrair somente helpers de apresentação realmente comuns, pequenos, testáveis, sem dependências financeiras. Não generalizar o particionamento italiano, criar classes/framework de gráficos ou refatorar app.py. Usar grupos por chave estável de dashboard_projection, não por texto. Detalhes reutilizam rows e provenance sem somá-los novamente.
- Respeitar estados e origens existentes: estimativa parcial, provisão histórica, hipótese manual/adotada, desconhecido, zero documentado, não aplicável e passeio não selecionado. Em especial, outings.no_selection e price_state devem ser preservados; valor zero de uma verba histórica não prova gratuidade, e valor conhecido não prova cobertura integral. Não deduzir origem de ausência de metadata. Usar coverage, group.missing, estados e avisos pertinentes do relatório; não inventar pendências nem concluir disponibilidade. Exibir fontes internas identificadas, links externos com rótulos legíveis e detalhe parcial quando não reconciliável.
- Reconciliar centavos: os quatro grupos da temporada correspondem ao subtotal da etapa; flight + other ao subtotal de despesas compartilhadas. Itália + temporada + despesas compartilhadas + reserva + conciliação = subtotal canônico. Caução não entra na soma. Não apresentar subtotal desconhecido como zero. Valores agregados mantêm limitação explícita. Não calcular diferenças quando o comparador não certificar equivalência.
- FIN10/FIN11 podem evoluir componentes e evidências. Consumir os contratos existentes na main atualizada; não antecipar novos componentes, nem resolver lacunas financeiras nesta UX.
- Nenhuma alteração de cálculo, fontes, preços, margens, reservas, ledger, persistência, adoção, modelos de domínio ou FIN09/10/11. Manter a ordem de avaliação e chaves de widgets, abas nativas e handoffs UX140/141. Não adicionar JS ou CSS de navegação.

## Validação

1. Testes de apresentação/partição com relatórios canônicos fundamentados e históricos, modo consulta e edição; agregados, origens desconhecidas, falta de preço, zero, não aplicável, passeio não selecionado, adoções, indisponibilidade e rubricas futuras nos grupos. Conferir que as linhas originais não são alteradas.
2. Testar moradia com aluguel, taxas, utilidades, caução e covered_fees, inclusive valores parciais e crédito negativo. Provar reconciliação ao centavo e ausência de dupla contagem. Reserva e ajustes separados do consumo; other agregado sem divisão inventada.
3. AppTest e Playwright: aproveitar os cenários UX139/140/141, sem ampliar a matriz desnecessariamente. Alterar cidade/duração, consumo, moradia e passagens; validar projeção correspondente, estado, retorno Cotações, consulta/edição, reset e continuidade Itália/Temporada/Geral; detalhes recolhidos/expandidos e fontes. Comparar ledger antes/depois com entradas idênticas e replays financeiros disponíveis.
4. Capturas reais desktop 1440x900, mobile 390x844 e ultrawide 3440x1440. Conferir legibilidade, alinhamento, geometria UX139, ausência de overflow, resumo antes dos controles, reserva/caução/conciliação visualmente separadas. Não enfraquecer os testes anteriores da Itália nem os handoffs.
5. CI completa, review formal, correções e registro das evidências e limitações. Não mergear automaticamente.

## Sequência

Auditoria de contratos -> extrair apenas apresentação compartilhada necessária -> integrar Temporada -> integrar Geral -> testes de reconciliação, continuidade e paridade -> inspeção de capturas e review. Um único PR de UX, sem pesquisa financeira. Validar antes de encerrar.

## Revisão complementar
Preservar HTML da UX141 via extração estritamente visual; não reutilizar classificador italiano. excursions permanece única fonte de valor: explicar grupos com compartilhado e destinos, verificar parcelas disjuntas, nunca somar total_known_brl novamente. Moradia usa estados/adoções existentes, bruto com covered_fees apenas na conciliação. Contexto de cidade usa nomes já carregados pelo app. Não tratar passeio não selecionado ou rubrica não aplicável como pendência. Manter demais critérios e gates, sem merge automático.
