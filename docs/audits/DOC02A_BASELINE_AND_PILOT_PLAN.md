# DOC02A — baseline atualizada e plano de piloto (incremento 1)

**Estado:** inventário estrutural completo; auditoria semântica e Gate A pendentes. Nenhuma remoção ou consolidação autorizada.
**Base funcional fixa:** [7dc86f52c1e95e75d19a85e1a585d49c6c5081e2](https://github.com/clevertondecker/europe-trip/commit/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2). Referência anterior: 3360570a4aba46cefed3dbf58c2b0d5af3962ffd (DOC01).

## 1. Inventário reproduzível

Árvore Git recursiva não truncada; somente blobs .md (case-insensitive), bytes conforme Git, sem diretórios, JSON ou TSV. O [manifesto](doc02a_inventory_preliminary_2026_12.tsv) contém uma linha por caminho, SHA, tamanho, classificação preliminar, dados DOC01 e permalink da base fixa. 499 blobs anteriores preservados, dois acrescentados pela UX152, nenhum removido ou alterado.

| Local | Markdown | Bytes |
|---|---:|---:|
| Raiz | 21 | 138336 |
| docs/prompts | 162 | 1255156 |
| docs/audits | 165 | 1948097 |
| docs/research | 20 | 147119 |
| docs/archive | 15 | 96035 |
| Outros docs | 118 | 708309 |
| Total | 501 | 4293052 |

Proxy grosseiro de 4 bytes/token: 1.073.263 no universo total; 313.789 nos prompts. Não é tokenização real nem consumo por tarefa. Bytes serão medida primária. Dos 139 retidos pelo [DOC01](https://github.com/clevertondecker/europe-trip/blob/6f4e31a2ff42f83350ec8e833dcd0f3fc3e10767/docs/audits/doc01a_candidate_dependency_review_2026_12.tsv), 67 domínio ativo, 41 evidência, 24 contrato, 5 parcial, 1 dependência, 1 link. Outros 362 caminhos fora do conjunto retido. Campos DOC01 são históricos, não prova de dependência atual. Nenhum candidato autorizado para remoção.

## 2. Concorrência e dependências

PRs abertos: #484, #481 UX151, #367 REC12D4, #365 REC12D2, #287 UX134. #483 UX152 já integrado. Os quatro outros PRs abertos alteram oito caminhos de especificação; o manifesto indica interseção literal com a base. Não é análise semântica: UX151/UX134 podem consumir contratos financeiros, REC12D2/D4 custos de passeios/logística. Revalidar antes de cada lote. A main avançou 20 commits desde DOC01, incluindo código/testes/workflows UX152, pertencentes à main e não à DOC02.

Referências literais atuais, padrões dinâmicos (glob/rglob/pathlib, templates, geração de links), scripts, workflows, testes e referências externas precisam de revisão individual. Clone local indisponível por DNS; coleta por conector GitHub. Não presumir ausência de dependências. Tentativa de sincronizar a branch por construção de árvore rejeitada pelo GitHub (base_tree inválida); manifesto atualizado por API de conteúdo na branch existente. Sincronização da branch ainda necessária antes da validação final.

## 3. Triagem inicial do piloto financeiro (não é contrato novo)

28 prompts FIN02–FIN15B, incluindo dois FIN13, total 270946 bytes (~67737 tokens por proxy). Universo candidato, não contexto obrigatório. FIN06–15 também têm auditorias; UX127/144/147/150, ITA, BASE04C e DATA26/47/48 podem conter regras. Não inferir precedência pela numeração.

Inspecionados AGENTS, índice, AGENT_2_COSTS, HOUSING_SHORT_STAY_DECISION, código integral de orçamento oficial/moeda, símbolos dos modelos e testes, amostras FIN09A/09D/15B e títulos dos dez prompts FIN02–FIN05E. Leitura integral dos prompts, PRs de origem e paridade regra a regra ainda pendentes.

| Tema | Âncoras a verificar | Testes (em tests/) |
|---|---|---|
| Orçamento oficial e simulação | official_budget_model.py: official_budget_projection, official_simulation_result; unified_budget.py: resolve_french_budget, scenario_total | test_ux127_official_budget.py, test_unified_budget.py |
| Moeda | money_units.py: known_brl, known_eur_equivalent, money_delta | test_unified_budget.py |
| Moradia | housing_finance_model.py: monthly_stay_amount, housing_finance_hypothesis, planning_housing_reference, paid_month_housing_reference, planning_housing_band | test_fin02_housing_finance.py, test_fin13_housing_range.py, test_fin15b_housing_method.py |
| Cotação privada | quote_research_model.py: validate_quote, comparable_quotes, reviewed_bound_quote, housing_budget_whatif | test_fin12a_bound_quotes.py, test_fin12a_quote_consumers.py |
| Alimentação e duração | FIN09A, produtor a rastrear | test_fin09a_food_periods.py |
| Passeios | official_budget_model.py: planned_outing_costs; attractions_model.py: excursions_overage_brl; AGENT_2_COSTS | test_ux127_official_budget.py |
| Margem e caixa | FIN09D, finance_margin_metrics.py, planning_reserve_summary (produtor a rastrear) | test_finance_margin_metrics.py |
| Itália e fases | unified_budget.py, italy_financial_projection.py, stay_financial_projection.py | test_fin03b_italy_budget.py, test_ita03_housing.py |

Achados: HOUSING_SHORT_STAY_DECISION mistura checklist e cenário/contagem históricos (56–60 noites, 05/09/2027, 35 observações); AGENT_2_COSTS mistura contrato e snapshot de 11 destinos/44 pendências. Preservar informação e separar escopos no piloto. official_budget_projection mantém cenário de referência e apenas excesso conhecido de passeios; não equivale automaticamente ao ledger reconciliado. FX fixo de referência não é taxa em tempo real. FIN15B usa fixture público e custos parciais; não comprova disponibilidade comercial.

## 4. Protocolo pré/pós proposto

Mesma base funcional, índice primeiro, abrir documentação necessária e símbolos/testes necessários à conferência. Registrar caminhos, linhas, consultas, bytes UTF-8 efetivamente abertos, ceil(bytes/4) como proxy, regras corretas, contradições e omissões. Separar documentação de código/testes. Não contabilizar candidatos como contexto lido. Gabarito deve ser congelado antes do replay; avaliação independente se disponível, senão replay manual com viés declarado.

- F1: fonte oficial, excesso versus provisão, custo desconhecido. Verificar official_budget_projection e testes UX127.
- F2: faixa mensal, janela, encargos, caução, cotação privada. Verificar modelos de moradia/cotação e FIN02/13/15B/12A.
- F3: duração, fases, noites versus consumo, preços versus frequência e parcialidade. Verificar FIN09A/C e produtores.
- F4: reserva, margem, compromisso e stress FX sem dupla contagem. Verificar FIN09D, FIN12A/B e finance_margin_metrics.
- F5: Itália/França, moedas, escopos e passeios agrupados. Verificar unified_budget, produtores e money_units.

Reutilizar índice e AGENT_2_COSTS onde pertinente; avaliar uma página financeira única apenas se não houver fonte suficiente. Não editar AGENTS antes de validar piloto. Medir ganho de localização com paridade, não exclusões.

## 5. Pendências

Inventário estrutural 501/501 e concorrência atualizados. Pendente revisão semântica individual, PR associado, referências literais/dinâmicas/externas, conhecimento único e destino por documento, inclusive 139 retidos e 362 demais. Pendente gabarito e baseline de recuperação por tarefa. Gate A não atingido. DOC02B só após aceite de A; C–D após B; E exige aprovação individual. Sem exclusão, alteração funcional, aprovação automática ou merge.

## 6. Incremento 2 — triagem semântica dos prompts FIN

Base funcional permanece 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2. Consultados os 28 arquivos FIN; leitura integral ou substancial dos onze FIN02–FIN06B2 (trecho de FIN05D truncado na apresentação), leitura dirigida de seções/excertos dos dezessete restantes. Não equivale a revisão integral ou paridade. Manifesto atualizado por arquivo: natureza preliminar, regras/decisões a preservar, destino candidato (símbolo/teste/auditoria) e PR integrado associado pelo título, com campos históricos DOC01 mantidos separados. Lista REST de PRs confirma merges #301, #353, #354, #387, #389, #391–395, #406, #429, #433, #450–455, #457, #459–461, #465–466, #470–471, #479. Associação por título não comprova autoria de cada blob; verificar diff/histórico quando necessário. Nenhuma exclusão proposta.

**Cobertura de triagem:** 28/28 prompts FIN, 28/501 Markdown no inventário com classificação inicial nesta rodada; demais 473 ainda não passaram por esta triagem. Todos os 28 continuam retidos, inclusive os registros de CI, correções e limites de QA. Não confundir 100% de identificação estrutural com 100% de auditoria semântica.

Conflitos e duplicidades identificados para investigação:
- FIN03B: 10/11 dias e FIN05C: 65–75 dias descrevem versões anteriores; FIN09C amplia domínio total para 45–75. Confirmar limites e exceções no código de domínio antes de canonizar. Fixtures antigas são evidência histórica, não preferência atual.
- FIN03A/04A/04B/05A/07A: orçamento oficial de referência, projeção reconciliada, subtotal do roteiro e alternativa não são somáveis. Âncoras existentes localizadas: official_budget_model.official_budget_projection, budget_composition_model.compose_budget, route_budget_model.grounded_itinerary_projection/current_itinerary_projection. A distinção histórica de excesso versus substituição exige validação de consumidores no piloto.
- FIN02/08/13/14/15B: aluguel, encargos, utilidades, caução, janela de datas, escopo de amostras e identidade da propriedade são regras recorrentes; prevalência não pode ser atribuída só por número do PR. FIN13 registra faixa de pequena amostra e fallback de mês pago; FIN15B exige preservar coerência de contribuintes e escopo. Preservar os relatórios e observações originais.
- FIN05D/06B/07A/12A: hipótese e cotação privada não equivalem a adoção; localizar escopo e revisão em financial_quote_handoff, financial_adoption_model e quote_research_model. A precedência de decisão, natureza da evidência e cobertura são eixos independentes.
- FIN09A/B/10/11A/12A: alimentos, turismo incremental, direção, ocorrência e provisão residual são interdependentes. Não somar todo consumo em passeio a uma cesta que já o contempla. Manter distinção entre ausência, gratuidade e serviço compartilhado.
- FIN05A–E/06B2/12B: a UI deve consumir relatório canônico e proteger contexto/estado; descrição de layout não é contrato permanente. Evidências AppTest/CI e inspeções visuais devem permanecer com escopo e data.

Símbolos de route_budget_model, budget_composition_model, financial_dashboard_model, financial_comparison_model, financial_quote_handoff, financial_adoption_model e italy_financial_projection conferidos na base fixa. Ainda falta confrontar corpos de funções, testes e histórico, assim como pesquisar referências literais/dinâmicas e demais documentos. Busca de PR por termo FIN retornou falsos positivos de "fins de semana"; substituída por paginação e filtragem de títulos. A revisão de evidência única e baseline pré/pós por tarefa continua pendente. Gate A ainda não atingido.

## 7. Incremento 3 — retidos DOC01 e primeiro gabarito verificável

Todos os 139 retidos DOC01 foram recolocados em uma fila de risco explícita, com base nos motivos **históricos** existentes (não é revalidação de conteúdo ou dependência): 67 domínio ativo, 41 evidência, 24 contrato, 5 parcial, 1 dependência e 1 link. A coluna doc01_retained_risk_retriage_from_historical_manifest preserva a distinção. Dez documentos financeiros previamente retidos receberam revisão de conteúdo inicial adicional: AGENT_2_COSTS, prompt histórico de orçamentos predefinidos, FIN07C, UX136BC, UX140, UX143, UX144, UX147, UX84 e UX94. Os cinco documentos mais extensos foram avaliados por trechos; os cinco curtos, integralmente ou de forma substancial. Total do inventário com triagem inicial de conteúdo: 38/501; todos retidos. Os demais 463 ainda requerem leitura; os 139 não devem ser considerados revalidados pelo novo rótulo.

### Gabarito parcial, ancorado no código da base fixa

Links abaixo usam SHA 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2. As regras são achados de auditoria e candidatos ao gabarito, não nova documentação normativa. Foram inspecionados trechos de implementação e asserções existentes; não houve execução de testes nesta rodada.

| ID | Regra verificável | Evidência primária e regressão |
|---|---|---|
| F1.1 | Projeção oficial histórica: manter duração do cenário e adicionar somente excesso conhecido sobre a provisão; pendências explícitas. | [official_budget_model.py](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/official_budget_model.py), test_ux127_official_budget.py: test_known_overage_only_and_missing_costs, test_reference_duration_is_explicit |
| F1.2 | Subtotal do roteiro retira a rubrica anterior integral, inclui custos conhecidos uma vez, mantém pendências. Meta não muda custo; seleção indisponível não gera total fictício. | [route_budget_model.py:275–310](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/route_budget_model.py#L275-L310); test_fin04a_route_budget.py: test_target_does_not_change_projection_and_small_fare_increases_subtotal, test_unknown_destinations_remain_pending_and_range_is_explicit, test_manual_adjustments_are_removed_and_ledger_matches |
| F1.3 | Envelope de caixa é derivado do ledger reconciliado, não outro subtotal a somar. Se há pendências ou cesta vazia, residual max(0, provisão herdada − conhecido); reserva e margem italiana retiradas das despesas antes da recomposição. | [financial_dashboard_model.py:351–391](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/financial_dashboard_model.py#L351-L391) |
| F2.1 | Referência mensal: quantidade explícita de meses ou hipótese noites/30; cotação estruturada/simples/assistida exige janela compatível e dois viajantes. Não extrapolar outra janela. | [housing_finance_model.py:427–446](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/housing_finance_model.py#L427-L446) |
| F2.2 | Mês pago é fallback condicional de 28–30 noites e saída até três dias antes de completar mês documentado, não alterar roteiro nem confirmar contrato curto. | [housing_finance_model.py:766](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/housing_finance_model.py#L766); test_fin13_housing_range.py: test_paid_month_is_explicit_fallback_not_short_contract |
| F2.3 | Faixa pequena usa dispersão observada/estresse documentado, não probabilidade. Encargos e caução vinculados aos contribuintes do aluguel; None distinto de zero; propriedades com aluguel mais baixo podem ter despesa maior. | test_fin13_housing_range.py: test_small_samples_keep_observed_bounds_and_replacement_max; [test_fin15b_housing_method.py:109–147](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/tests/test_fin15b_housing_method.py#L109-L147) |
| F2.4 | Adoção revista preserva BRL no FX aprovado, escopo incompatível não fornece preço; revisão/cotação privada ausente ou revogada falha fechada. | [financial_adoption_model.py:199](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/financial_adoption_model.py#L199), resolve_private_quote_adoptions L390; test_fin12a_bound_quotes.py |
| F3.1 | TripPlan: total inteiro 45–75, Itália 8–15, férias 20–30, setup 1–5; férias > Itália + setup. Valores default não representam escolha atual. | [trip_plan_model.py:18–52](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/trip_plan_model.py#L18-L52) |
| F3.2 | Check-in europeu = partida + Itália; checkout = partida + total − 1; noites = dias de temporada − 1. Checkout conta como dia de consumo. Férias europeias incluem setup; remotos divididos segunda–sexta e sábado/domingo sem feriados presumidos. | [rec08_economic_comparison_model.py:22–36](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/rec08_economic_comparison_model.py#L22-L36); stay_financial_projection.py: food_period_counts L20; test_fin09a_food_periods.py: test_calendar_and_setup_in_vacation, test_vacation_boundary_and_last_consumption_day |
| F3.3 | Frequências são hipóteses de consumo e não preços; refeições externas substituem apenas ingredientes identificados das principais refeições, preservando recorrentes e higiene/limpeza; lacunas não viram zero. | [stay_financial_projection.py:390–427](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/stay_financial_projection.py#L390-L427); test_fin09a_food_periods.py: test_substitution_preserves_recurring_items, test_missing_partial_evidence_keeps_other_costs |
| F3.4 | Encurtar janela não remove/reagenda visitas implicitamente; preview_settings bloqueia atribuições fora da etapa. Alternativa tem conflito de timing explícito. | planning_workflow_model.py: preview_settings L43–78, alternative_timing_conflicts L125 |
| F4.1 | Stress FX parcial só sobre despesas automáticas estrangeiras reconciliadas; não reprecificar valores adotados/manuais, BRL, reservas, conciliação ou desconhecidos. | [financial_dashboard_model.py:265](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/financial_dashboard_model.py#L265), financial_adoption_model.py: resolve_adoptions L199 |

### Medição documental inicial (pré-piloto; dois conjuntos controlados)

Foram recuperados os sete blobs abaixo integralmente pelo conector, conferindo SHA contra árvore da base fixa. Cada tarefa começa pelo índice. Contagem de bytes do Git (UTF-8 armazenado), arquivo inteiro, sem dupla contagem dentro da tarefa; consultas de código/testes foram dirigidas em outra rodada e **não** entram no volume documental. Não é teste independente de recuperação, mínimo necessário ou consumo efetivo da IA. É um conjunto fixo de comparação manual; no pós-piloto usar mesma pergunta, índice e protocolo, registrar também código/testes e omissões. Não reivindicar ganho antes do replay.

| Tarefa | Documentos do conjunto | Aberturas | Bytes | Proxy ceil(bytes/4) |
|---|---|---:|---:|---:|
| F1 | INDEX_VIGENTE_HISTORICO; UX127; FIN04A; FIN09D; FIN12A | 5 | 46383 | 11596 |
| F3 | INDEX_VIGENTE_HISTORICO; FIN09A; FIN09C | 3 | 37254 | 9314 |

Tamanho individual: INDEX 13808; UX127 6113; FIN04A 5228; FIN09D 5160; FIN12A 16074; FIN09A 15004; FIN09C 8442 bytes. Gabarito de F1/F3 acima cobre os pontos principais; falta revisão independente e confirmar regras adicionais (escopo de produtores e casos de comparação). F2/F4/F5 ainda não têm baseline de recuperação congelada. F4/F5 exigem completar gabarito, e todas as tarefas precisam de revisão de fontes/consumidores e protocolo de contagem de código/testes.

### Limitações e próxima rodada

Clone local novamente indisponível por DNS (git ls-remote não resolveu github.com). Conector continua disponível. A busca exaustiva de referências e dependências dinâmicas não foi executada; nenhum arquivo tem autorização de exclusão. Expandir leitura por lotes, concluir a análise do gabarito e medir demais tarefas. A branch permanece draft; CI final e sincronização ainda pendentes. Gate A não concluído.

## 8. Incrementos 4 e 5 — triagem financeira inicial completa e baseline documental

O manifesto registra triagem inicial de 110/110 caminhos classificados em finance_housing (110/501 no universo Markdown). Foram adicionados 26 documentos no incremento 4 e 46 no incremento 5. Quatro documentos curtos do incremento 4 receberam leitura integral/substancial; os demais foram avaliados por trechos selecionados (títulos, introduções, conclusões e condições de gate); FIN14_HOUSING_PERIPHERY_RESEARCH, de 335435 bytes, somente nas primeiras 75 linhas. Não afirmar leitura semântica integral nem equivalência. Todos os 110 permanecem retidos.

Separação proposta: preservar integralmente fontes, identidades, recortes de datas, tarifas, resultados de replays, QA, hashes, ADRs e limites de pesquisa; condensar somente regras operacionais verificadas posteriormente no piloto. FIN14/FIN15B registram dados diferentes por município, janela, tipologia e plataforma, não duplicações elimináveis por título. Metas de pesquisa, preferências econômicas e saldo histórico de API não são parâmetros vigentes do motor. O parecer de suficiência comercial FIN15B é histórico; não confundir conclusão técnica com suficiência de mercado. UX127, UX146 e UX150 exigem verificação de precedência em consumidores reais, não apenas por ordem cronológica.

### Baseline manual completa dos cinco conjuntos documentais selecionados

Complemento à seção 7. Blobs recuperados na base fixa 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2 e SHA confrontado com a árvore. Bytes armazenados por arquivo, índice contado uma vez por tarefa; proxy ceil(bytes/4). Não é contexto mínimo nem execução independente da avaliação. Gabarito ainda parcial: F5 precisa de verificação e F4 deve ser completada com consumidores e testes. A equivalência do pós-piloto não foi medida.

| Tarefa | Documentos selecionados (índice em todas) | Arquivos | Bytes | Proxy tokens |
|---|---|---:|---:|---:|
| F1 | INDEX; UX127; FIN04A; FIN09D; FIN12A | 5 | 46383 | 11596 |
| F2 | INDEX; FIN02; FIN13_HOUSING_RANGE_RELIABILITY (prompt); FIN15B; FIN12A | 5 | 56169 | 14043 |
| F3 | INDEX; FIN09A; FIN09C | 3 | 37254 | 9314 |
| F4 | INDEX; FIN09D; FIN03A; FIN12A | 4 | 39935 | 9984 |
| F5 | INDEX; FIN07A; FIN03B; FIN09B; FIN10 | 5 | 65443 | 16361 |

Tamanhos complementares: FIN02 2658, FIN13 9105, FIN15B 14524, FIN03A 4893, FIN07A 17322, FIN03B 4049, FIN09B 13742, FIN10 16522 bytes. Somados por tarefa (com repetição legítima entre tarefas): 22 aberturas, 245184 bytes e 61298 tokens estimados pela soma dos arredondamentos. A soma não representa uma única janela de contexto nem custo de produção. No replay pós-piloto, registrar também consultas, arquivos de código/testes, respostas, omissões e contradições segundo o gabarito completo.

### Dependências e limites do método

Listagem da árvore identificou consumidores candidatos que exigem leitura, entre eles tools/arch10b_documentary_parity.py, tests/test_arch10b_documentary_parity.py, tests/test_arch15b_evidence_validation.py, tests/test_data39_documentary_recovery.py, tools/audit_fin06a_financial_traceability.py, testes FIN11B/C e workflows de auditoria BASE04B/DATA55. A busca GitHub Code Search para docs/prompts, docs/audits, INDEX_VIGENTE_HISTORICO.md e AGENT_2_COSTS.md retornou total_count=0 e incomplete_results=true em todas as quatro consultas. Resultado inconclusivo, não comprova inexistência de referências. Necessária análise direta de consumidores e, quando disponível, varredura local literal/dinâmica do repositório. Nenhuma remoção autorizada. Gate A continua pendente: 391 caminhos fora da triagem inicial financeira, verificação de referências e gabarito completo ainda necessários.

## 9. Incremento 6 — triagem inicial de logística e cidades-base

Base funcional fixa 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2. Os 88 documentos base_logistics e os dois ux_base_comparison receberam classificação de conteúdo inicial e referências candidatas. Onze documentos curtos foram lidos integralmente ou substancialmente (incluindo política habitual, backlog por componente e entregas ROUTES01–06); os demais por introdução, títulos, conclusão e trechos relevantes. Não constitui revisão integral, prova de vigência de cada regra, nem autorização de iniciar DOC02C. Total: 200/501 em triagem inicial, 301 pendentes; 110 financeiros e 90 logísticos. Todos retidos. A classificação dos demais domínios seguirá em DOC02A; o piloto financeiro continua primeiro na consolidação.

### Contratos e conflitos a verificar no piloto/expansão

- Preservar como política explícita o arquivo docs/POLITICA_CONECTIVIDADE_HABITUAL.md, referenciado por AGENTS.md; restrições temporárias fora das datas da viagem não constituem veto isolado à conectividade habitual, mas operação nominal não equivale a circulação comprovada. Retorno, tarifa e disponibilidade 2027 exigem evidência independente. A aplicação DATA61A e suas fontes são evidência histórica a preservar.
- BASE01, BASE02 e BASE03A registram estados históricos de 4, 5 e 20 bases respectivamente; BASE03B e BASE04A/B/C distinguem 34 bases habilitadas das cinco candidatas de pesquisa. Confirmar conjuntos atuais no TripPlan, validadores e capacidades; não inferir habilitação da matriz 39×68 nem aplicar número antigo como política. Matrizes de 30×46 e 4×18 continuam snapshots com escopo próprio.
- ROUTES01–06, DQ20–32, LOG01B/C e REC11–12 distinguem fonte/natureza, validade temporal e estado de prova; ida, retorno, acesso urbano, entrada de atração, transferências e janelas são dimensões independentes. Contagem de transferências não demonstra conexão; distância em linha reta não é caminhada. Não converter evidência indicativa em agenda operacional. Preservar fontes e resultados originais, inclusive lacunas e conflitos.
- REC10/REC12B e REC13A: contribuição gradual, cobertura simples/ponderada, imperdíveis, potencial de descoberta e filtro opcional REC14A não equivalem. A falta de evidência não é ausência de serviço; a descoberta de candidatas não altera recomendação forte ou TripPlan. Conferir fórmula e fronteiras no código antes de consolidar.
- REC12C/D, FIN10 e UX48: hipótese de agrupamento e capacidade de calendário não são confirmação de percurso, preço ou pernoite. O organizador canônico e as regras de incidência financeira permanecem distintos.
- BASE04A/B/C: preservar artefatos/hashes, amostras por direção e janela, replays de paridade e parecer de insuficiência. Contagem de relações pesquisadas não garante comparabilidade, nem promove candidata. UX152 é mudança de apresentação, não novo produtor ou política de ranking.

Referências candidatas no manifesto são pontos de investigação, não validação de todas as funções. Reavaliar PRs concorrentes antes de tocar em seus contratos. Nenhuma alteração na política existente, no índice, dados, código ou documentos históricos; nenhum arquivo removido.

### Verificação dirigida de dependências (incremento anterior)

Leitura de AGENTS.md e índice confirma referências Markdown explícitas à política habitual, LOGISTICS_COMPONENT_BACKLOG_CONTRACT, DQ31, arquivos DATA51 e arquivo histórico. tests/test_data39_documentary_recovery.py consome JSON em docs/audits por caminho; tests/test_arch15b_evidence_validation.py usa rglob de JSON em data. Na inspeção dos dois arquivos ARCH10B, auditoria FIN06A e workflows BASE04B/DATA55 não foram localizadas referências Markdown literais pelos padrões usados; isso não exclui referências dinâmicas/transitivas. Busca de código global incompleta permanece bloqueio para liberar exclusões. Não modificar os JSONs nem seus consumidores. Ainda falta a verificação exaustiva, o gabarito financeiro completo, a revisão dos 301 restantes, sincronização e CI.

## 10. Incremento 7 — pesquisa e destinos, primeiro lote

Triagem inicial de 48/132 documentos de research_destinations, dos primeiros estudos até DATA52_DEC10_REVIEW. Títulos, introdução e conclusões/trechos selecionados; não houve leitura semântica integral. Volume dos 48 blobs: 515903 bytes (tamanho armazenado, não contexto realmente lido). Total geral 248/501; restam 84 de pesquisa e 169 nos demais domínios.

Achados que orientam preservação e futura consolidação:
- CITY_RESEARCH_SOURCE_REGISTRY é candidato a registro reutilizável de fontes; sua lista não comprova preços ou rotas e precisa de revisão de atualidade. A identidade de cidade, estação, atração e pontos de acesso deve ser preservada separadamente (inclusive Brugge/Bruges).
- DATA35–44: distinguir pares documentados, efetivamente utilizáveis, pesquisados e admitidos, de observações/candidatos e consultas. As métricas dependem do escopo congelado e da projeção real; ausência de linha em REC06 não prova lacuna. Preservar fontes, observações rejeitadas, manifestos, hashes e resultados de CI; não recalcular snapshots históricos com a matriz live.
- DATA37–43 e DATA50B1A: dados de feed e candidatos de roteamento não comprovam por si sós operação; hash declarado não equivale a hash recalculado. Metadados fornecidos pelo usuário e confirmados no payload têm proveniência distinta; não inventar retrospectivamente. Coordenadas não verificadas, alternativas e parâmetros originais exigem revisão. Mesmo feed ou serviço compartilhado não significa corroboração independente.
- DATA46B/50A/51A: cobertura desigual não prova inferioridade da cidade; triagem uniforme precede aprofundamento. Conservar cestas públicas, prioridades e denominadores separados de dados privados.
- DATA47C/E/48A: anúncio, qualificação, hipótese de comparação e cotação integral são distintos. Preservar evidência específica da janela e não generalizar 59 noites como preferência atual.
- DATA49A/B/51C2A: retorno contextual e composição indicativa não equivalem a passeio executável; comparar sentidos/estações/semânticas compatíveis. Decisão histórica do gate D2 e fontes de piloto devem permanecer rastreáveis.

Manifesto conserva os 48 documentos e registra notas individuais. Nenhum arquivo excluído, nenhuma pesquisa externa ou execução de testes; nenhuma política alterada. O primeiro lote inicialmente encontrou uma colisão de nome de arquivo entre auditoria e prompt DATA50A; a gravação foi abortada pela verificação de contagem. Reaplicação por caminho exato validou 48 registros distintos, 501 linhas, 20 colunas. Verificar dependências e contratos em revisão posterior. Gate A pendente.

## 11. Incremento 8 — triagem inicial de pesquisa e destinos concluída

Classificados os 84 caminhos restantes de research_destinations: 35 auditorias, 34 prompts e 15 relatórios de pesquisa (contagem por diretório). Todos foram examinados por trechos selecionados, não leitura semântica integral. Total desse domínio: 132/132, 1072893 bytes armazenados. Total geral: 332/501; restam 169 (119 UX, 13 arquitetura/governança, 37 transversais). Nenhuma proposta de exclusão ou alteração de fonte canônica.

Achados adicionais para o piloto e expansão:
- DATA52–64: manter proveniência de cada admissão (identidade da estação/serviço, direção, calendário e permissões, transferência, precisão), inclusive evidência rejeitada e candidatos. Preservar distinção entre hash do artefato e hash do feed declarado, amostra de roteador e corroboração externa. Não reconstruir dados brutos que o coletor não reteve. Mesma origem de feed não é independência. Não divulgar backups privados nem presumir disponibilidade permanente de artefatos.
- DATA56–63 e DATA61A: preservar namespaces e registros de captura; a política habitual de 11/12/2026 prevalece sobre decisões antigas sobre restrições temporárias. Conservar resultados antigos como snapshots, sem reescrever admissões. DATA64 avalia suficiência condicional, não cobertura total nem ranking pessoal.
- DATA24/DATA47D/50A: auditoria global offline, lacuna acionável no contexto do usuário e exploração sem exclusão por falta de evidência; distinguir cobertura, qualidade, adequação e comparabilidade. Denominadores históricos e cesta pública não equivalem a escopo privado.
- DATA26A/B/C/47E/48A: identidade, janela, moeda, unidade e encargos; anúncio, tarifa contextual, cenário hipotético, cotação integral e adoção são categorias distintas. Não transformar janelas históricas de 59 noites ou frequências editoriais em defaults atuais. Custo parcial não é custo total.
- DATA8 e curadoria regional: conciliação por ID, descoberta de candidato não inclusão automática, valor marginal em vez de volume, fontes originais independentes do Tripbase, direção e entrada em última milha, autoria/licença de mídia, tarifas por corredor sem dupla cobrança. Preservar percurso contínuo separado de viagem independente.
- ITA03/04/05: distribuir noites e despesas no produtor correto, invalidar hipóteses afetadas por alterações, separar snapshot editorial de associações/datas oficiais, identidade global de atividade, sem novo schema/planejador. Preferências de lua de mel não constituem invariantes genéricos do modelo.

As âncoras no manifesto são referências candidatas, não prova de vigência; verificar código, testes, consumidores e PRs ativos antes de consolidar. Nenhum acesso a plano privado, pesquisa externa, mudança de produção ou execução de testes. Gate A permanece pendente.

## 12. Incremento 9 — triagem inicial de UX concluída

Os 119 documentos do domínio UX receberam classificação individual no manifesto, 837010 bytes armazenados. Cinco documentos curtos (ux119, ux120, ux121, ux122, ux124_adversarial_review) foram lidos integralmente ou substancialmente; os outros 114 por trechos selecionados. Não equivale a leitura semântica integral. Os dois documentos ux_base_comparison já foram triados no incremento 6. Total geral: 451/501; restam 13 de arquitetura/governança e 37 transversais. Todos permanecem retidos.

### Linhas de conhecimento candidatas a consolidação

- **Autoridades e jornada:** UX502/60–65/119–122/130–131: wishlist registra intenção; TripPlan registra visitas, inclusive sem atração; período/data e grupo não são reserva. Navegação não linear Explorar/Planejar/Orçamento, ação explícita para incluir, alterar ou adotar, sem duplicar editores/roteadores. A etapa e o escopo contextual não podem ser perdidos em reruns. Verificar evolução em UX149 e ITA04/05.
- **Continuidade:** UX36/75/122 e UX65: GCS privado separado de login Google, Drive read-only e publicação GitHub; save confirmado somente após resposta remota, CAS/generation/fingerprint, erro/conflito preserva alterações, restore validado e confirmado, autosave opt-in. Revalidar implementação e consumidores antes de publicar contrato vigente.
- **Comparação e cobertura:** UX85/87/128/132/135–139/152: escolha manual e escopo único, comparabilidade e cobertura independentes; referência por sentido, modalidade, fonte, escopo e denominador; ausência não é zero. Filtros e detalhes não mudam motor, ranking ou plano. UX133A declara sua proposta histórica; não reconstruir layout antigo por ela. UX152 deve ser considerada na verificação de precedência.
- **Finanças:** UX141/142/145/147/150: distribuir apenas despesas reconciliadas, não reconstruir componentes sem evidência, evitar dupla cobrança de excursions ou taxas cobertas. Origem, cobertura, adoção, provisão e pendência são dimensões distintas. Revisão crítica UX150 prevalece sobre sua especificação inicial; conferir contratos reais no piloto financeiro, não executar outro redesign.
- **Apresentação e mídia:** CSS10/UX81/137A e QA visual: CSS escopado, componentes compartilhados, sem tema concorrente, conservar foco/teclado e contraste. UX501/53/54 e curadoria regional: autoria/licença/origem e fallback, não inferir URL de CDN ou usar imagem sem atribuição. Preservar arquivos de evidência e critérios por viewport.
- **QA e migração:** QA01/02A/02B, UX137A–F, UX138A–C e UX149 contêm baselines, capturas/artefatos, IDs de achados, correções, decisões de não alteração, exceções e resultados por HEAD. Não substituir por um resumo que perca provas. AppTest, CI, browser, produção autenticada e revisão humana são evidências diferentes; protótipo não captura. Contraste AA medido não certifica WCAG completa. UX125/128 e ux123 exigem migração comprovada e auditoria de consumidores antes de remoção, inclusive referências dinâmicas e links históricos.

A classificação atual indica candidatos a contratos e fontes, sem validar precedência exaustiva nem liberar exclusões. Nenhum código, dado ou tela modificado; nenhuma execução de testes ou QA nesta rodada. Gate A pendente; concluir 50 caminhos e verificações de dependências/gabarito antes de solicitar aprovação.

## 13. Incremento 10 — inventário inicial completo e verificação de integridade

Triagem dos 50 caminhos restantes (13 arquitetura/governança e 37 transversais): 11 documentos curtos integral/substancial, 39 por trechos selecionados. Total: **501/501**, dos quais 47 em leitura integral/substancial inicial e 454 em leitura de trechos. Nenhuma equivalência semântica definitiva declarada.

- AGENTS.md, README e INDEX_VIGENTE_HISTORICO são pontos de entrada a preservar; o código e a política explícita prevalecem sobre especificações antigas. AGENT_3_UX mistura contrato de rascunho com descrição de uma etapa anterior: verificar sucessores, não adotá-lo como instrução vigente isolada.
- ARCH10B, ARCH11 e ARCH13: equivalência de duração/fonte não basta para equivalência documental; projeções defensivas e compatibilidade do TripPlan; baseline de dados versionado separado da validação estrutural. ARCH14 é explicitamente histórico após remoção do cache, com benchmarks preservados. ARCH15E exige auditoria de alcance e finalidade antes de remoção.
- Guias históricos de publicação GitHub não são instruções para ativar persistência privada. Separar OAuth, Drive read-only, publicação explícita e GCS privado; preservar risco, CAS e consentimento. Não alterar credenciais nem acessar arquivos privados.
- Relatórios de 14–17/11, TRIP01, WENGEN_RIQUEWIHR e auditorias de mercado contêm observações únicas, hipóteses e resultados antigos. Não promover datas, tetos, número de bases, mínimo de imóveis ou exigência antiga de atrações a regra atual. O README do arquivo histórico e índices de auditoria conservam links e proveniência.

### Integridade mecânica

Reconsulta à árvore completa (não truncada) de `7dc86f52c1e95e75d19a85e1a585d49c6c5081e2`: 501 blobs Markdown e 501 linhas únicas do TSV com 20 colunas, 4.293.052 bytes, correspondência exata de caminho, SHA e tamanho de todos os registros; zero divergências. Conferência dos caminhos literais reconhecíveis nas âncoras candidatas: 18 ocorrências corrigidas/qualificadas (15 testes com prefixo tests/, uma referência BASE04C em docs/prompts/ e duas menções históricas a calendar_visit_model.py, ausente da árvore). Após correção, zero caminhos simples reconhecidos ausentes; as duas menções ao módulo histórico continuam explicitamente pendentes de identificação do sucessor. Não confundir existência de caminho com prova de consumidor, símbolo ou equivalência.

### Gate A — checklist residual

- [x] Universo Markdown congelado e manifesto individual inicial completo.
- [x] Classificação inicial e preservação de 139 retenções DOC01; cinco conjuntos documentais baseline registrados.
- [ ] Revisar conteúdo integral e unicidade dos candidatos relevantes, precedência e contratos efetivamente consumidos; mapear referências literais, dinâmicas, testes, scripts e PRs concorrentes. Code Search incompleto não libera remoção.
- [ ] Completar gabaritos F4/F5 e protocolo de avaliação com consultas de código/testes; medir paridade após piloto.
- [ ] Sincronizar com main, revisar diff exclusivo e CI no HEAD efetivo; registrar limitações.
- [ ] Apresentar parecer formal Gate A ao mantenedor e obter aprovação explícita antes de iniciar consolidação piloto.

Nenhum documento histórico removido ou alterado. Não se iniciou DOC02B, não houve execução de testes nem merge. A classificação recomenda retenção até verificação, não exclusão em massa.

## 14. Incremento 11 — dependências dirigidas e extensão do gabarito financeiro

Base fixa `7dc86f52c1e95e75d19a85e1a585d49c6c5081e2`. [Manifesto de varredura dirigida](doc02a_dependency_scan_2026_12.tsv): 36 arquivos únicos recuperados, SHA declarado pelo conector igual à árvore, 621762 bytes armazenados, 7 arquivos com candidatos de referências literais Markdown por basename e 8 com candidatos de acesso/padrão dinâmico. Escopo: dez Markdown de entrada/governança, dois módulos iniciais, oito produtores/persistência, ferramentas e testes selecionados e sete workflows. O método procura nomes terminados em .md, associa basenames a caminhos existentes (inclusive ambiguidades), e registra linhas com padrões de acesso e termos de documentação. Não resolve links relativos/URLs históricos, não comprova completude da resposta do conector, não detecta todas as construções de caminho nem comprova dependência ou ausência. Um primeiro lote excedeu limite de chamadas e não gravou resultado; três lotes de 12 foram persistidos sem falhas. Não confundir volume armazenado com contexto lido.

Achados: AGENTS, README, índice, archive/README e ARCH15E têm referências explícitas; preservar os pontos de entrada e revisar individualmente o destino/commit. app.py tem candidato literal e acesso a caminho. Teste DATA39 consome JSON em docs/audits; preservar todos esses artefatos. Padrões de relatório em workflows QA e run_test_shards são candidatos, não dependências Markdown confirmadas. Nos oito módulos financeiros/persistência, não surgiram candidatos pelo padrão utilizado; não autoriza remoção. Restam varredura integral de referências no universo versionado, resolução de links, consumidores dinâmicos e PRs concorrentes. A árvore contém 501 Markdown, 978 Python, 99 YAML, 228 JSON e outros formatos. Não declarar auditoria global concluída.

### Complemento do gabarito F4/F5 (inspeção estática da base fixa)

| ID | Regra verificável | Evidência de código e asserções existentes |
|---|---|---|
| F4.2 | Margem global e saldo nominal de passeios não são equivalentes: saldo max(0, provisão − gasto conhecido), excesso max(0, gasto − provisão), conversão EUR/CHF explícita; ausência de custo não é economia. | [finance_margin_metrics.py:14–35](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/finance_margin_metrics.py#L14-L35); tests/test_finance_margin_metrics.py: test_same_global_margin_different_excursion_balance, test_zero_spend_is_not_guaranteed_savings (nomes inspecionados). |
| F4.3 | Envelope exige escopo e ledger reconciliados; reserva geral entra uma vez, margem italiana remanescente max(0, margem − upside Itália). Faixa FIN04A substitui complemento histórico, não soma. Caução conhecida soma somente ao caixa; desconhecida mantém caixa com caução indefinido. Stress cambial separado, não aumento automático de reserva. | [financial_dashboard_model.py:351–504](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/financial_dashboard_model.py#L351-L504); [tests/test_fin09d_reserve.py:70–114](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/tests/test_fin09d_reserve.py#L70-L114), [129–175](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/tests/test_fin09d_reserve.py#L129-L175). |
| F4.4 | Revisão financeira é transitória, calcula antes/depois com produtor compartilhado e contexto atual, inclui identidade, plano, grupos, adotações, revisão de cotação, FX e outputs no token; confirmar revalida, rejeita obsolescência e aplica mutação uma vez. Rerun sem edição não recalcula, cancelar não altera plano. Não confundir compromisso com cotação/reserva. | [financial_comparison_model.py:101–177](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/financial_comparison_model.py#L101-L177); [tests/test_fin12b_review_flow.py:42–76](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/tests/test_fin12b_review_flow.py#L42-L76). |
| F5.1 | Itália substitui uma única rubrica histórica, com delta alternativa − referência; não somar a estimativa à rubrica preexistente. Cobertura parcial de Itália/temporada inibe margem na simulação; não confundir fallback histórico com evidência. Escopo de aeroporto explícito, sem duplicação. | [unified_budget.py:203–211](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/unified_budget.py#L203-L211), [unified_budget.py:255–429](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/unified_budget.py#L255-L429); [tests/test_fin03b_italy_budget.py:79–131](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/tests/test_fin03b_italy_budget.py#L79-L131). |
| F5.2 | Proposta italiana adotada exige distribuição coerente com dias − 1 noites, Roma e costa >=1 noite, Nápoles opcional, calendário compatível; proposta ausente, distribuição incompatível, conflito ou catálogo indisponível têm motivos distintos. Preço histórico/indicativo não confirma 2027. | [italy_financial_projection.py:331–400](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/italy_financial_projection.py#L331-L400). |
| F5.3 | EUR e CHF não são somados nominalmente: taxas positivas e valores finitos, BRL arredondado half-up; EUR equivalente serve a ranking, moeda original preservada. Ajuste finito pode ser negativo, despesa não. | [money_units.py](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/money_units.py); tests/test_finance_margin_metrics.py: test_above_allowance_and_chf, test_invalid_values (nomes inspecionados). |
| F5.4 | Grupo com estratégia indefinida não gera nova composição; independent, continuous, temporary_base têm topologias/ocorrências próprias. Sem data/ordem/ocupação demonstrada, manter pendências. Trechos direcionais e pernoite compartilhado uma vez; não replicar custo por destino. Ordem editorial independente não muda escopo. | [outing_financial_projection.py:361–564](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/outing_financial_projection.py#L361-L564); [tests/test_fin10b_group_financial.py:46–87](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/tests/test_fin10b_group_financial.py#L46-L87), [365–426](https://github.com/clevertondecker/europe-trip/blob/7dc86f52c1e95e75d19a85e1a585d49c6c5081e2/tests/test_fin10b_group_financial.py#L365-L426). |

Os pontos F1–F5 agora têm regras ancoradas no código para a primeira versão do gabarito. Inspeção de asserções não é execução de testes. Não declarar avaliação independente nem paridade pós-piloto; falta protocolo aplicado de contagem código/testes e resposta, revisão integral dos contratos e validação de consumidores. Uma consulta ao nome presumido tests/test_fin10_grouped_itinerary.py retornou 404; localizado o teste real tests/test_fin10b_group_financial.py. Gate A permanece pendente. Sem exclusões, alteração funcional, merge ou CI executada.

## 15. Incremento 12 — sincronização da branch e dependências executáveis confirmadas

A branch estava 20 commits atrás da main. A tentativa de clone local continua bloqueada por DNS. A alternativa via Git Data API funcionou usando o SHA do commit main como base da árvore, adicionando exclusivamente os quatro arquivos DOC02 (mesmos blobs do HEAD anterior). Árvore candidata 57ddadfe2dab78b1e60fd55c546e6eab866a5dcf comparada integralmente: todos os 1856 arquivos/blobs da main mantêm caminho, SHA e modo; quatro acréscimos DOC02 idênticos ao HEAD anterior, zero outros deltas. Commit de merge [b0ccdae](https://github.com/clevertondecker/europe-trip/commit/b0ccdae22271f2959563e100e79c4cec912e6792) tem pais e454deee13d54bb1f140b04e46f677a24ac9d4f4 e 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2. Ref atualizada sem force, com expected_sha do HEAD anterior. Compare posterior: behind=0, quatro arquivos DOC02 no diff; nenhuma mudança na main. A main permanece 7dc86f52c1e95e75d19a85e1a585d49c6c5081e2. Não equivale a merge do PR. TSVs são evidência documental não produtiva criada nesta fase; não foram modificados arquivos de código, workflows, dados ou testes.

### Concorrência atualizada

Além de #481 UX151, #367 REC12D4, #365 REC12D2 e #287 UX134, estão abertos #485 UX153 (dashboard financeiro, UI/testes/workflows), #486 BASE04D (avaliação de candidatas, produtores/consumidores/testes) e #487 BASE04E (prompt de pesquisa). Foram consultados os arquivos alterados de todos os sete; nenhum dos quatro caminhos DOC02 coincide com seus diffs. Sobreposição semântica é real: UX153 altera apresentação de reservas/ledger; BASE04D/E altera comparabilidade, estados de candidatas e futuras evidências. Não usar mudanças não integradas como contrato vigente; revisar main e consumidores antes de cada gate/piloto. Não fechar PRs concorrentes automaticamente.

### Varredura dirigida ampliada

59 arquivos únicos (23 adicionais), 8 fontes com candidatos literais Markdown e 19 com candidatos dinâmicos/de acesso; 1.008.177 bytes armazenados. Os 23 adicionais têm tamanho UTF-8 da resposta idêntico ao tamanho da árvore, além de SHA declarado correspondente. Método continua parcial; não inferir inexistência de dependência em arquivos não inspecionados. O nome presumido tests/test_fin11b_major_expenses.py não existe na árvore, por isso não contou no lote; o teste real tests/test_fin11b_duration_audit.py foi identificado, mas ainda não varrido.

**Bloqueio comprovado de remoção/edição/renomeação:** tools/base04c_finance_inventory.py:load_triage (L50–75) lê FIN14_HOUSING_PERIPHERY_RESEARCH.md por caminho e confere Git blob SHA, inclusive linhas 1105–1120; housing_lead_manifest (L326–365) valida whitelist de três nomes e lê bytes, hash e linha de evidência para 10 registros. Os manifestos JSON base04c_fin14_housing_triage_2026_12.json e base04c_housing_leads_manifest_2026_12.json confirmam os quatro alvos; tests/test_base04c_finance_inventory.py testa load_triage, escopo e rejeição do manifesto incompatível. Não basta equivalência textual: preservar caminho, bytes e numeração das linhas.

| Documento | SHA verificado na árvore |
|---|---|
| docs/audits/BASE04C_DECISION_MATRIX_ROUND10.md | 3d428007264dabe60581627625dc565b2091d303 |
| docs/audits/BASE04C_HOUSING_CONTRACT_ROUND5.md | 90338c99ad895ed91d555dd2b156824e47c98537 |
| docs/audits/BASE04C_HOUSING_RECHECK_ROUND9.md | 3a755094873b1c423b24f4b0cec732cb76803217 |
| docs/audits/FIN14_HOUSING_PERIPHERY_RESEARCH.md | 57a0136244e47152b39e0f01c727c1447a368999 |

Manifesto individual atualizado com bloqueio explícito nos quatro documentos. Não propor remoção nem modificar o texto durante piloto, inclusive correção de formatação. Qualquer mudança futura exige migração separada de consumidores e dados, revisão e aprovação. Outros consumidores localizados: tools/historical_catalog_snapshot.py usa JSONs históricos em docs/audits/2026-11-17-rail-attraction-gaps/inputs; BASE04A e DATA63 replays leem manifestos JSON em docs/audits. Não remover diretórios de evidência em massa.

CI: run 49811635530 do HEAD pré-sincronização estava em execução; run 49812128131 do HEAD efc715c estava pendente na consulta. Não declarar verde nem atribuir resultado ao novo HEAD. Gate A continua aberto. A varredura completa via git grep/AST/links necessita ambiente com checkout; não criar workflow de auditoria nem alterar arquivos não documentais nesta branch sem aprovação separada. Alternativa proposta: execução isolada de auditoria read-only em runner autorizado, com saída versionada exclusivamente documental, sem alterar main nem fluxo de CI produtivo. Nenhuma exclusão, alteração funcional ou merge do PR.

## 16. Incremento 13 — varredura global isolada e atualização BASE04D

Main avançou para f80f8fe0a9416276094ed84ce5eb1b83bc3ea9cc, merge BASE04D (#486): 13 caminhos alterados, dois Markdown novos, nenhum dos 501 anteriores alterado/removido. Inventário agora 503/503, 4.308.097 bytes; 49 leituras integrais/substanciais iniciais e 454 por trechos. Os dois novos registros distinguem avaliação/comparação de candidata de recomendação, cenário e adoção. Projeção de avaliação 39×68, overlay REC06 revisado e paridade das 34; preservar evidência de QA/benchmark e limitações.

Com autorização de continuidade, criada branch auxiliar doc02a-audit-runner-20261216, commit [5c69c2b](https://github.com/clevertondecker/europe-trip/commit/5c69c2b72f07d1b7357426cc3a59cdb556949966), workflow exclusivo de push nessa branch, permissões contents:read, checkout sem credencial persistida, leitura de blobs via Git, sem imports do app, sem secrets, sem alterações de main ou workflow produtivo. Clone local continua indisponível por DNS. [Execução 49812730881](https://github.com/clevertondecker/europe-trip/actions/runs/49812730881), job 153473782794, sucesso; artifact 17007188471 (155723 bytes, retenção configurada 30 dias). O código do scanner está na branch auxiliar, não no diff DOC02.

| Métrica | Base congelada 7dc86f5 | Main f80f8fe |
|---|---:|---:|
| Blobs rastreados | 1856 | 1862 |
| Markdown | 501 | 503 |
| Textuais varridos com Git SHA recalculado | 1820 | 1826 |
| Excluídos por extensão não textual (imagens) | 36 | 36 |
| Bytes textuais varridos | 26598072 | 26645816 |
| Referências candidatas distintas | 267 | 267 |
| Referências candidatas não Markdown | 61 | 61 |
| Alvos não Markdown candidatos | 21 | 21 |
| Padrões dinâmicos candidatos | 215 | 215 |
| Links Markdown relativos resolvidos pelo padrão | 69 | 69 |
| Links relativos não resolvidos pelo padrão | 0 | 0 |
| URLs GitHub próprias a revisar por ref | 35 | 35 |

Método: árvore completa git ls-tree, tamanho e Git SHA-1 recalculado por blob textual, associação de basename/caminho, regex de links e de chamadas de I/O em contexto documental. Não equivale a análise AST completa ou cobertura de referências externas/links complexos. Padrão literal contém falsos positivos por basename; ausência de hit não autoriza remoção. Os TSV completos de cobertura, links, referências e candidatos dinâmicos foram gerados no artifact; resumo e referências não Markdown recuperados dos logs. A inspeção individual dos 215 candidatos dinâmicos e 35 URLs por ref permanece pendente, assim como revisão dos 267 candidatos e vínculos entre documentos. Não afirmar que artifact ZIP foi materializado nesta sessão.

### Referências não Markdown — resolução dirigida dos 61 candidatos

[Manifesto versionado](doc02a_global_non_markdown_references_2026_12.tsv): 7 falsos positivos por basename; 54 ocorrências restantes, 19 alvos. 15 ocorrências hash/linha BASE04C; 4 contratos de geração/reprodução; 1 link UI, 1 gatilho de workflow, 1 entrada editor, 32 referências de proveniência (estas não são prova de leitura executável). Adicionados dois bloqueios de bytes/caminho: docs/audits/data24_research_coverage.md (tools/data24_research_coverage.py:17 e tests/test_data24_audit_report.py:98–100, reprodução exata) e docs/audits/2026-11-17-rail-attraction-gaps/README.md (scripts/audit_rail_and_attraction_gaps.py:261, tests/test_rail_audit_reproducibility.py:29–37,59–81, comparação bytes). Total de seis documentos explicitamente bloqueados. README raiz é entrada Codespaces; RELATORIO_PRIMEIRA_COMPARACAO_REAL.md é link de app.py:1158; UX135C_MEASURED_PERFORMANCE.md é path trigger em workflow. Não remover/mover sem migração aprovada. DATA52 e TRIP01 preservam proveniência; leitura de JSON não implica leitura de Markdown.

O primeiro parser de logs falhou antes de gravar; corrigido para extrair marcadores por comprimento exato e conferida contagem 61. A CI geral do HEAD anterior df49372 estava em andamento na consulta (49812398529); sucesso da auditoria isolada não é sucesso da CI do PR. Gate A continua pendente de revisão de candidatos dinâmicos, links, evidência semântica e parecer formal. Nenhuma exclusão, mudança funcional ou merge.

## 17. Incremento 14 — contexto dinâmico, links históricos e sincronização UX153

A main avançou para 7b93841731848e9858ed09272e17e9cfcea505a0 (integração UX153). Dois Markdown novos, nenhum dos 503 anteriores mudou de SHA/tamanho; inventário 505/505, 4.340.648 bytes. Os novos registros UX153 preservam diagnóstico e evidências visuais por HEAD, recomendação indicativa sem caução distinta do subtotal, depósito/caixa do mesmo envelope, reserva/margem italiana distintas, cálculo único após FIN04A e precedência da revisão da seção 9. Não inferir sucesso atual de um relatório de baseline. Sincronização via merge [7d15c8b](https://github.com/clevertondecker/europe-trip/commit/7d15c8b297b3112c6c98aa7d6a47d4752cb4e8f2), árvore conferida contra todos os 1868 blobs de main, sem mudança de caminho/SHA/modo, seis arquivos exclusivos DOC02; atualização sem force, behind=0 na consulta.

### Segunda execução global

Branch auxiliar, [commit 62895ca](https://github.com/clevertondecker/europe-trip/commit/62895cad37c60baebb27f2678d77b60e602e3021), [run 49813602975](https://github.com/clevertondecker/europe-trip/actions/runs/49813602975) sucesso. Artifact 17007508874, 97806 bytes, SHA256 local 2ecd4a1b2abbbc2275b36bc52b4d256f787ddee0640f84e151a8b6a92888f713. ZIP efetivamente materializado e aberto nesta sessão; sete TSV/JSON do snapshot 7b938417. Também materializado artifact anterior 17007188471, com dez TSV/JSON dos dois snapshots iniciais. Scanner continua read-only, isolado e não integra diff produtivo.

- 1868 blobs, 505 Markdown, 1832 textuais varridos, 36 imagens excluídas, 26.712.003 bytes textuais, 268 referências candidatas (61 não Markdown, sem crescimento), 215 candidatos dinâmicos em 104 arquivos.
- 69 links relativos existentes pelo padrão, zero relativos não resolvidos. Todos os 35 URLs GitHub próprios detectados foram verificados por git rev-parse e cat-file no commit indicado: 35/35 caminhos existentes, nenhum ref/path não resolvido, nenhum fragmento nos resultados. São permalinks históricos, inclusive arquivos retirados pela DOC01; manter recuperação no commit original. Não equivale a verificação de todos os links externos, âncoras HTML ou formatos não detectados pelo regex.
- Leitura contextual dos 215 candidatos, classificação ordinal reproduzível no [manifesto](doc02a_global_dynamic_review_2026_12.tsv), com referência a arquivo 7b938417-dynamic-context.tsv no ZIP e índice 1-based após cabeçalho. Seis candidatos correspondem a contratos Markdown já identificados (DATA24, README de auditoria ferroviária, BASE04C), sete a relatórios de saída/temporários, 175 a outros arquivos/dados/configuração, 25 a estado/memória/testes/árvore UI ou revisão Git, um a acesso de manifesto JSON e um a captura bruta com hash. Este último foi rastreado ao manifesto DATA43B: data42_pilot_baden_baden_11_raw.json e data42_pilot_baden_baden_11_explicit_raw.json, ambos JSON. Não ampliar bloqueio Markdown sem evidência. Preservar diretórios e dados de pesquisa; nenhum desses resultados libera exclusões por ausência de referência.
- Os 61 candidatos não Markdown continuam com classificação do incremento 13; a contagem é estável, não prova por si só identidade de cada aresta. Restam conferir o delta exato de arestas e atualizar os caminhos/linhas que mudaram, resolver referências Markdown cruzadas (268 candidatos totais, incluindo 61 não Markdown) e revisar PRs concorrentes/consumidores externos. Não declarar completude semântica global.

### Estado dos gates

CI do merge 7d15c8b: [{"id":49814023982,"status":"in_progress","conclusion":null}] na consulta; o commit deste relatório produz novo HEAD. Gate A ainda depende de revisão integral das regras relevantes, protocolo de avaliação de contexto e parecer formal. Não iniciar DOC02B sem aceite explícito. Nenhuma exclusão, mudança funcional, workflow produtivo alterado ou merge do PR.

## 18. Incremento 15 — referências cruzadas, contrato UX153 e protocolo comparativo

Base funcional permanece 7b93841731848e9858ed09272e17e9cfcea505a0, branch sincronizada. ZIP 17007508874 recuperado e aberto, SHA256 2ecd4a1b2abbbc2275b36bc52b4d256f787ddee0640f84e151a8b6a92888f713 confirmado. Comparação das arestas exatas (source,line,target,kind) contra artifact anterior 17007188471/f80f8fe0: zero remoções, única adição docs/prompts/UX153_BUDGET_REAL_COST_DASHBOARD.md:58 → AGENTS.md. As 61 arestas não Markdown são idênticas; classificação anterior continua aplicável.

### Referências entre documentos

[Classificação reproduzível por ordinal](doc02a_global_markdown_crossrefs_2026_12.tsv) sobre as 268 linhas do arquivo 7b938417-references.tsv (207 originadas de Markdown):
- 69 correspondem a links relativos resolvidos; 13 a permalinks históricos cujo alvo também existe na árvore atual (subconjunto dos 35 URLs verificadas).
- 14 falsos positivos por basename ou substring, incluindo README homônimos e FIN13 (prompt vs auditoria). Inspeção de 11 linhas de origem com ambiguidades; distinguir auditoria FIN11C com resultados de replay do prompt de implementação.
- 111 menções documentais candidatas restantes, mantidas conservadoramente; não significam 111 dependências executáveis ou contratos vigentes. A classificação por tipo de aresta não substitui leitura semântica integral de cada menção.
- 101 alvos de links/menções atuais receberam anotação no manifesto, preservando bloqueios mais fortes. Não alterar links históricos para main; não remover/mover alvo corrente sem migração aprovada. Alguns links incluem fragmentos; verificação de existência de arquivo não valida todas as âncoras. Não há verificação completa de fontes externas.

### Contrato UX153 — extensão do gabarito F4

Verificados os SHAs dos 16 produtores do gabarito (orçamento oficial, route_budget_model, financial_dashboard_model, moradia, cotação/adoção, TripPlan, períodos, unified_budget, Itália, passeios, moeda, margem e revisão financeira): todos idênticos entre 7dc86f5 e a main atual. Não recalcular regra por mudança de interface. Adicionar F4.5: render_planning_reserve calcula um envelope único, depois da validação FIN04A, apresenta recommended_brl indicativo sem caução, deposit_brl e cash_with_known_deposit_brl do mesmo envelope. Subtotal permanece distinto. Caução do relatório divergente fica identificada; None não vira zero; envelope indisponível não inventa recomendação nem caixa. [financial_dashboard_ui.py:272–327](https://github.com/clevertondecker/europe-trip/blob/7b93841731848e9858ed09272e17e9cfcea505a0/financial_dashboard_ui.py#L272-L327), [route_budget_ui.py:215–259](https://github.com/clevertondecker/europe-trip/blob/7b93841731848e9858ed09272e17e9cfcea505a0/route_budget_ui.py#L215-L259), [route_budget_ui.py:539–543](https://github.com/clevertondecker/europe-trip/blob/7b93841731848e9858ed09272e17e9cfcea505a0/route_budget_ui.py#L539-L543), [tests/test_ux153_promoted_reserve.py](https://github.com/clevertondecker/europe-trip/blob/7b93841731848e9858ed09272e17e9cfcea505a0/tests/test_ux153_promoted_reserve.py). Asserções lidas, não executadas aqui. Rótulo subtotal sem reserva geral pode ainda conter margem italiana; manter avisos de cobertura e ausência de meta oficial.

### Protocolo de avaliação congelado — revisão 2

[Manifesto de entradas](doc02a_finance_context_baseline_2026_12.tsv) fixa os 56 acessos de arquivo selecionados por tarefa, tipo, SHA de blob e tamanho inteiro na mesma base funcional 7b93841731848e9858ed09272e17e9cfcea505a0. F4 atualizado com UX153 prompt e auditoria de baseline (dois documentos, 32551 bytes). Repetição entre tarefas é intencional; não é número de arquivos únicos. Medição de tamanho integral selecionado, não contexto efetivamente aberto/consumido nem avaliação independente. Proxy por arquivo ceil(bytes/4), diferente do arredondamento agregado anterior.

| Tarefa | Docs (n/bytes) | Código (n/bytes) | Testes (n/bytes) |
|---|---:|---:|---:|
| F1 | 5 / 46383 | 3 / 74541 | 3 / 32655 |
| F2 | 5 / 56169 | 3 / 105426 | 3 / 41158 |
| F3 | 3 / 37254 | 4 / 114193 | 1 / 5388 |
| F4 | 6 / 72486 | 5 / 126817 | 4 / 34068 |
| F5 | 5 / 65443 | 4 / 104367 | 2 / 52572 |
| Total | 24 / 277735 | 19 / 525344 | 13 / 165841 |

Proxy documental 69441; código 131341; testes 41466. Não comparar essa medida integral com bytes de trechos pós-piloto. Para comparação de tamanho integral usar mesma unidade e mesmos arquivos de código/teste quando necessários; medir também a recuperação real em exercício separado. Tarefas e gabarito congelados conforme seções 4, 7, 14 e F4.5: 20 itens (F1 3, F2 4, F3 4, F4 5, F5 4). Perguntas fixas:
1. F1: Explique a diferença entre orçamento oficial histórico, subtotal fundamentado e envelope quando há custo de passeio desconhecido, provisão e excesso.
2. F2: Como usar referência mensal de aluguel, janela, encargos, caução e faixa com amostra pequena, e como uma cotação privada compatível é adotada ou invalidada?
3. F3: Quais limites e regras de calendário determinam noites, dias de consumo, férias/setup, dias remotos e fins de semana, substituição de supermercado e alterações de duração?
4. F4: Como distinguir margem, provisão, reserva, recomendação indicativa, caução e caixa, stress FX e confirmação de alterações, incluindo estado indisponível da UX153?
5. F5: Como substituir a rubrica Itália sem duplicar custos, validar distribuição/noites, converter EUR/CHF e calcular passeios agrupados com custos compartilhados e pendências?

Replay manual controlado ou avaliador com contexto fresco, mesma versão/modelo/configuração se possível; começar pelo índice e abrir somente fontes necessárias. Registrar por acesso caminho, trecho/linhas, SHA, bytes UTF-8 retornados, tipo (docs/código/teste), consultas malsucedidas e justificativa, tempo de localização quando mensurável. Não incluir o gabarito, manifestos DOC02 ou a resposta anterior no contexto do agente avaliado. Após consolidar, repetir perguntas, ordem, orçamento de contexto e critérios, sem mudar produtores. Gabarito consultado apenas pelo revisor. Por item: 1 ponto se regra completa, correta e rastreável; 0 se omitida, incompleta, contraditória ou sem evidência válida. Registrar contradições e referências inválidas separadamente; qualquer contradição material bloqueia Gate B. Não aceitar redução de contexto que reduza exatidão/cobertura ou elimine conhecimento único. Não prometer percentual de ganho. A primeira seleção integral é um limite controlado de consulta, não substitui o registro da recuperação real pré-piloto; executar o replay pré antes de editar fontes canônicas. Não afirmar que já há pontuação de 20/20 ou economia comprovada.

### Parecer preparatório Gate A

Inventário e auditoria mecânica completos dentro do escopo detectável; principais conflitos e plano de piloto identificados; 139 retenções DOC01 continuam protegidas, seis arquivos exigem caminho/bytes exatos, 101 alvos documentais anotados. Concorrência reconsultada: #487 (11 paths), #481 (4), #367 (1), #365 (1), #287 (5), zero interseções com oito arquivos DOC02; impacto semântico possível em logística, planejamento/UX e persistência. CI de ec560e3: [{"id":49814128643,"status":"completed","conclusion":"cancelled"}]; CI de 4b0b8c7: [{"id":49814897990,"status":"in_progress","conclusion":null}], na consulta. Novo HEAD após este relatório, não declarar CI final verde.

Recomendação técnica: restringir aprovação futura ao piloto financeiro reversível, sem remoções. Não exigir paridade semântica integral dos 505 documentos de todos os domínios antes do piloto, pois a proposta a reserva para DOC02B/C/D e aprovação individual E; a triagem inicial não é revisão de descarte. Antes de pedir aceite final A, concluir replay pré controlado, revisar o manifesto de conflitos/itens de alto risco e confirmar CI. Em B, leitura integral dos prompts FIN e fontes relevantes, confronto dos consumidores, paridade regra a regra e comparação pós; somente depois aprovação B. Nenhuma exclusão, edição funcional ou merge.

## 19. Incremento 16 — verificação manual dirigida pré-piloto

Base funcional fixa 7b93841731848e9858ed09272e17e9cfcea505a0. Reabertos o índice vigente e trechos dos produtores e testes das cinco perguntas F1–F5; SHAs declarados conferidos com o manifesto da seção 18. O índice oferece módulos gerais, mas não encaminhamento específico por regra (caução, saldo de provisão, janela, adoção e reserva). A lacuna é de navegação e autoridade, não evidência de ausência de implementação.

### Resultado qualitativo por tarefa

- F1: referência histórica conserva duração, provisão e acrescenta somente excesso conhecido; projeção do roteiro retira a rubrica antiga antes da recomposição e mantém pendências; envelope reconciliado distingue despesas, provisão residual e reserva. Referência histórica fora da França não é orçamento local confirmado.
- F2: mensalidade explícita ou noites/30 como hipótese, janela e casal compatíveis; fallback de mês pago exige 28–30 noites e saída 1–3 dias antes do fim do mês contratual, não é adoção nem alteração do plano. Asserções FIN13/15B preservam limites observados, estresse de substituição, encargos por imóvel e caução desconhecida distinta de zero. Adoções mantêm BRL revisado, invalidam escopo/fonte incompatível e cotação privada ausente/revogada não fornece preço.
- F3: limites inteiros 45–75 total, 8–15 Itália, 20–30 férias e 1–5 setup, férias estritamente maiores que Itália + setup; janela europeia começa na partida + Itália e termina na partida + total − 1. Checkout conta para consumo; setup integra férias; fins de semana remotos são sábado/domingo. Frequência é hipótese de consumo, não preço; substituição somente dos ingredientes de refeições, mantendo recorrentes e higiene; asserções verificam cobertura parcial. Preview recusa visitas fora das etapas e preserva plano até confirmação.
- F4: saldo nominal de passeios não é margem global; conversão explícita; envelope acrescenta reserva geral uma vez e absorve upside italiano com margem existente, faixa FIN04A substitui complemento, caução conhecida entra no caixa e desconhecida não vira zero. Stress parcial apenas de despesas automáticas reconciliadas. Revisão transitória usa mesmo produtor, inclui plano, grupos, identidade, adoções, revisões de cotação, FX e resultados no token; valida token antes de gravar. UX153 usa o envelope único, recomendação indicativa sem caução; não inventa recomendação ou caixa quando indisponível. Confirmação única/cancelamento e todos os consumidores ainda requerem revisão específica.
- F5: rubrica Itália única, substituição pelo delta; cobertura incompleta torna margem indisponível. Proposta exige dias−1 noites, Roma e costa positivas, Nápoles opcional, calendário e catálogo compatíveis; motivo específico de lacuna, sem confirmação de 2027. EUR e CHF distintos, taxa positiva e BRL half-up; ajustes finitos podem ser negativos. Grupo indefinido não gera topologia; demais estratégias produzem ocorrências direcionais, datas/ordem/ocupação incompatíveis mantêm pendências. Revisão específica do escopo aeroporto e da distribuição de custos compartilhados no consumidor ainda necessária.

### Registro de acessos dirigidos

Abaixo, subconjunto auditável das consultas bem-sucedidas, com intervalos solicitados e tamanho UTF-8 da resposta (não tamanho do blob; o conector pode retirar a quebra final). Todos os caminhos referem-se à base acima; SHA de cada arquivo disponível no manifesto da seção 18. A leitura do índice é compartilhada. F4 reutiliza o trecho de envelope em F1. Não se atribui este custo compartilhado separadamente por tarefa. Foram feitas consultas repetidas e outras leituras de preparação/gabarito não contabilizadas; uma tentativa de medir via TextEncoder falhou antes de emitir o registro; a medição abaixo usa encodeURIComponent para bytes UTF-8. Alguns resultados de lote foram truncados na apresentação e trechos relevantes reabertos. Portanto os valores NÃO são contexto total, replay independente, limite superior ou métrica comparável de ganho. Não são pontuação 20/20.

| Tarefa | Tipo | Arquivo | Linhas solicitadas | Bytes retornados |
|---|---|---|---|---:|
| F1 | documentation | `docs/INDEX_VIGENTE_HISTORICO.md` | 1–400 | 13807 |
| F1 | code | `official_budget_model.py` | 1–220 | 6828 |
| F1 | code | `route_budget_model.py` | 275–310 | 2374 |
| F1 | code | `route_budget_model.py` | 311–365 | 3100 |
| F1 | code | `financial_dashboard_model.py` | 351–504 | 10683 |
| F2 | code | `housing_finance_model.py` | 420–455 | 2015 |
| F2 | code | `housing_finance_model.py` | 745–805 | 3142 |
| F2 | test | `tests/test_fin13_housing_range.py` | 1–200 | 12038 |
| F2 | test | `tests/test_fin15b_housing_method.py` | 109–147 | 2728 |
| F2 | code | `financial_adoption_model.py` | 190–250 | 3719 |
| F2 | code | `financial_adoption_model.py` | 390–480 | 4691 |
| F3 | code | `trip_plan_model.py` | 18–75 | 3615 |
| F3 | code | `rec08_economic_comparison_model.py` | 22–36 | 713 |
| F3 | code | `stay_financial_projection.py` | 20–62 | 2225 |
| F3 | code | `stay_financial_projection.py` | 390–427 | 1782 |
| F3 | code | `planning_workflow_model.py` | 43–78 | 2122 |
| F3 | test | `tests/test_fin09a_food_periods.py` | 1–125 | 5387 |
| F4 | code | `financial_dashboard_model.py` | 265–315 | 2213 |
| F4 | code | `finance_margin_metrics.py` | 14–45 | 1737 |
| F4 | code | `financial_comparison_model.py` | 101–177 | 4666 |
| F4 | code | `financial_dashboard_ui.py` | 272–327 | 3744 |
| F4 | code | `route_budget_ui.py` | 539–543 | 246 |
| F5 | code | `unified_budget.py` | 203–211 | 500 |
| F5 | code | `unified_budget.py` | 255–429 | 11931 |
| F5 | code | `italy_financial_projection.py` | 331–400 | 4456 |
| F5 | code | `money_units.py` | 1–80 | 1773 |
| F5 | code | `outing_financial_projection.py` | 361–564 | 11932 |

27 acessos registrados; 124167 bytes somados (subconjunto), por tarefa F1=36792, F2=28333, F3=15844, F4=12606, F5=30592. Não comparar com os 277735 bytes documentais integrais da seção 18, pois aqui predominam trechos de código/teste e há compartilhamento. Nenhuma economia demonstrada.

### Parecer provisório

As cinco tarefas têm verificação qualitativa dirigida, não um replay pré com contexto fresco: o mesmo avaliador teve acesso ao gabarito e às seleções anteriores. Não atribuir escore de exatidão independente. Para concluir Gate A, executar ou formalizar avaliação manual controlada com registro completo de acessos, pontuação e omissões, fechar lacunas assinaladas acima, revisar concorrência e CI do HEAD final. Manter proteção integral dos seis arquivos de conteúdo exato e dos demais documentos originais. Não iniciar consolidação antes do aceite do mantenedor. Nenhuma exclusão, alteração funcional ou merge neste incremento.

## 20. Incremento 17 — revisão de lacunas e parecer técnico condicionado do Gate A

Base funcional 7b93841731848e9858ed09272e17e9cfcea505a0. O HEAD anterior 0ce475940ffc4852953f8bfa4fdd6fe2a9559451 passou na [CI 49816449728](https://github.com/clevertondecker/europe-trip/actions/runs/49816449728): validate, checks e quatro shards, todos success. Compare main...branch: behind=0, oito adições documentais, zero exclusões e zero alterações de arquivos originais. O novo commit requer sua própria CI. PRs concorrentes #487, #481, #367, #365 e #287 continuam abertos; não editar suas especificações. A última comparação individual de paths registrada na seção 18 não é prova de ausência de alterações nesses PRs depois daquele snapshot.

### Lacunas da seção 19

- F1.2 / F5.4: route_budget_model.py L384–480 confirma alocação cumulativa por centavo, subtotal do grupo = parcelas próprias + compartilhadas, reconciliação global e seleção indisponível sem subtotal; meta somente após cálculo. Teste tests/test_fin10b_group_financial.py L46–87 demonstra nas asserções pernoite único com group_id sem destination_id, UI do compartilhado, total do grupo e rejeição de divergência de um centavo. Não replicar custo por membro. Leitura estática; CI anterior executou a suíte, mas não foi recuperado o log individual de cada teste.
- F4.4: tests/test_fin12b_review_flow.py L42–76 confirma asserções de preparo sem mutação, três reruns sem recomputação, cancelar sem alterar plano, confirmação com recálculo e _commit uma vez, reuso do token rejeitado. Consumidor correto itinerary_financial_review_ui.py (L236,242,278–305); consulta ao nome presumido financial_review_ui.py retornou 404. Revisão é distinta de compromisso/reserva efetiva.
- F4.5: tests/test_ux153_promoted_reserve.py L15–60 verifica asserções de um cálculo por render, caução 5000/2000/0/None, diferença para caução do roteiro e indisponibilidade sem métrica/caixa fictício. financial_dashboard_ui.py L272–327 preserva o subtotal e alerta que pode incluir margem italiana.
- F5.1: italy_financial_projection.py L445–480,566–588 deixa aeroporto sem atribuição automática; estação de Nápoles é hipótese terrestre distinta, conexão à França e última milha pendentes. tests/test_fin03b_italy_budget.py L60–92 exige alocação explícita de aeroporto no FIN03B, exclui parcela atribuída ao aéreo e rejeita item não aeroportuário.
- F2.4: quote_research_model.py L333–365 exige leitura privada autoritativa pelo chamador, ID e binding_revision atuais e ocorrência compatível; normalização de hospedagem exige cidade, datas, dois viajantes e unidade adequada. Não confundir adoção de hipótese de aluguel com ponteiro de cotação privada vinculada a uma ocorrência de passeio.

### Pontuação diagnóstica conservadora da resposta original

Aplicar o critério binário congelado à resposta qualitativa da seção 19 (não ao gabarito, nem à resposta corrigida após consultar as lacunas). Pontos exigem todos os elementos explícitos. Regra implícita, resposta parcial ou evidência insuficiente recebe zero. Avaliador já conhecia o gabarito; não é teste cego, não é avaliação independente e não mede a capacidade geral de um agente. Esta pontuação registra omissões do resumo existente, não erros comprovados do produto.

| Item | Pontos | Motivo |
|---|---:|---|
| F1.1 | 1 | Duração, provisão e excesso conhecido; pendências. |
| F1.2 | 0 | Não explicita meta independente nem indisponibilidade sem subtotal. |
| F1.3 | 0 | Não explicita fórmula residual e retirada da margem italiana antes de recompor. |
| F2.1 | 1 | Unidade mensal, janela e casal. |
| F2.2 | 1 | Limites do mês pago e não alteração do plano. |
| F2.3 | 0 | Não explicita que menor aluguel pode resultar em maior despesa total, nem ausência de probabilidade. |
| F2.4 | 1 | BRL revisado, escopo/fonte, cotação ausente/revogada. |
| F3.1 | 1 | Limites, inteiros e férias estritamente maiores. |
| F3.2 | 0 | Não enuncia explicitamente noites = dias de temporada menos um. |
| F3.3 | 1 | Frequência, substituição parcial, recorrentes e cobertura. |
| F3.4 | 1 | Bloqueio de atribuições fora da etapa, preservação até confirmação. |
| F4.1 | 0 | Não enumera exclusões de stress (manual/adotado, BRL, reservas, conciliação, desconhecido). |
| F4.2 | 0 | Fórmulas do saldo e excesso e ressalva de economia não explicitadas. |
| F4.3 | 0 | Fórmula da margem italiana remanescente e validação de escopo incompletas. |
| F4.4 | 0 | Cancelamento, rerun e confirmação única ainda pendentes na resposta original. |
| F4.5 | 0 | Não distingue explicitamente caução do roteiro divergente da caução do envelope. |
| F5.1 | 0 | Escopo aeroportuário não confirmado na resposta original. |
| F5.2 | 1 | Distribuição, calendário, motivos de lacuna e validade. |
| F5.3 | 0 | Não explicita EUR equivalente somente para ranking. |
| F5.4 | 0 | Não explicita alocação compartilhada única e invariância à ordem editorial. |

Total diagnóstico: 7/20 (F1 1/3, F2 3/4, F3 2/4, F4 0/5, F5 1/4). Não converter em indicador de precisão do aplicativo. Nenhuma contradição material identificada na resposta resumida; 13 itens incompletos pelo critério estrito. O complemento acima esclarece lacunas específicas, mas não pontuar novamente a resposta pré usando conhecimento adquirido posteriormente.

### Parecer técnico — recomendação limitada, não aprovação

Inventário, auditoria de dependências e diagnóstico de risco são suficientes para delimitar um piloto reversível, sem descarte. Prioridade de revisão no piloto: (1) autoridade histórico/ledger/envelope e reconciliação; (2) cobertura de moradia/encargos/caução e escopo de adoções privadas; (3) janela de consumo versus noites; (4) reserva, margem, FX e confirmação transacional; (5) Itália e ocorrências compartilhadas. Não transformar teto, preço, calendário ou hipótese de novembro em regra geral. Seis arquivos protegidos por caminho/bytes/linhas permanecem intocados; demais evidências e 139 retenções DOC01 também permanecem. Não ampliar escopo para alteração funcional ou limpeza antes de equivalência.

A CI anterior está verde e as lacunas específicas de código/testes identificadas na seção 19 foram revisadas. Ainda não há replay com registro integral de consultas e contexto fresco: os 27 acessos são subconjunto, a pontuação acima é diagnóstico retrospectivo. O protocolo permite avaliação manual reproduzível quando avaliação independente indisponível, mas exige contagem completa. Recomendação: fechar uma rodada manual controlada de seleção fixa, com todos os acessos registrados por tarefa, ou obter aceite explícito do mantenedor para reformular o protocolo; não usar o 7/20 como benchmark de ganho de tokens. Gate A permanece aberto até isso, CI do novo HEAD e aceite explícito. Não iniciar DOC02B, alterar fontes canônicas, remover documentos nem mergear neste incremento.

## 21. Incremento 18 — baseline de recuperação controlada (seleção dirigida)

Execução separada de quatro lotes de consultas GitHub por intervalos, sempre sobre 7b93841731848e9858ed09272e17e9cfcea505a0. Cada tarefa começa com o índice, depois referências documentais históricas selecionadas e trechos dos produtores/testes identificados nas revisões anteriores. Todos os 48 acessos deste ensaio retornaram sucesso; nenhuma tentativa malsucedida no ensaio delimitado (o 404 exploratório anterior permanece na seção 20). As respostas foram medidas programaticamente em UTF-8, não enviadas integralmente ao modelo nesta execução de medição. O material relevante de código/testes havia sido inspecionado nas rodadas anteriores. Não é recuperação espontânea, não mede tokens de produção, não permite medir tempo de localização humana ou precisão de um agente em contexto fresco. Seleção informada pelo gabarito, congelada antes de qualquer alteração canônica. Registro integral das consultas desta rodada, não de toda a sessão exploratória. Repetições do índice e dos produtores por tarefa são intencionais.

| Tarefa | Documentação (acessos / bytes) | Código | Testes | Total |
|---|---:|---:|---:|---:|
| F1 | 2 / 19034 | 4 / 17312 | 0 / 0 | 6 / 36346 |
| F2 | 2 / 28330 | 5 / 12717 | 2 / 6210 | 9 / 47257 |
| F3 | 3 / 37251 | 5 / 8966 | 1 / 5387 | 9 / 51604 |
| F4 | 3 / 45821 | 6 / 23289 | 2 / 4884 | 11 / 73994 |
| F5 | 3 / 34376 | 8 / 37094 | 2 / 4882 | 13 / 76352 |
| Total | 13 / 164812 | 28 / 99378 | 7 / 21363 | 48 / 285553 |

Registro completo (SHA de blob, intervalo solicitado e bytes efetivamente retornados; todos success):

| Tarefa | Tipo | Arquivo | Linhas | SHA | Bytes |
|---|---|---|---|---|---:|
| F1 | documentation | `docs/INDEX_VIGENTE_HISTORICO.md` | 1–400 | `3c34a5de5e45ec1faa85696148bccd9bb8ddaaa2` | 13807 |
| F1 | documentation | `docs/prompts/FIN04A_ROUTE_BUDGET.md` | 1–200 | `018627ed4644bc1d6aa47112b80bbfedc4b194cb` | 5227 |
| F1 | code | `official_budget_model.py` | 1–220 | `8b3a7def4de4d868e9145e8bb8e7c1ec023b1342` | 6828 |
| F1 | code | `route_budget_model.py` | 275–310 | `b12c96733b6f72d034f52c27afbd0fb5c2c71b26` | 2374 |
| F1 | code | `route_budget_model.py` | 400–480 | `b12c96733b6f72d034f52c27afbd0fb5c2c71b26` | 5535 |
| F1 | code | `financial_dashboard_model.py` | 351–391 | `03290290d0147ded52fded4d0e543399c6e56e8f` | 2575 |
| F2 | documentation | `docs/INDEX_VIGENTE_HISTORICO.md` | 1–400 | `3c34a5de5e45ec1faa85696148bccd9bb8ddaaa2` | 13807 |
| F2 | documentation | `docs/prompts/FIN15B_HOUSING_COST_CONSOLIDATION.md` | 1–300 | `38745033ef538c94555e18e24b4eee144ae7962a` | 14523 |
| F2 | code | `housing_finance_model.py` | 420–455 | `523289d19a0abec53601fcac9744d34c2e9b2e80` | 2015 |
| F2 | code | `housing_finance_model.py` | 745–805 | `523289d19a0abec53601fcac9744d34c2e9b2e80` | 3142 |
| F2 | test | `tests/test_fin13_housing_range.py` | 20–75 | `0191c3267207182d04e1283dfb3a2a2352c52aab` | 3482 |
| F2 | test | `tests/test_fin15b_housing_method.py` | 109–147 | `b8c91eda918cc17e9b841057d5aca6dc857ca326` | 2728 |
| F2 | code | `financial_adoption_model.py` | 199–250 | `7e80301ad67ebb61cc69357425a0bb7bf12ac3d6` | 3277 |
| F2 | code | `financial_adoption_model.py` | 390–440 | `7e80301ad67ebb61cc69357425a0bb7bf12ac3d6` | 2543 |
| F2 | code | `quote_research_model.py` | 333–365 | `5cb8d789db4f55cb672f885d59ceed7774334c0e` | 1740 |
| F3 | documentation | `docs/INDEX_VIGENTE_HISTORICO.md` | 1–400 | `3c34a5de5e45ec1faa85696148bccd9bb8ddaaa2` | 13807 |
| F3 | documentation | `docs/prompts/FIN09A_IMPLEMENTATION.md` | 1–350 | `dc57bb37b3f66a0fa8bac4d2cef9558d4617a2ff` | 15003 |
| F3 | documentation | `docs/prompts/FIN09C_IMPLEMENTATION.md` | 1–300 | `a60dae23bfb60b8c6f15ed8e5abf67a17c573647` | 8441 |
| F3 | code | `trip_plan_model.py` | 18–52 | `331de8f2f3317b23d273882c9fd72ee9fe25f168` | 2124 |
| F3 | code | `rec08_economic_comparison_model.py` | 22–36 | `d45a2b50ee974943dafe310604aa0f0e34ff04b1` | 713 |
| F3 | code | `stay_financial_projection.py` | 20–62 | `075ddf52fc17e6e8b37df890658a52b1dfe24288` | 2225 |
| F3 | code | `stay_financial_projection.py` | 390–427 | `075ddf52fc17e6e8b37df890658a52b1dfe24288` | 1782 |
| F3 | code | `planning_workflow_model.py` | 43–78 | `ea16f463eba5f77f127915ccc789938eb9d472af` | 2122 |
| F3 | test | `tests/test_fin09a_food_periods.py` | 1–125 | `bbd2d995e369bda0acca00db5581c261132da33c` | 5387 |
| F4 | documentation | `docs/INDEX_VIGENTE_HISTORICO.md` | 1–400 | `3c34a5de5e45ec1faa85696148bccd9bb8ddaaa2` | 13807 |
| F4 | documentation | `docs/prompts/FIN09D_IMPLEMENTATION.md` | 1–250 | `b70714f8a88dfe0719a390f0da3b6d0205f42f05` | 5159 |
| F4 | documentation | `docs/prompts/UX153_BUDGET_REAL_COST_DASHBOARD.md` | 1–300 | `f3b44efdaa202b379add90befa4c586808280f40` | 26855 |
| F4 | code | `financial_dashboard_model.py` | 265–315 | `03290290d0147ded52fded4d0e543399c6e56e8f` | 2213 |
| F4 | code | `financial_dashboard_model.py` | 351–504 | `03290290d0147ded52fded4d0e543399c6e56e8f` | 10683 |
| F4 | code | `finance_margin_metrics.py` | 14–45 | `8c7d7551288f4b7eb827fb87e764ac8ea02a2f4a` | 1737 |
| F4 | code | `financial_comparison_model.py` | 101–177 | `de76b67e8d1f6d725d2ae564a47de442a0cdc8a4` | 4666 |
| F4 | code | `financial_dashboard_ui.py` | 272–327 | `2ec7a2cba5f74b2c8e5ea42ab5e844f1ebc6f153` | 3744 |
| F4 | code | `route_budget_ui.py` | 539–543 | `b92d302fe7c6962e4cf76123b5c94a6df4bebdcd` | 246 |
| F4 | test | `tests/test_fin12b_review_flow.py` | 42–76 | `34a217967a18d9a6bfc6480e81169ca5c6d54dcf` | 2093 |
| F4 | test | `tests/test_ux153_promoted_reserve.py` | 15–60 | `bb6b8086fdd2564cd52c00dcceca2661642032ef` | 2791 |
| F5 | documentation | `docs/INDEX_VIGENTE_HISTORICO.md` | 1–400 | `3c34a5de5e45ec1faa85696148bccd9bb8ddaaa2` | 13807 |
| F5 | documentation | `docs/prompts/FIN03B_ITALY_BUDGET.md` | 1–250 | `f63170b814beeafae9c274d12a534511c5811af8` | 4048 |
| F5 | documentation | `docs/prompts/FIN10_IMPLEMENTATION.md` | 1–350 | `51455c1061abe79c4de6105b7795e2425e79ad7b` | 16521 |
| F5 | code | `unified_budget.py` | 203–211 | `16270bba6cf4e2b6ea73faa408373ac7d88e5c0d` | 500 |
| F5 | code | `unified_budget.py` | 255–429 | `16270bba6cf4e2b6ea73faa408373ac7d88e5c0d` | 11931 |
| F5 | code | `italy_financial_projection.py` | 331–400 | `4183db59a6428117249e117b0d270ee1a342008e` | 4456 |
| F5 | code | `italy_financial_projection.py` | 445–480 | `4183db59a6428117249e117b0d270ee1a342008e` | 2484 |
| F5 | code | `italy_financial_projection.py` | 566–588 | `4183db59a6428117249e117b0d270ee1a342008e` | 1708 |
| F5 | code | `money_units.py` | 1–80 | `d9ce7d66373f805fb23365439d4592d37f5de80c` | 1773 |
| F5 | code | `outing_financial_projection.py` | 361–564 | `1eddc0164fa0d9d22f639ec66378f746ef613934` | 11932 |
| F5 | code | `route_budget_model.py` | 400–433 | `b12c96733b6f72d034f52c27afbd0fb5c2c71b26` | 2310 |
| F5 | test | `tests/test_fin10b_group_financial.py` | 46–87 | `a51a2b9d17cbaf672b2f8f12316d1bd3ecb695b8` | 2635 |
| F5 | test | `tests/test_fin03b_italy_budget.py` | 60–92 | `69127b5c2e4996f3643d1caf5585fd9749ea93e3` | 2247 |

### Resposta de referência revisada, separada da pontuação pré

A resposta original permanece em 7/20 pelo critério estrito (seção 20). A lista abaixo é checklist explícito de cobertura para avaliação pós-piloto, baseado no gabarito congelado e na verificação dirigida anterior, não uma nova pontuação independente.

- F1.1: referência oficial mantém duração, provisão histórica, soma somente excesso conhecido; pendências explícitas, país divergente não confirmado.
- F1.2: subtotal retira rubrica inteira de passeios, reintegra conhecido uma vez, não inventa subtotal se seleção indisponível; meta não altera custo.
- F1.3: envelope reconciliado retira reserva e margem italiana das despesas, depois recompõe; residual de passeios max(0, provisão herdada − conhecido) se cesta vazia ou pendente.
- F2.1: meses cobrados explícitos ou noites/30 como hipótese; janela e dois viajantes compatíveis; cotação não extrapolada.
- F2.2: mês pago condicional para 28–30 noites, saída até três dias antes do fim documentado, não altera roteiro nem confirma contrato curto.
- F2.3: limites observados e estresse de substituição, não probabilidades; encargos/caução vinculados ao imóvel contribuinte, desconhecido diferente de zero; menor aluguel pode produzir maior despesa total.
- F2.4: adoção mantém BRL no FX aprovado; escopo e fonte devem permanecer válidos; ausência, revogação ou revisão incompatível não fornece preço.
- F3.1: inteiros total 45–75, Itália 8–15, férias 20–30, setup 1–5; férias > Itália + setup; defaults não são escolha atual.
- F3.2: entrada = partida + Itália; saída = partida + total − 1; noites = dias da temporada − 1; checkout conta para consumo; setup em férias; remoto seg–sex e sábado/domingo sem feriados presumidos.
- F3.3: frequência editorial é consumo, não preço; substituir somente ingredientes principais, preservar recorrentes e higiene; lacunas explícitas.
- F3.4: encurtamento não remove/reagenda implicitamente; preview bloqueia atribuições incompatíveis, conflitos temporais em alternativas permanecem explícitos.
- F4.1: stress parcial de despesas automáticas estrangeiras reconciliadas; não reprecificar manual/adotado, BRL, reservas, conciliações e desconhecidos.
- F4.2: margem global distinta do saldo max(0, provisão − conhecido), excesso max(0, conhecido − provisão); EUR/CHF convertidos explicitamente, saldo não é economia.
- F4.3: escopo e ledger reconciliados; reserva geral uma vez, margem italiana restante max(0, margem − upside); FIN04A substitui provisão complementar; caução conhecida apenas no caixa, desconhecida deixa caixa indefinido; stress separado.
- F4.4: revisão transitória com produtor comum e token de contexto (identidade, plano, grupos, adoções, revisões de cotação, FX, outputs); confirmar revalida, rejeita obsoleto e grava uma vez; rerun sem edição não recalcula, cancelar não muta; não equivale a reserva efetiva.
- F4.5: envelope único UX153 após validação FIN04A; recomendação indicativa sem caução, caixa e caução do mesmo envelope; subtotal distinto, caução divergente do roteiro identificada, None não vira zero, indisponível não inventa valores.
- F5.1: Itália substitui rubrica única pelo delta, não empilha; cobertura parcial inibe margem, fallback histórico não é evidência; aeroporto explicitamente atribuído uma única vez.
- F5.2: distribuição dias−1 noites, Roma/costa >=1, Nápoles opcional; calendário e catálogo compatíveis; motivos de indisponibilidade separados; preço indicativo não confirma 2027.
- F5.3: EUR/CHF separados, FX positivo, valores finitos, BRL half-up; EUR equivalente somente ranking; ajuste pode ser negativo, despesa não.
- F5.4: estratégia indefinida sem nova composição, demais topologias próprias; datas/ordem/ocupação não demonstradas deixam pendências; trecho direcional e pernoite compartilhado uma vez, ordem editorial independente não altera escopo.

### Recomendação formal para Gate A

O inventário e mapa de risco estão disponíveis, a revisão dirigida fechou lacunas de consumidores, e existe medida pré de recuperação com seleção fixa e registro integral desta execução. Recomendo aceitar o início do piloto financeiro reversível, condicionado a CI do HEAD final e aceite explícito do mantenedor da adaptação metodológica: comparar payload recuperado por tarefa, separando documentação, código e teste, com o mesmo orçamento de consulta e perguntas; manter pontuação diagnóstica original separada e avaliar exatidão pós com o gabarito. Não alegar ganho de tokens efetivos ou melhoria causal de qualidade a partir de seleção informada. Se possível, executar antes/depois com agente fresco e avaliação independente em commits isolados; caso não seja disponível, apresentar limitação. Não utilizar os documentos originais como descartáveis; sem exclusões, alterações funcionais, consolidação ou merge antes do aceite. Gate A apresentado para decisão, não aprovado pelo executor.

## 22. DOC02B — contrato candidato, revisão dirigida e comparação de payload

Gate A: CI 49820086089 success nos seis jobs para 857be7fe7005d357fd27fabb728d3823638175d5; aceite de continuidade do mantenedor registrado no PR. Criado [contrato financeiro](../FINANCIAL_CONTRACT.md) em 5526decc, entrada no índice em c6d3b9e. Revisão dirigida em 2cc8eddf0f48ca493aa8be9e4dc31438cb8ab2b6: explicitadas exceções do snapshot Itália 10–15 versus TripPlan 8–15, legado de 10 dias divergente legível mas não precificado, revalidação material da fonte de moradia, dedução de taxa e adoção privada recuperada, mês pago sem mínimo alternativo em dias e empate de grupos. Não confundir mudança alheia no catálogo com revogação da referência específica. Nenhum produtor/teste alterado.

### Checklist de conteúdo (auditoria dirigida, não resposta de agente independente)

Os 20 itens do gabarito congelado estão localizáveis no contrato candidato. Esta é avaliação de presença e rastreabilidade documental pelo mesmo autor, com gabarito conhecido, não novo escore de exatidão independente. Não comparar 20/20 de cobertura documental com 7/20 da resposta resumida pré (métricas diferentes). As fontes abaixo foram conferidas nas rodadas A/B; ainda falta leitura semântica integral dos prompts e revisão de exceções fora do gabarito.

| Item | Onde no contrato | Autoridade | Presença |
|---|---|---|---|
| F1.1 | F1 — Referência oficial | `official_budget_model.official_budget_projection` | Explícita |
| F1.2 | F1 — Subtotal fundamentado | `route_budget_model.route_budget_projection` | Explícita |
| F1.3 | F1 — Envelope | `financial_dashboard_model.planning_reserve_summary` | Explícita |
| F2.1 | F2 — Cobrança | `housing_finance_model.monthly_stay_amount / housing_finance_hypothesis` | Explícita |
| F2.2 | F2 — Mês pago | `housing_finance_model.paid_month_housing_reference` | Explícita |
| F2.3 | F2 — Faixa / Encargos | `housing_finance_model.planning_housing_band; testes FIN13/15B` | Explícita |
| F2.4 | F2 — Adoção | `financial_adoption_model.resolve_adoptions / resolve_private_quote_adoptions` | Explícita |
| F3.1 | F3 — Domínio TripPlan | `trip_plan_model.validate_plan` | Explícita |
| F3.2 | F3 — Domínio / Consumo | `rec08_economic_comparison_model.housing_window; stay_financial_projection.food_period_counts` | Explícita |
| F3.3 | F3 — Consumo | `stay_financial_projection.french_grocery_breakdown` | Explícita |
| F3.4 | F3 — Mudanças | `planning_workflow_model.preview_settings / alternative_timing_conflicts` | Explícita |
| F4.1 | F4 — FX | `financial_dashboard_model.currency_sensitivity` | Explícita |
| F4.2 | F4 — Margem ≠ provisão | `finance_margin_metrics.calculate_excursion_margin` | Explícita |
| F4.3 | F4 — Recomposição + F1 — Envelope | `financial_dashboard_model.planning_reserve_summary` | Explícita |
| F4.4 | F4 — Revisão FIN12 | `financial_comparison_model.review_itinerary_change; tests/test_fin12b_review_flow.py` | Explícita |
| F4.5 | F4 — Apresentação UX153 | `financial_dashboard_ui.render_planning_reserve; tests/test_ux153_promoted_reserve.py` | Explícita |
| F5.1 | F5 — Itália | `unified_budget.italy_reference_amount / scenario_total; tests/test_fin03b_italy_budget.py` | Explícita |
| F5.2 | F5 — Itália | `italy_financial_projection.researched_italy_estimate; trip_plan_model.validate_plan` | Explícita |
| F5.3 | F5 — Moedas | `money_units.known_brl / known_eur_equivalent / money_delta` | Explícita |
| F5.4 | F5 — Passeios | `outing_financial_projection.resolve_grouped_outings; route_budget_model.route_budget_projection` | Explícita |

### Comparação controlada de tamanho recuperado

HEAD medido 2cc8eddf0f48ca493aa8be9e4dc31438cb8ab2b6. 16 consultas documentais bem-sucedidas, zero falhas nesta rodada delimitada; SHA do índice 21ed752f77b5cb228c4ed3400749490b84fc3aa3, SHA do contrato 80afa7558f5d1f76733f4081a2ad16b0e3d26c85. Por tarefa, consultar índice L1–400 (14009 bytes), mapa do contrato L1–16 (2002 bytes), seção da tarefa conforme abaixo. F4 consulta adicional L25 (470 bytes), definição de envelope compartilhada. Contagem UTF-8 de respostas retornadas pelo mesmo conector. Não contabilizar auditoria/gabarito como fonte de resposta. Seleção fixa e informada pelo autor, não recuperação espontânea. Não medido tempo de localização nem consumo real de tokens.

| Tarefa | Seção do contrato | Bytes seção | Docs antes | Docs depois | Código/teste fixos |
|---|---|---:|---:|---:|---:|
| F1 | 17–28 | 3014 | 19034 | 19025 | 17312 |
| F2 | 29–44 | 5364 | 28330 | 21375 | 18927 |
| F3 | 45–54 | 2463 | 37251 | 18474 | 14353 |
| F4 | 55–68 | 3824 | 45821 | 20305 | 28173 |
| F5 | 69–78 | 3587 | 34376 | 19598 | 41976 |
| Total | 16 acessos documentais | | 164812 | 98777 | 120741 |

Verificação programática da árvore Git completa (truncated=false): 35 registros de acesso código/teste da seção 21, zero divergências de SHA. Para isolar efeito documental, reutilizam-se os tamanhos de respostas dos mesmos intervalos e blobs medidos antes: 99378 bytes de código, 21363 de testes. Não foram reconsultados nesta rodada de medição; total pós é contrafactual controlado, não soma de consultas realmente executadas nesta rodada. Total pré 285553; pós mantendo código/teste fixos 219518. Documentação recuperada cai 66035 bytes (40,07%); total controlado cai 23,13%. F1 quase não reduz porque índice completo e mapa são reabertos, F2 −24,55%, F3 −50,41%, F4 −55,69%, F5 −42,99% em documentação. O índice foi repetido cinco vezes como na baseline. Não remover custo de índice seletivamente nem usar tamanho isolado do contrato como economia. Mais acessos documentais (13 → 16) com menos bytes; custo de chamadas/latência não avaliado.

### Gate B permanece aberto

A primeira revisão encontra cobertura explícita dos 20 itens e redução de payload sob seleção dirigida, sem evidência de regressão material nesse checklist. Limites: não houve avaliação independente, nem replay pós de perguntas por agente com contexto fresco; não declarar ganho causal de exatidão, economia de tokens ou paridade semântica integral. Faltam completar revisão integral dos 28 prompts (alguns lidos apenas por seções), confrontar consumidores de Simulações/Cotações/duração e detalhes de precedência, documentar lacunas/decisões e validar CI do HEAD final. Só então promover o contrato de candidato, ajustar AGENTS.md se necessário e solicitar aceite de B. Nenhuma exclusão, alteração de dados/código, mudança de política de retenção ou merge.

## 23. DOC02B — revisão dos consumidores e limites comerciais

Revisão em 518541e9e8d2468adec9e33c6ad201fc191b9cd4; contrato blob f80cceb78736cd6bca88b3a628693284dee2cfb4. Complementada leitura integral FIN05C/D/E, trechos remanescentes FIN10, FIN11, FIN12A/B, FIN13–15B, review metodológico e parecer técnico FIN15B. As leituras dirigidas de alguns prompts anteriores ainda não equivalem a revisão integral de cada uma das 28 fontes. Não transportar números, ordens de PR, requisitos de QA específicos ou proposta não implementada para regra vigente.

| Contrato adicional | Evidência do produtor na base funcional | Disposição |
|---|---|---|
| Cotações e rascunho de Simulações | financial_quote_handoff.py L78–152; financial_quotes_ui.py L339–390 | Memória de moradia derivada do ledger, não autoridade; escopo oficial/alternativa e invalidação local |
| Leitura privada | quote_research_ui.py L77–122; quote_research_model.py L276–365 | Opt-in de consulta geral distinto da leitura autoritativa necessária para ponteiro ativo; escopo de vínculo restrito EUR/CHF, ocorrência independente datada, ingresso ou trem 2ª classe |
| Comparabilidade e confirmação | financial_comparison_model.py L46–177 | Delta suprimido quando escopo não demonstrado; prévia exige envelope; operação só de grupo distinta de plano; recálculo atual, sem fallback mutante |
| Comparação de duração | italy_housing_model.py L585–628 | Mesma cesta e insumos, candidato com conflito mantém report=None |
| Estratégias de grupo | ux48_weekend_groups_model.py L26–67 | Topologia e ocorrência real; independentes sem noites, continuous com ordem efetiva, polo temporário com noites e local; não deduplicar deslocamentos pelo par |
| Moradia | housing_finance_model.py L738–765; stay_financial_projection.py L82–170; FIN15B_METHOD_REVIEW e FIN15B_TECHNICAL_REVIEW_AND_SUFFICIENCY | Tarifário sazonal e grupo mensal têm precedência específica; display parcial até um mês/30 noites, mesma plataforma, mesma janela, deduplicação e FX; sinal não é custo adicional, ergonomia não verificada é pendência |

O documento ganhou 4269 bytes para preservar regras que vão além do checklist F1–F5; 64 links de arquivo validados em árvore completa, zero ausentes. Medição repetida no HEAD indicado, mesmo procedimento seção 22, índice e mapa com 14009 e 2002 bytes por tarefa, F4 adicional L25 470 bytes; todos os 16 acessos documentais bem-sucedidos.

| Tarefa | Linhas da seção | Bytes seção | Docs pré | Docs pós revisado |
|---|---|---:|---:|---:|
| F1 | 17–28 | 3014 | 19034 | 19025 |
| F2 | 29–46 | 7649 | 28330 | 23660 |
| F3 | 47–56 | 2705 | 37251 | 18716 |
| F4 | 57–70 | 4507 | 45821 | 20988 |
| F5 | 71–80 | 4280 | 34376 | 20291 |
| Total | | | 164812 | 102680 |

Redução documental 37,70%; mantendo os 120741 bytes de código/testes fixos (base funcional e arquivos intocados), total controlado 223421 vs 285553 = 21,76%. Não são tokens reais; não há agente independente. Menor redução que seção 22 é deliberada: preferimos cobertura de contratos e exceções a compressão artificial. Nenhuma alteração de código, dados, testes, preço ou plano. Gate B aberto: terminar leitura/revisão de lacunas históricas e conferir símbolos/âncoras, validar CI final e então ajustar roteamento AGENTS.md. Preservar todas as fontes; não mergear nem excluir.

## 24. DOC02B — rastreabilidade de símbolos e roteamento experimental

Base funcional permanece 7b93841731848e9858ed09272e17e9cfcea505a0; compare main...branch antes dos novos commits: behind=0, somente dez arquivos documentais. Revisão adicional integral de FIN05A/B, FIN07A, FIN09A/B/C/D, FIN11A/B/C (complementando intervalos lidos anteriormente) e FIN13 audit. Regras de FIN05 de apresentação, FIN07 de precedência, FIN12 de equivalência e FIN09 de consumo/itens compartilhados foram confrontadas com route_budget_model.py L30–81, financial_dashboard_model.py L75–148, quote_research_model.py L248–274 e unified_budget.py L131–145. Nenhuma proposta histórica, snapshot ou preço foi promovido a regra vigente por data de PR. Não afirmar leitura integral de todas as fontes quando trechos anteriores foram selecionados/limitados.

Verificação mecânica de existência dos símbolos citados: 45 definições verificadas nos 21 módulos (inclui dashboard_projection e comparable_quotes, usados no complemento). Primeira tentativa de lote excedeu limite de chamadas e não produziu registro; repetida em dois lotes com sucesso, zero símbolos ausentes. Existência não comprova equivalência semântica sozinha. Não houve edição dos módulos.

- 3e4ab04947b0655b8819e5614c44fec48e7d613b: precedência por componente, agrupamento/percentuais/prioridades, equivalência de cotações e base de contingência italiana refinados. Contrato permanece candidato.
- 0b61363d5c5e469458e70f6355e54ca8248825fa: acrescenta uma instrução curta ao AGENTS.md, apenas roteamento ao contrato candidato e código/testes. Não promove autoridade documental antes do Gate B. As instruções anteriores, política de logística e condições de retenção permanecem intactas. Esta alteração é parte reversível do piloto, não autorização de limpeza.

### Medição atualizada (mesmo protocolo dirigido)

HEAD 0b61363d5c5e469458e70f6355e54ca8248825fa, contrato blob 910e4e3100b8908ac2fa7c46c823ffb66afbabff. Índice e mapa repetidos como seção 22; 16 consultas com sucesso. AGENTS.md não foi incluído nem no pré nem no pós, para preservar o protocolo; ganho de roteamento direto ainda não medido. F4 reabre L25 (470 bytes).
| Tarefa | Linhas | Bytes seção | Docs pós |
|---|---|---:|---:|
| F1 | 17–30 | 3641 | 19652 |
| F2 | 31–48 | 7951 | 23962 |
| F3 | 49–58 | 2705 | 18716 |
| F4 | 59–72 | 4507 | 20988 |
| F5 | 73–82 | 4340 | 20351 |
| Total | | | 103669 |

164812 → 103669 bytes documentais (−37,10%); total controlado 285553 → 224410 bytes (−21,41%), mantendo 120741 bytes de código/teste fixos da seção 21. Não são tokens efetivos nem resultados de agente independente. F1 agora tem pequeno aumento: o índice repetido domina e a distribuição ganhou guardrail. Aceitar custo pela preservação de regras, não esconder regressão local. O roteamento direto futuro pode diminuir leitura de índice, mas não alegar economia sem medida comparável.

Parecer técnico provisório: piloto materialmente útil, sem contradição conhecida no checklist dirigido; revisão formal final deve confirmar o diff, integridade de arquivos protegidos, concorrência, referências/âncoras e CI. A avaliação do autor permanece não cega, e a leitura semântica integral de todas as fontes/auditorias históricas não foi certificada. Não converter presença documental em escore independente. Gate B não aprovado nem mergeado. Nenhuma exclusão ou alteração funcional.

## 25. Parecer formal do piloto DOC02B — 16/12/2026

**Recomendação: favorável ao aceite condicionado do piloto documental reversível; não autoriza remoções, expansão ou merge.** A avaliação manual dirigida demonstrou utilidade na localização e cobertura explícita do gabarito. Não há prova independente de equivalência semântica integral de todo o histórico. O aceite do método e do risco residual cabe ao mantenedor; CI do HEAD final obrigatória.

### Findings e disposições

| Severidade | Finding | Disposição |
|---|---|---|
| P1 (gate de validação) | A main avançou 10 commits com UX151 #481; dois blobs de UI da baseline mudaram. | Corrigido: sincronização sem force em a568bb6166c1e92c9e95504f5a67363eebd58d3a, base baad603810f5dcd275df4f53534f98d91b2bdaa0. Revisão dos patches dos três consumidores financeiros e teste FIN05A. Não houve mudança de produtor aritmético; 33/35 registros de código/testes da baseline mantêm SHA. Os dois alterados são financial_dashboard_ui.py e route_budget_ui.py; comparação quantitativa continua referida à base congelada, não à main atual. |
| P2 | F4.5 deveria enunciar cálculo único depois de validação FIN04A e reconhecer agrupamento UX151. | Corrigido em f1e71e5a256a903ffd0399f9a4fd0f4b6a0d5c67. Conferido render_planning_reserve L272–327 e chamada em route_budget_ui.py L547–555 na base integrada; teste UX153 preservado; teste FIN05A passa a exigir cada grupo/disclosure uma vez. Inspeção estática, não nova execução isolada. |
| P2 (limitação metodológica) | Pré e pós dirigidos pelo mesmo autor, sem agente fresco. O diagnóstico pré 7/20 não é comparável ao checklist de presença 20/20. | Mantido explícito; não alegar ganho de precisão ou consumo real de tokens. O protocolo de payload selecionado mede redução comparável de documentação na base congelada. Não promover candidato ou expandir por conta própria; solicitar aceite condicionado da adaptação. |
| P2 (limitação de escopo) | Leitura integral de todas as 28 fontes FIN e seus históricos não certificada; auditoria exaustiva de referências dinâmicas externas não demonstrável. | Preservar todos os originais. Cobertura dirigida dos 20 contratos essenciais, símbolos e consumidores não autoriza descarte. Qualquer ampliação ou remoção exige paridade específica. |
| P3 | F1 tem maior payload local devido ao índice repetido e a guardrails adicionais. | Aceito como trade-off do candidato, não ocultado na métrica; roteamento direto AGENTS ainda não medido de forma equivalente. |

### Integridade e concorrência

Árvores completas (truncated=false). Antes da sincronização, dos 1868 blobs originais, 1866 preservados por caminho/SHA/modo; somente AGENTS.md e docs/INDEX_VIGENTE_HISTORICO.md modificados, nove arquivos adicionados, zero remoções. Na sincronização, árvore main com 1871 blobs e árvore candidata com 1880; cada entrada esperada conferida, zero divergências. A main trouxe 16 arquivos alterados/adicionados, incluindo um novo prompt UX151; não editar retrospectivamente o manifesto congelado de 505 documentos para fingir nova auditoria global. Nenhum arquivo de código/dados/teste/workflow modificado pelo DOC02. Os seis arquivos protegidos por conteúdo exato e todos os originais, exceto os dois pontos de entrada autorizados para alteração, permanecem íntegros em relação à base sincronizada. Sem perda conhecida de evidência única. Conferidos 64 links de arquivo e cinco âncoras internas do contrato, zero ausências (verificação local de slug, não navegador GitHub); os novos links de AGENTS/índice apontam para o contrato existente. Quatro PRs abertos concorrentes #487 (31 paths), #367 (1), #365 (1), #287 (5), zero interseções com 11 arquivos DOC02 na consulta. Não é garantia de ausência de conflito semântico futuro.

### Respostas manuais pós-piloto às perguntas congeladas

Avaliação dirigida pelo mesmo autor, com conhecimento prévio do gabarito. Cada resposta abaixo referencia a seção do contrato candidato e os produtores/testes auditados nas seções 18, 20, 22–24. Não é uma execução cega nem demonstra qualidade causal. A medida de presença permanece separada do diagnóstico pré.

- **F1 (F1.1–F1.3):** referência oficial conserva cenário, duração e provisão históricos; acrescenta só excesso conhecido e explicita pendências. O subtotal fundamentado retira a rubrica anterior integral e soma conhecido uma vez; meta não altera custo e seleção indisponível não produz subtotal. Envelope exige ledger reconciliado, retira reserva e margem italiana antes de recompor; se cesta vazia/pendente, complemento max(0, provisão herdada − conhecido), sem esconder lacunas. Contrato F1; official_budget_projection, route_budget_projection, planning_reserve_summary.
- **F2 (F2.1–F2.4):** meses explicitamente cobrados ou noites/30 como hipótese de editor; janela, unidade, casal e condições compatíveis para referências estruturadas, simples e assistidas; não extrapolar. Mês pago: 28–30 noites, 1–3 dias antes do fim do mês civil documentado; não altera roteiro nem comprova contrato curto. Faixa pequena usa extremos observados e stress de substituição, não probabilidade; componentes e caução seguem contribuintes, menor aluguel pode custar mais, None distinto de zero. Adoção mantém BRL no FX aprovado; escopo/fonte incompatível deixa de fornecer preço; vínculo privado exige leitura autoritativa atual, ID e revisão, ausência/revogação falha fechada. Contrato F2; housing_finance_model, financial_adoption_model, quote_research_model; testes FIN13/15B/12A.
- **F3 (F3.1–F3.4):** inteiros 45–75 total, 8–15 Itália, 20–30 férias, 1–5 setup, férias > Itália+setup; default não é escolha atual. Entrada partida+Itália, saída partida+total−1, noites = dias temporada−1; checkout consome; férias incluem instalação; remoto seg–sex/sáb-dom sem feriados presumidos. Frequências são hipóteses, substituir somente ingredientes das refeições principais equivalentes, preservar recorrentes/higiene/limpeza, lacuna não vira zero. Encurtamento não exclui nem reatribui visitas; preview bloqueia datas fora da etapa, alternativa mantém conflito explícito. Contrato F3; validate_plan, housing_window, food_period_counts, french_grocery_breakdown, preview_settings/alternative_timing_conflicts.
- **F4 (F4.1–F4.5):** stress FX somente parcelas automáticas estrangeiras reconciliadas, excluir manual/adotado, BRL fixo, reservas, conciliações e desconhecidos. Saldo passeio max(0, provisão−conhecido), excesso max(0, conhecido−provisão), EUR/CHF convertidos explicitamente, distinto de margem global; desconhecido não é economia. Envelope reconciliado, reserva geral uma vez, residual Itália max(0, margem−alta compatível), faixa FIN04A substitui complemento, stress separado; caução conhecida apenas no caixa, desconhecida deixa caixa indefinido. Revisão transitória usa produtor comum antes/depois; token inclui identidade, plano, grupos, adoções, revisões de cotações, FX e outputs; confirmar revalida, rejeita obsoleto e aplica uma vez, rerun sem edição não recalcula, cancelar não altera. UX153 calcula envelope único após FIN04A, recomendação sem caução, caução/caixa do mesmo envelope, subtotal separado, divergência de caução do roteiro explicitada, None não vira zero nem total fictício. Contrato F4 + F1; currency_sensitivity, calculate_excursion_margin, planning_reserve_summary, review_itinerary_change, render_planning_reserve; testes FIN12B/UX153.
- **F5 (F5.1–F5.4):** única rubrica Itália, delta alternativa−referência sem duplicação; cobertura parcial inibe margem comparável; histórico não prova preço; aeroporto explicitamente atribuído uma vez. Proposta dias−1 noites, Roma/costa >=1, Nápoles opcional, calendário e catálogo compatíveis; ausência, divergência, conflito e catálogo indisponível distintos; indicativo não confirma 2027. EUR/CHF separados, FX positivo e valores finitos, BRL half-up, EUR equivalente só ranking, ajuste finito pode ser negativo, despesa não. Grupo undefined não cria composição; independent, continuous, temporary_base têm topologias próprias; pendências sem data/ordem/ocupação demonstradas, pernas direcionais e hotel compartilhado uma vez, não replicar por destino; ordem editorial independente não muda escopo. Contrato F5; scenario_total, researched_italy_estimate, money_units, resolve_grouped_outings, teste FIN10B.

Resultado da autoavaliação dirigida das respostas: F1 3/3, F2 4/4, F3 4/4, F4 5/5, F5 4/4 = 20/20; nenhum item conscientemente omitido ou referência material contraditória identificada. Não é comparação válida de habilidade com o resumo pré 7/20 e não substitui avaliação independente. A leitura do gabarito não foi ocultada do autor.

### Métrica final do candidato (base congelada para comparabilidade)

Seção F4 L59–72 medida novamente após f1e71e5: 4746 bytes (+239), demais seções, índice, mapa e linha compartilhada idênticos. 103908 vs 164812 bytes documentais (−36,95%), total controlado 224649 vs 285553 (−21,33%) com 120741 bytes de código/teste congelados. Não imputar estes tamanhos à nova main UX151, cuja atualização foi revisada separadamente. Sem alegação de tokens reais ou latência. Contrato único, acesso seletivo e retenção dos originais permanecem estratégia recomendada.

### Encaminhamento

CI do HEAD resultante deste registro ainda não confirmada. Após CI completa, pedir decisão explícita do mantenedor sobre Gate B com limitações metodológicas; se aceito, encerrar piloto como entrega documental sem exclusões e propor DOC02C (logística/destinos/base/roteiro; dividir conforme dependências BASE04) e DOC02D (arquitetura/persistência/UX/qualidade) em PRs pequenos e separados, cada um com evidências e revisão. DOC02E/limpeza somente mediante lista individual aprovada; DOC02F valida cada entrega. Nenhum merge neste incremento. Não aprovar em nome do mantenedor.

## 26. Encerramento do Gate B

Aceite do mantenedor registrado em 16/12/2026 no PR #484, após parecer formal e exposição das limitações. [CI 49825363475](https://github.com/clevertondecker/europe-trip/actions/runs/49825363475) do HEAD 3fc3ec0c0a40b3bd01647022f40c4c997f85d78b: checks, shards 0–3 e validate concluídos com sucesso. Main baad603810f5dcd275df4f53534f98d91b2bdaa0 sincronizada, sem atraso na consulta. Gate B aprovado no escopo do piloto reversível; contrato e roteamento promovidos de candidato a entrada canônica, sem alterar nenhuma regra financeira. O código/testes continuam autoridade. A equivalência semântica integral de todas as fontes históricas não foi certificada, e a avaliação não foi independente; retenção integral mantida.

Métrica oficial congelada do parecer: documentação −36,95%; total controlado −21,33%. [Cenário complementar de acesso direto](https://github.com/clevertondecker/europe-trip/pull/484#issuecomment-7775041317): −73,33% documental, −43,45% total potencial, não replay de agente nem tokens efetivos. As métricas referem-se ao candidato antes do ajuste de estado, não nova medição. [Plano C1/C2/D](https://github.com/clevertondecker/europe-trip/pull/484#issuecomment-7774950379) e [triagem C1](https://github.com/clevertondecker/europe-trip/pull/484#issuecomment-7775092768) preparados sem iniciar expansão. Este commit altera somente estado/roteamento e registro de aceite. CI própria obrigatória antes de merge; manter draft até autorização expressa, sem exclusões ou abertura automática de novos PRs.
