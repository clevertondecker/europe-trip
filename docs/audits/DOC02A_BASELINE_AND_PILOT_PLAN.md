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
