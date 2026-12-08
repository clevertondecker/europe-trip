# FIN06A — Rastreabilidade financeira e fundamento das estimativas

**Estado:** rodada final executada com sucesso no HEAD `f127bd9c1c3e345530c1c6262b36860953886106`; resultados reais consolidados abaixo. A alteração exclusivamente documental posterior requer CI do HEAD final.  
**Base auditada:** `a8ef164d164772d6e0c6414ab063d14f22fb6c0a` (main na abertura da auditoria).  
**Escopo:** snapshot versionado, produtores/consumidores Python e catálogos versionados. Não foram consultados planos, cotações privadas, credenciais ou valores da planilha privada em tempo real. Nenhuma pesquisa de mercado nova.

## 1. Resumo executivo

O cálculo FIN04A representa despesas consideradas, não o custo completo da viagem. O FIN05A agrega o ledger, não estima preços. O núcleo do orçamento vem de uma planilha histórica com premissas para dois adultos e dois cenários de duração; a escolha de uma base francesa não precifica automaticamente aluguel, alimentação ou transporte urbano naquela cidade. FIN02, FIN03B e REC08 já permitem hipóteses melhores, mas não constituem uma adoção persistida no orçamento padrão. O grande ganho do FIN06B deve ser integração de hipóteses compatíveis, não mais um motor; FIN06C deve pesquisar somente lacunas relevantes.

## 2. Cenário reproduzível e reconciliação

Cenário sintético: Metz, 70 dias, 10 Itália, 60 temporada, 59 noites na base, dois adultos, referência histórica 70k. Os destinos do replay são escolhas públicas de teste, **não** uma recuperação de itinerário privado. Os valores abaixo são a reconstrução aritmética a partir dos arquivos versionados, a ser confrontada com o replay executável.

| Rubrica | Snapshot BRL | Base sem passeios |
|---|---:|---:|
| Passagens e deslocamentos aéreos do casal | 16.920 | 16.920 |
| Itália agregada | 14.636 | 14.636 |
| Supermercado | 8.878 | 8.878 |
| Bares/restaurantes | 4.954 | 4.954 |
| Aluguel | 10.937 | 10.937 |
| Transporte urbano | 1.158 | 1.158 |
| Instalação | 1.500 | 1.500 |
| Seguro e taxas | 2.200 | 2.200 |
| Reserva | 5.000 | 5.000 |
| Passeios históricos | 3.500 | removidos |
| **Total** | **69.683** | **66.183** |

Fontes: `data/trip.json` e `finance_lifestyle.FRENCH_BUDGET` (70k), ambos atribuídos ao workbook de novembro de 2026. A soma das despesas sem reserva nem passeios é R$61.183. Com passeios de referência, a projeção é R$66.183 + parcela monetária conhecida, não R$69.683 + passeios. O valor a centavos de uma execução com Drive pode diferir do snapshot arredondado; sem planilha e cesta exata, não certificar igualdade nem atribuir a diferença ao câmbio. A hipótese pública com cinco destinos Nancy, Strasbourg, Mulhouse, Basel e Interlaken considera somente as tarifas históricas Metz–Nancy e Metz–Strasbourg (ver §6), total previsto R$66.785,28; demais custos permanecem pendentes. Não inferir a composição de qualquer roteiro privado.

## 3. Arquitetura e fonte temporal

| Camada | Arquivo / contrato | Responsabilidade |
|---|---|---|
| Fonte | `data/trip.json`, `finance_lifestyle.py`, `drive_sync.py:91-164,198+` | Snapshot em 14/11/2026; opcional Drive somente leitura; XLSM 02 ORÇAMENTO e 03 PREMISSAS |
| Referência | `unified_budget.resolve_french_budget`, `official_budget_model.official_budget_for_plan` | Seleciona as cinco parcelas históricas; referência histórica mantém duração e verba de passeios e soma só excedente conhecido |
| Motor | `unified_budget.scenario_total` | Substitui parcelas, ajusta proporções e deltas, mantém reserva uma vez |
| Ledger | `budget_composition_model.compose_budget`, `simulation_origins` | Reconciliação FIN03A, origem, pendências, caução separada |
| Roteiro | `route_budget_model.itinerary_cost_basis`, `itinerary_cost_composition`, `current_itinerary_projection`, `route_budget_projection` | Duração atual, remoção única da verba de passeios, soma das referências parciais |
| UI | `route_budget_ui.py`, `budget_sections_ui.py`, `financial_dashboard_model.dashboard_projection`, `financial_dashboard_ui.py` | Mesmo ledger, agrupamento visual, detalhes |
| Simulação | `app.py:1403-1848`, `financial_comparison_model.compare_route_estimates` | Hipóteses alternativas e comparação aritmética |
| Pesquisa | `financial_quotes_ui.py`, `quote_research_model.py`, `housing_finance_model.py`, `financial_quote_handoff.py` | UX38/FIN02/FIN05D: fontes, cotações, adoção explícita na sessão |
| Roteiro | `trip_plan_model.py`, `itinerary_flow_model.selected_rows`, `destination_identity.py`, `attractions_model.py` | Identidade canônica, pacotes, visitas flexíveis, seleção por etapa |
| Economia local | `rec08_economic_comparison_model.py`, `city_market.py`, `city_research_round2.py`, `rec06_base_research_model.py` | REC08: comparação de cestas/evidência e hipóteses explícitas, não orçamento oficial |
| Itália | `italy_budget_ui.py`, `italy_honeymoon_model.py`, `italy_housing_model.py` | FIN03B/ITA03: referências, distribuição e confirmação da hipótese |

O workbook é recalculado por `drive_sync.model_budget` a partir de células B/C, não pela confiança no cache XLSM. Fórmula de câmbio efetivo: premissa linha 5 × (1 + margem linha 30). No snapshot, comentário em `unified_budget.py`: 6,24611 × 1,03 = 6,4334933 BRL/EUR. A taxa efetiva da versão sincronizada vem das células correspondentes. `load_live_updates` registra hora de sincronização, não data da pesquisa. A data de captura 14/11 não certifica que cada valor foi pesquisado nesse dia; não há proveniência individual no snapshot. Na projeção padrão, FX 6,30 EUR e 7,10 CHF são hipóteses de conversão das novas referências de passeios; as parcelas históricas em BRL não são reconvertidas. Na simulação, `reprice_euro_components` pode repricificar rent, groceries, dining, transport pelo fator FX novo/FX original; os demais BRL não são convertidos novamente. FX original ausente impede essa repricificação.

### Fórmulas por categoria (live, colunas B/C; valores de premissas não recuperados)

| Categoria | `drive_sync.model_budget` (linhas de 03 PREMISSAS) | `scenario_total` e FIN04A | Limite |
|---|---|---|---|
| Aéreo | soma 12–16 | original BRL + delta manual | Trechos e bagagem não individualizados |
| Itália | 17 | original BRL ou substituição FIN03B | Valor agregado; dias não recalculam sem hipótese |
| Moradia | 18 × 19 × FX | original × dias/dias referência × fator FX opcional; hipótese mensal × noites/30 ou mensalidades × FX; total explícito pode substituir | Não presume contrato |
| Supermercado | 9 × 20 × FX | original proporcional aos dias; alternativa €/dia casal × dias × FX | Cesta e frequência do workbook desconhecidas |
| Restaurantes | 21 × 22 × FX | original proporcional ou dias/7 × saídas/semana × €/saída casal × FX | Não inferir cafés ou refeições da fórmula isolada |
| Urbano | 23 × FX | original proporcional, delta explícito | Tipo de passe e elegibilidade não comprovados |
| Passeios | 24 | original proporcional, depois removido integralmente no FIN04A; acrescenta apenas parcela conhecida | Retorno ilustrativo e lacunas |
| Instalação | 25 | fixo BRL | Composição desconhecida |
| Seguro | 26 | fixo BRL | Cobertura desconhecida |
| Taxas/diversos | 27 | fixo BRL, dedução identificada opcional de taxa já coberta | Não deduzir duas vezes |
| Reserva | 28 | original ou valor manual, diferença aplicada uma vez | Não preço de mercado |

Linha 2 valida dois viajantes; 8 duração global; 9 duração base; 10 duração Itália; 7 teto histórico. A unidade exata dos operandos individuais 12–28 depende dos rótulos do workbook, indisponíveis nesta inspeção. BRL históricos não garantem preço de mercado. A meta de comparação entra somente após o custo; alternar a referência 60k/70k é outra coisa: altera premissas de origem, não apenas a meta.

## 4. Alimentação

No snapshot, R$13.832 = R$8.878 supermercado + R$4.954 bares/restaurantes para 60 dias; R$230,53/dia casal, sendo R$147,97 e R$82,57 respectivamente. Não são valores específicos de Metz. A data individual das pesquisas, composição das refeições, cafés, bebidas, lanches, frequência, quantidade por refeição e tratamento da alimentação em dias de passeio não constam no snapshot. Itália separada em uma rubrica agregada, logo não sabemos se toda a alimentação italiana foi prevista; sem evidência não há duplicação comprovada. A regra atual limita a proporcionalização de alimentação à temporada após a Itália, não aos 70 dias.

REC08 já contém cesta comum de €137,06/semana/casal (14/11/2026, `data/city_market_observations_2026.json:common_costs`, documento histórico Europa_2027_Base_COMPLETA.md). Não específica por cidade, sem cesta de itens verificável nos arquivos inspecionados. `project_economics` usa noites/7: 59 noites → aproximadamente €1.155,22, ou R$7.278 a 6,30; não somar ao supermercado existente. Há discrepância de unidade (noites REC08 vs dias do orçamento), a esclarecer conforme consumo efetivo. A referência de Metz de €60 para dois em restaurante médio consta de `data/city_research_round2_2026.json`, consulta histórica 14/11, fonte Numbeo; não tem revisão agregada supported no registro. `scenario_dining_references` só aceita agregado qualificado; não elevar cardápios isolados ao preço médio.

`planning_entries`, `accepted_estimate` e `compare_stay_scenarios` já aceitam hipótese comum ou local e frequência de jantares por 30 noites. Reutilizar esses contratos; separar quantidade de refeições, cesta semanal, cafés/lanches e escopo de alimentação dos passeios. Não criar calculadora paralela. Prioridade: alta, por volume e frequência de trabalho remoto. Não há necessidade de pesquisar supermercados de todas as bases.

## 5. Moradia

O aluguel de R$10.937 é uma provisão do cenário histórico de 60 dias; não é preço calculado de Metz. `housing_window` usa 59 noites no cenário, enquanto a provisão usa razão de dias. Hipóteses explícitas mensais usam noites/30 ou mensalidades inteiras; `housing_finance_hypothesis` valida unidade, janela e separa taxas, contas e caução. `quote_research_model.housing_quote_amount` trata a unidade da cotação simples, sem adotar automaticamente preço. `planning_references` reúne referências históricas e fontes DATA47B, com limitações; ofertas de outra janela não são cotações da viagem.

| Observação | Fonte/data | Identidade e limites |
|---|---|---|
| Rue de Vercly €650/mês | HousingAnywhere, ut1598487; `data/base_city_research_expanded_2026_11.json`, 15/11 | 35 m², contas excluídas, casal/curta duração/internet/taxas não comprovados; URL com room não comprova imóvel inteiro |
| Rue du Maître Échevin €1.250/mês | HousingAnywhere, ut1639224; mesmo arquivo, 15/11 | 80 m², contas excluídas; aparece também em catálogo 14/11: não contar como nova propriedade. Outra observação mesma rua €1.350/60 m² sem identidade resolvida |
| Rue de la Chapelle €700/mês | Catálogo HousingAnywhere, 15/11 | 20 m², sem URL individual, contas excluídas; tipo/unidade exclusiva/casal não comprovados |
| Studio Mise au vert €1.700/mês | MorningCroissant listing 36362, `data/housing_quote_observations_2027.json`, 03/12 | Inteiro, mobiliado, 21 m², dois ocupantes, cozinha, banheiro, 1–3 meses; água/luz/aquecimento/internet incluídos na descrição; €450 caução, €50 limpeza, outras taxas/mesa/internet adequada e datas não verificadas. Snapshot indexado de cinco meses, não disponibilidade atual |

A fonte da quarta observação é mais detalhada, não uma cotação garantida. A ausência de verificação de internet não é ausência de internet. Não se pode garantir que todos os três anúncios históricos sejam distintos de ofertas observadas posteriormente; `listing_key` e grupos por identidade documentada evitam aliases conhecidos, sem dedup por rua apenas. €650 × 59/30 × 6,30 = R$8.053,50; €650 × 2 × 6,30 = R$8.190. São hipóteses de cobrança, não condições contratuais. Adoção deve respeitar apartamento inteiro, casal, duração, móveis, contas e trabalho remoto, com pendências explícitas.

FIN02 reutiliza `housing_finance_options`, `housing_finance_hypothesis`, `monthly_stay_amount`, `housing_quote_amount`, e `financial_quote_handoff`. O recorte de janela, base e identidade na sessão previne reaproveitamento fora de escopo; a Visão padrão não recebe o resultado adotado na simulação. FIN06B deve decidir como uma hipótese explicitamente adotada pode informar todas as telas sem tornar uma opção exploratória oficial.

## 6. Passeios europeus

`selected_rows` integra packages e visitas flexíveis por identidade; `planned_outing_costs` seleciona só a etapa França e detecta destinos legados omitidos; `package_cost` cobra tarifa de ida × 2 pernas × 2 viajantes por destino, não por atração, e ingresso publicado × viajantes por atração. `route_budget_projection` converte EUR/CHF e troca a verba de passeios completa, preserva condicionais, pernoites, retorno/última milha/despesas complementares pendentes. Visita pública externa not_applicable não é entrada interior gratuita. Ausência de tarifa não é despesa zero; é subtotal de parcelas conhecidas.

Metz tem duas tarifas monetárias na matriz histórica `data/base_destination_routes_2027.json` (consulta 14/11/2026): Nancy €7 e Strasbourg €16,90 por pessoa/ida, ambas Carte Fluo. Exemplos do casal a 6,30: Nancy R$176,40; Strasbourg R$425,88. O último número pode coincidir com uma soma de outro roteiro; isso **não prova** identidade do destino ou cobertura das cinco escolhas privadas. Na cesta sintética, Mulhouse, Basel e Interlaken não têm tarifa Metz no catálogo histórico; Interlaken tem pernoite a verificar quando aplicável. Atribuição de volta é ilustrativa, cartão não incluído; classe e tarifa datada não confirmadas. Exemplo de ingresso: Cité du Train €16/adulto, 14/11, operador/turismo indicado no catálogo de atrações; casal R$201,60. Identidade, datas, fonte e condições permanecem no catálogo.

REC08 possui `load_rail_fares`, `load_fare_references`, `load_rail_evidence(include_fare_provenance=True)` e `_rail` com cestas/pares; LOG01D possui pesquisa de tarifas separada. O orçamento atual usa a matriz histórica, não converte automaticamente novas evidências de preço REC08 em parcelas FIN04A. A matriz para novas bases conserva fare desconhecido mesmo se houver referência logística. DATA51C2A não fornece preço e não deve ser tratado como tal. Calendário/agrupamento não mudam tarifa por destino neste produtor; `ux48_weekend_groups_model` mantém os agrupamentos em sidecar validado para o plano, que não é argumento de FIN04A; não atribuir economia de passes ou grupos sem cálculo/documentação. Extra hotel de REC08 não é adotado automaticamente no orçamento. Alimentação em passeio e transporte local exigem definição explícita de cobertura para evitar dupla contagem.

### Evidência monetária reaproveitável (não incorporada automaticamente)

O catálogo DATA26B1 contém 45 referências de ida (incluindo registros de revisão e observações de calendário), 5 de retorno, 41 lacunas e 12 produtos regionais. Esses números são contagens de registros, não destinos cobertos. `rail_fare_observations_2027.json` contém zero cotações e oito amostras de horários: não transformar estas últimas em preços.

| Par / produto | Referência monetária observada | Limitação |
|---|---|---|
| Metz → Paris | SNCF Connect, €29/pessoa em 28/11/2026 (consulta 27/11), €25/pessoa em 05/12 (consulta 28/11), OUIGO | Preço inicial, segunda classe, não serviço/assentos confirmados |
| Paris → Metz | SNCF Connect, €40/pessoa em 06/12/2026 (consulta 28/11), TGV INOUI | Retorno independente; não cotação conjunta |
| Metz → Colmar | SNCF Connect, €29/pessoa em 05/12/2026, consulta 27/11, TGV INOUI | Somente ida; não dobrar automaticamente |
| Metz → Reims | Alegação histórica €25; revisão de 27/11 encontrou AUTOCAR €36 | Não reproduzida como trem; excluir da hipótese ferroviária |
| Metz → Dijon | Alegação histórica €36; revisão de 27/11 não encontrou preço | Não reproduzida; não promover a tarifa atual |
| Pass Groupe Week-End | TER Fluo €40 por grupo/dia, consulta 28/11 | 2–5 pessoas, sábado/domingo/feriado, geografia e reservas condicionais; não atribuir automaticamente a todos os passeios |

`REC08._rail` distingue calendário por sentido, legado e cotações roundtrip. Só aceita faixa documental completa com datas compatíveis, dois viajantes, ida e volta, estações, condições comerciais e elegibilidade sem desconto especial; alternativas não são somadas. `LOG01D.project_fare_planning` já calcula referências indicativas separadas por sentido, prioriza calendário qualificado e exclui descontos especiais/ revendedores/legado sem origem. Para Metz–Paris, por exemplo, os preços calendários anteriores produzem faixa indicativa de ida do casal €50–58 e volta €80, ou €130–138 se combinados como hipótese ilustrativa; as datas não constituem uma cotação de 2027. Metz–Colmar tem apenas €58 de ida do casal nessa fonte. A integração deve reutilizar o LOG01D e manter lacunas de retorno, não reconstruir seu filtro nem somar alternativas. Fonte: `data/data26b1_fare_references_2026_11.json`, registros por par e respectivas URLs originais.

## 7. Itália

Snapshot R$14.636, dez dias; fonte workbook linha 17. Nenhuma decomposição original em hotéis, comida, ferries, ingressos, traslados ou experiências no snapshot. Não atribuir valores individuais ao agregado. O catálogo `data/italy_honeymoon_research_2027.json` tem referências datadas 15/11 e 06/12: Colosseum €18, Vatican online €25, Pantheon €7 por pessoa, Roma–Salerno €14,90/pessoa/ida, Salerno–Maiori €10/pessoa/ida, Amalfi–Capri €48/pessoa/ida e volta, taxa Capri €5/pessoa. A validade em 2027 não está confirmada; horários publicados para temporada não são disponibilidade individual.

ITA03 `data/italy_housing_references_2027.json` (06/12) contém 26 propriedades em Roma, costa e Nápoles, referências de alimentação, perfis, traslados e lazer. `italy_housing_model.stay_reference` e `prepare_fin03b_inputs` já convertem observações compatíveis em rascunho; não certificam oferta futura nem somam alternativas de uma mesma experiência. Exemplos do ITA03: Acquamarine B&B, Maiori, €85/noite casal, julho/setembro sem ano indicado, café €5/pessoa/dia e taxa anunciada €0,50/pessoa/noite (vigência e teto desconhecidos); Pensione Reale, Maiori, €180–190/noite com café incluído, tabela 01/07–04/10/2026, taxa turística não identificada. Ambos consultados em 06/12/2026, disponibilidade não confirmada. Perfis alimentares ITA03 somam €78, €123 e €184/dia casal antes de ajustes de café incluído; são hipóteses de composição, não custos observados de um dia inteiro. Não somar alternativas nem cobrar café duas vezes.

FIN03B `italy_budget_preview` usa noites de cada hospedagem × €/noite casal, dias × €/dia casal, transportes extras, ingressos adicionais, amostra de bilhetes e provisão restante. Traslados aeroportuários requerem atribuição explícita a Itália ou Passagens; não deduzir passagem aérea sem confirmação. Valores sem hipótese permanecem desconhecidos; provisão restante exige declaração explícita. A confirmação é vinculada ao fingerprint do escopo, distribuição, valores e amostra. `italy_session_scope`, `fin03b_apply_*`, `fin03b_core_draft` e `financial_quote_handoff.revoke_italy_approval` preservam rascunhos compatíveis e revogam aprovação em mudanças pertinentes.

- 10 dias sem hipótese: mantém R$14.636.
- 15 dias sem hipótese: mantém R$14.636; se total permanece 70, temporada cai a 55 dias, podendo reduzir o subtotal apesar de mais Itália. A interface sinaliza duração incompatível.
- 15 dias com hipótese: `flexible_proposal_snapshot` exige 14 noites distribuídas, e `italy_budget_preview` exige inputs e alocação completos; substituição única no modo simulação.
- Alteração costeira, noites, atrações: a amostra muda quando há snapshot e seleções compatíveis; sem snapshot usa amostra ilustrativa do cenário. Atividades com anúncio não automaticamente somado são listadas em cobertura para hipótese complementar.
- Despesas fixas/variáveis demonstráveis na hipótese, não no agregado histórico: hotéis/noites, alimentação/dias, bilhetes selecionados e complementos totais; nenhum fator global 1,5.

O replay inclui distribuição de 10 e 15 dias, mudança de base, redistribuição das noites e ingresso italiano adicionado. Valores sintéticos para hotéis/comida e provisão restante não são estimativas propostas. Não se alterou a etapa italiana de nenhum plano privado.

## 8. Aéreo, urbano, outras despesas, reserva e caução

**Aéreo R$16.920.** Workbook soma cinco células 12–16 em BRL; snapshot rotula casal, não documenta cada trecho, tarifas, bagagem, classe, taxas ou data individual. Hipótese de Brasil–Itália, Itália–região da base e Europa–Brasil é plausível, não comprovação. `ticket_sample` descreve voos entre etapas como verba aérea, mas isso é uma atribuição do modelo de planejamento, não evidência de escopo do preço. LOG02B e pesquisas de aeroportos documentam alternativas logísticas; não converter duração em preço. Prioridade: pesquisar itinerário aéreo representativo do casal com bagagem e conexão depois de definir aeroportos candidatos, sem coleta em massa.

**Urbano R$1.158.** Provisão francesa comum; REC08 tem referência LE MET Liberté €45,90 adulto/mês (tabela 01/07/2025, consulta 14/11/2026, `data/city_market_observations_2026.json`). A referência documental mais recente no mesmo arquivo foi consultada em 28/11/2026, vigência 01/07/2025, cartão SimpliCités €5 indicado separadamente; página de 2024 em conflito €45,30, não tratar como outra tarifa cumulativa. Há referências urbanas documentadas por cidade via `urban_pass_references`; `scenario_urban_reference` só estende mês civil para Nancy/Mulhouse/Strasbourg quando documentado. Metz não tem regra de cobrança comprovada nesse contrato. Passes ou bilhetes devem ser hipóteses de consumo, não somar passe de base e duplicar pernas urbanas. Elegibilidade e vigência futura desconhecidas.

**Outras despesas R$3.700.** Snapshot separa instalação R$1.500 e seguro/taxas R$2.200. Live separa instalação (25), seguro casal (26) e taxas/diversos (27). Não se recuperaram os dois valores individuais live. Internet pode estar incluída na moradia; não imputar automaticamente na instalação. FIN02 permite deduzir parte identificada da provisão de taxas; `scenario_total` valida que a dedução não excede a parcela conhecida. Sem contrato/cotação, risco de escopo sobreposto, não bug provado.

**Reserva R$5.000.** Incluída uma vez no total histórico, em `scenario_total` somente delta da reserva; FIN04A retira somente passeios; ledger/dashboard conferem reserva independente. **Caução:** `compose_budget` preserva `deposit_brl`, fora do subtotal de despesas, e `resources_with_known_deposit_brl` separado. Desconhecida não vira zero. Taxas não reembolsáveis somam à despesa se realmente adicionais; dedução explícita evita dupla contagem. Nenhuma reserva contratada comprovada. O caso sintético de taxa R$300 + caução R$2.000 verifica essa distinção.

## 9. Diagnóstico de mudanças e paridade

Executar `python -m tools.audit_fin06a_financial_traceability` na raiz. O JSON contém ledger por categoria, estados, entradas de referência, fonte, pendências antes/depois, subtotal, parcelas de passeio e cenários italianos. O fixture usa apenas snapshot, catálogo e escolhas sintéticas; sem sessão Streamlit ou serviço remoto. A comparação usa produtores canônicos, não fórmulas de produção duplicadas. Os resultados numéricos abaixo são previsões da inspeção estática, não logs de teste executado.

| Alteração | Antes → depois esperado / comportamento estático | Produtor |
|---|---|---|
| Adicionar Nancy sem atrações | 66.183 → 66.359,40; atividades, cartão e volta a validar | package_cost/FIN04A |
| Incluir Interlaken sem tarifa | subtotal permanece; nova pendência de tarifa/atividades e pernoite | idem |
| Remover Nancy | volta a 66.183; pendência de seleção vazia | idem |
| Adicionar praça gratuita em Nancy | sem delta; free_visits explícito, retira atividades a definir | idem |
| Adicionar atração desconhecida | sem delta; pendência de ingresso | idem |
| Cité du Train em Mulhouse | +R$201,60; remoção faz inverso; tarifa ainda desconhecida | idem |
| Mudar base para Strasbourg | tarifa de Nancy depende da matriz; demais provisões comuns inalteradas | itinerary_cost_basis/package_cost |
| Aumentar total para 75 | 65 dias na base; supermercado, aluguel, restaurantes, urbano proporcionais | scenario_total |
| Aumentar Itália a 15 mantendo total | 55 dias na base; Itália não cresce sem hipótese | scenario_total |
| Injetar hipótese FIN03B elegível | substitui só a Itália, com ledger compatível | italy_budget_preview/scenario_total |
| Injetar hipótese mensal | R$8.053,50 ou R$8.190 para hipótese €650; não altera outras rubricas | scenario_total/FIN02 |
| Alterar FX de passeios | Nancy +R$28 se 6,30→7,30; BRL históricos inalterados | route_budget_projection |
| Reprecificar FX histórico explicitamente | altera quatro parcelas EUR herdadas; não aérea, reserva, Itália histórica | scenario_total |
| Alterar meta | nenhuma alteração de custo, apenas diferença comparativa | route_budget_projection |
| Organizar Nancy em data | sem alteração de preço; escopo de hipótese FIN04A pode ser invalidado | outing_hypothesis_scope |
| Agrupar passeios | sem cálculo de economia: produtor não recebe grupo; cobra por destino | package_cost |
| Preferência obrigatória apenas | fora dos custos até seleção em packages/visitas flexíveis | selected_rows |

### Consumidores

| Consumidor | Caminho | Semântica |
|---|---|---|
| Visão financeira / detalhes | budget_sections_ui → render_route_budget → itinerary_projection_inputs | Atual, histórico ajustado + parcelas conhecidas de passeios |
| Referência histórica (expansor) | official_budget_for_plan | Duração histórica + verba herdada + excedente conhecido |
| Cotações | financial_quotes_ui → current_itinerary_projection; hipótese de referência encaminhada à simulação | Mesmo subtotal padrão; comparação de hipótese não é contratação |
| Simulações | app → scenario_total → compose_budget → render_route_budget | Alternativa explícita, com origem, FX e duração possivelmente diferentes |
| FIN05C | compare_route_estimates | Compara dois ledgers; não calcula tarifa nem declara economia confirmada |
| REC08 | project_economics → compare_stay_scenarios | Cesta específica e hipóteses independentes, não aplicada ao orçamento |
| Planejar | `ux121_overview_ui.render_overview` → `itinerary_flow_ui._compact_budget` → `current_itinerary_projection` | Mesmo produtor padrão da Visão financeira; validar paridade visual integrada com testes existentes |

A Visão financeira e os detalhes compartilham o produtor, porém o modo padrão não inclui hipótese local/italiana aprovada apenas em simulação. Não classificar a diferença como erro de soma. Comparação de duas execuções independentes do mesmo fixture deve ter delta zero (consistência de modelo, não paridade de UI); não comparar cestas, dias ou FX distintos como se fossem equivalentes. A memória do cálculo histórico é separada da estimativa do roteiro. Uma verificação runtime de todas as telas exige CI/AppTest; não está demonstrada apenas pela inspeção.

### Rodada final: operações canônicas e paridade

`planning_session.commit_undated_destinations`, `commit_outing` e `delete_outing` delegam às operações canônicas de `itinerary_flow_model` (diretamente ou por UX45). O novo replay utiliza `add_undated_choices`, `upsert_choice`, `remove_choice`, compara revisão, pacotes, visitas, IDs canônicos, seleção e pendências. Destino sem atrações é metadata-only em flexible_visits; não necessita pacote vazio. A inclusão/remoção de atração sincroniza packages e flexible_visits na mesma revisão. A remoção limpa também assignments do destino. O teste direto de assignments continua diagnóstico isolado, não comprova a jornada de agendamento.

Minha lista usa `ux502_destination_interests_model` e `ux502_interests` na sessão, não mandatory_destinations. O replay usa `set_interest(empty_interests(), ...)` com descoberta versionada, conserva Nancy desejada antes, durante e depois da inclusão no TripPlan, e verifica que a lista não foi alterada. A preferência obrigatória é cenário separado.

O AppTest reutiliza o padrão de CONS01 e renderiza `_compact_budget`, `render_budget_summary`, `render_budget_details`, `_render_housing` e `render_route_budget` com o mesmo fixture público (Metz, 10+60, cinco destinos, Cité du Train, FX 6,30/7,10, snapshot 70k, sem hipóteses locais). Em Simulações, usa o renderer real com result/composition equivalentes ao padrão; não aciona o formulário completo da app ou a jornada de confirmação de hipóteses. Cotações exibe somente a provisão de aluguel. O editor de cotações privadas no detalhamento é isolado por patch; os cálculos e renderizadores não são substituídos. A quantidade de destinos é verificada no fixture e no ledger, não inventada como métrica de Cotações.

| Consumidor | Métrica observada (AppTest) | Escopo |
|---|---:|---|
| Planejar | R$66.986,88 | Subtotal, 5 destinos |
| Visão financeira | R$66.986,88 | Subtotal, 5 destinos |
| Simulações | R$66.986,88 | Subtotal, entradas equivalentes do renderer |
| Memória de cálculo atual | R$66.986,88 | Subtotal |
| Memória histórica | R$69.683,00 | Provisão original, sem excedente; não forçar igualdade |
| Cotações | R$10.937,00 | Aluguel apenas, não subtotal |

### Duração italiana isolada

| Cenário | Itália / temporada / total (dias) | Hipótese | Comportamento confirmado |
|---|---|---|---|
| Original | 10 / 60 / 70 | Histórica | Base de comparação |
| Redistribuição | 15 / 55 / 70 | Histórica | Itália fixa, quatro parcelas europeias proporcionais |
| Redistribuição | 15 / 55 / 70 | FIN03B elegível injetada | Substituição Itália sem mudar parcelas europeias |
| Ampliação | 15 / 60 / 75 | Histórica | Itália fixa; parcelas europeias e subtotal iguais ao original |
| Ampliação | 15 / 60 / 75 | FIN03B elegível injetada | Substituição Itália; temporada preservada |

A hipótese sintética dos 15 dias usa 14 noites e os mesmos valores manuais em ambos os casos. É uma validação de cálculo, não preço futuro. O teste exige igualdade das parcelas europeias com e sem substituição no mesmo período; o valor adicional da Itália decorre do cálculo FIN03B, não de 50% de acréscimo.

### Níveis de evidência de adoção

| Nível | Evidência |
|---|---|
| Substituição matemática | `custom` chama scenario_total, compose_budget, route_budget_projection; não confirma nada em UI |
| Elegibilidade | italy_budget_preview valida inputs/escopo; FIN02 housing_finance_hypothesis valida condições da janela |
| Adoção funcional | Regressões FIN02/FIN03B/FIN05D; confirmação e passagem explícitas nos contratos da simulação |
| Continuidade | FIN05D testa escopo de plano, cidade, janela, identidade, revisão de entradas e revogação de aprovação |
| Orçamento principal | Não implementado: Planejar, Visão e aluguel atual de Cotações continuam com provisões padrão |

O campo de relatório `italy_hypothesis_adopted` é a nomenclatura do produtor, não evidência de confirmação pelo usuário no replay. Não persistir hipótese nesta etapa.

## 10. Matriz de aproveitamento e atualidade

| Informação existente | Data/escopo | Uso atual | Ação / limitação |
|---|---|---|---|
| Workbook/snapshot | snapshot 14/11, pesquisa individual não identificada | Provisões gerais | **Revisar** unidades e rótulos, separar sync de pesquisa |
| REC08 cesta €137,06/semana | 14/11, casal comum | Comparação | **Integrar/revisar** frequência e dia/noite; não preço local |
| Round2 jantar Metz €60 | 14/11, fonte secundária | Contexto, não agregado revisado | **Manter como referência/atualizar** em finalistas |
| FIN02/REC08 moradia | 15/11 a 03/12 nos exemplos | Opções e hipótese local explícita | **Reutilizar/integrar** escopo, encargos, janela; não auto-selecionar mínimo |
| Urbano local | 2025–2026, tarifa por adulto | REC08 | **Integrar** apenas produto e vigência conhecidos; pesquisar frequência |
| ITA03 26 propriedades | 06/12, observações de hotel, alimentação e traslados | Suporte FIN03B | **Reutilizar/integrar** hipótese revisada e seleção atual |
| Tarifas Itália | 15/11–06/12, unidades por pessoa | FIN03B com amostra | **Reutilizar** apenas amostra compatível, atualizar na época |
| Passeios matriz / atrações | 14–28/11 nos exemplos | FIN04A | **Reutilizar/revisar** retornos, desconto e fontes |
| DATA26B/B1/REC08/LOG01D | datas por registro | Comparação/pesquisa | **Integrar** tarifas efetivamente equivalentes; sem transformar horários em preços |
| Aéreo | workbook agregado histórico | Provisão | **Revisar/pesquisar** trechos e bagagem |
| Reserva/caução | hipótese/condição | ledger FIN03A | **Reutilizar**, não são ambas despesas |

Consulta e período de validade são distintos. Preços de atrações e passes publicados podem orientar hipóteses; aluguel e passagem dependem de janela e condições. Não aplicar expiração arbitrária por idade. Não foi feita consulta externa às páginas originais nesta etapa.

## 11. Achados e riscos

- **Limitação confirmada — material:** a duração italiana pode crescer e a verba italiana permanecer fixa; a redução de temporada pode diminuir o subtotal. Existe aviso e FIN03B; não é erro matemático.
- **Limitação confirmada — material:** mudar base francesa mantém moradia, alimentação e urbano históricos comuns; as pesquisas locais não são automaticamente adotadas.
- **Limitação confirmada:** adoção de FIN02/FIN03B é de simulação/sessão, não automaticamente do orçamento padrão. Cotações privadas não são despesas contratadas.
- **Limitação confirmada:** cobertura de passeios parcial, retorno ilustrativo, novas tarifas não automaticamente integradas; agrupamentos/datas não são preços.
- **Risco:** desconhecemos escopo de voos entre etapas, instalação, seguro/taxas e Itália agregada. Não afirmar dupla contabilização sem evidência.
- **Risco:** usar preço mensal proporcional como condição de contrato, ou amostra secundária de restaurante como média. FIN02/REC08 já possuem proteções, mas premissas devem permanecer explícitas.
- **Risco UX:** centavos e subtotal baixo podem parecer preço fechado mesmo com avisos. FIN06D deve evidenciar quantias conhecidas, provisões e pendências.
- **Proteções confirmadas no código:** reserva única, caução separada, dedução de taxas limitada, moedas convertidas uma vez, preços desconhecidos com pendências, gratuidade explícita, metas após cálculo, reconciliação sem inventar rubricas. Snapshot 60k contém diferença conhecida de R$1 documentada em FIN03A; não é despesa.
- **Bugs comprovados:** nenhum bug novo de cálculo demonstrado por execução nesta versão inicial. Lacunas de fundamento e integração não devem ser registradas como defeitos corrigidos. CI e diagnóstico runtime confirmaram o replay no commit indicado na seção 13.

## 12. Priorização e próximos PRs (não implementados aqui)

| Prioridade | Pesquisa/integração | Decisão |
|---|---|---|
| P1 | Hipóteses FIN02/FIN03B compatíveis no produtor compartilhado; não promover simulação automaticamente | Estimativa real do roteiro |
| P1 | Moradia inteira em bases finalistas: custo total da janela, encargos e condições de dois meses | Base e duração |
| P1 | Cesta semanal, refeições fora/cafés e consumo durante passeios; fonte existente primeiro | Orçamento de vida remota |
| P1 | Reutilizar ITA03 por noites e base, incluindo taxas, alimentação, traslados | Lua de mel |
| P1 | Tarifa dos destinos escolhidos e pernoites relevantes; aproveitar REC08/LOG | Roteiro e fim de semana |
| P1 | Passagens do casal multidestinos e bagagem; definir escopo antes de pesquisar | Total e aeroportos |
| P2 | Passe urbano adequado, seguro/instalação/taxas | Ajustes de base e cobertura |
| P3 | Demais destinos, restaurantes e preços de todas as 34 bases | Somente se afetarem finalistas |

**FIN06B:** reutilizar `scenario_total`, FIN03A, FIN04A, FIN02, FIN03B, escopos de adoção e projeção canônica. Distinguir referência histórica de estimativa atual. Definir explicitamente adoção/invalidação e consumidores; não transformar comparação em alteração do TripPlan. Criar testes de paridade, preservar não seleção, desconhecidos, reserva e dedução de taxas. Não mascarar ausência de preços com valor de uma alternativa.

**FIN06C:** fundamentar categorias de maior impacto usando primeiro evidências existentes; pesquisa direcionada de ofertas equivalentes para finalistas, cesta alimentar por consumo, Itália, tarifas dos destinos selecionados e trechos aéreos. Registrar fonte, consulta, validade, unidade, viajantes, inclusões, FX e lacunas. Não coletar preços indiscriminadamente, nem tentar prever setembro de 2027 com exatidão.

**FIN06D:** expor categoria, fonte e data de consulta, período, hipótese aplicada, unidade, componentes, lacunas e diferenças de alternativas comparáveis. Separar despesas, reserva e necessidade de caixa. Não exibir score financeiro inventado, margem garantida ou zeros falsos.

### Backlog de integração orientado a contratos

| Informação existente | Contrato reutilizável | Limitação | Próxima ação | PR |
|---|---|---|---|---|
| Cesta alimentar comum | REC08 project_economics, planning_entries | Cesta sem itens e dias/noites diferentes | Tornar frequência e unidade explícitas; pesquisar somente lacunas da cesta real | FIN06B/C |
| Refeições locais | REC08 scenario_dining_references | Secundárias sem agregado supported | Validar amostras de finalistas e hábitos, sem inferir média | FIN06C |
| Moradia | FIN02 housing_finance_hypothesis, FIN05D handoff | Adoção na simulação; ofertas não garantidas | Reavaliar janela, casal, unidade, taxas/utilidades/caução; trabalho remoto; não escolher mínimo | FIN06B/C |
| Itália | ITA03 prepare_fin03b_inputs, FIN03B preview e fingerprint | Referências históricas, seleção e duração condicionais | Uma opção por noite; café/taxa/traslados e cobertura; atualizar apenas ausências materiais | FIN06B/C |
| Passeios | REC08 _rail, LOG01D project_fare_planning, catálogo atrações | Sentidos independentes, desconto/retorno incertos | Reusar referências elegíveis com unidades e condições; completar retorno/última milha/pernoite dos escolhidos | FIN06B/C |
| Aéreo | Workbook e LOG02B | Agregado e logística sem tarifa | Confirmar trechos/bagagem, depois cotar amostras multidestinos | FIN06C |
| Urbano e demais | REC08 urban_pass_references, FIN03A | Cobrança e vigência incompletas | Verificar produto, frequência, seguro e encargos apenas se materiais | FIN06C |

FIN06B deve usar o produtor compartilhado e o ciclo de vida já existente: hipótese explicitamente selecionada, compatibilidade de fonte/unidade/moeda/escopo, revisão pelo usuário, composição e reavaliação. Mudanças de base/janela/duração invalidam moradia; Itália deve revalidar noites, distribuição, atrações, alocação aeroportuária e valores; passeios reavaliam destino, datas, grupos, retorno, desconto e FX. Planejar, Visão, memória atual, Cotações e a comparação devem consumir a mesma projeção corrente sob premissas equivalentes; a referência histórica permanece separada. Preferir estado de sessão existente inicialmente; persistência só se houver requisito de continuidade entre sessões/planos e contrato de migração aprovado. Não criar schema por antecipação.

FIN06C: reutilizável agora = ingressos identificados e referências documentadas; exige adaptação = cesta/hipóteses locais, tarifas direcionais e ITA03; exige atualização = ofertas e condições de finalistas; inexistente/não confirmado = cotações aéreas completas, retornos/encargos específicos. Priorizar moradia, alimentação, Itália, aéreo, passeios escolhidos, urbano e demais; não pesquisar todas as 34 bases nem refinar preço sem efeito decisório.

## 13. Reprodução e aceite

```sh
python -m tools.audit_fin06a_financial_traceability
python -m unittest tests.test_fin06a_financial_traceability
```

Reutilizar regressões `test_unified_budget`, `test_drive_sync`, `test_fin02_housing_finance`, `test_fin03a_budget_composition`, `test_fin03b_italy_budget`, `test_fin04a_route_budget`, `test_fin05a_financial_dashboard`, `test_fin05c_financial_comparison`, `test_fin05d_quote_journey`, `test_rec08_economic_comparison`, `test_cons01_cross_screen_consistency` e a CI existente `.github/workflows/validate.yml` (contratos, syntax, reachability e quatro shards unittest com receipts). Nenhuma alteração produtiva nem novo schema. O replay não substitui testes de UI ou validação documental das fontes.

O novo teste `test_cli_executed_and_diagnostic_receipt` executa o comando CLI em subprocesso, analisa JSON e imprime `FIN06A_CLI_OBSERVED` com valores, destinos, grupos e pendências. O AppTest imprime `FIN06A_UI_OBSERVED` após verificar métricas reais. Esses markers pertencem aos logs do shard, não são logs fabricados nesta documentação.

**Execução anterior verificada:** GitHub Actions run [48046973444](https://github.com/clevertondecker/europe-trip/actions/runs/48046973444), HEAD 406a41c, conclusão success. A execução anterior não valida a rodada final. A execução local não está disponível neste ambiente (DNS do GitHub indisponível); os comandos e testes são executados na CI existente, sem alterar a workflow. A rodada ampliada foi executada e seus receipts são transcritos a seguir.

**Pendências de aceite:** validar CI do HEAD exclusivamente documental final; confirmar os rótulos/unidades históricos do workbook se houver acesso autorizado, sem exportar dados privados. A origem individual de preços antigos permanece desconhecida. Não afirmar que a captura privada foi reproduzida exatamente. Manter PR draft, sem merge.


### 14. Resultados efetivamente executados — rodada final

**Fonte:** snapshot versionado 14/11/2026, cenário 70k, fixture público sintético; FX EUR 6,30 e CHF 7,10, nenhum workbook/roteiro privado. **Commit executado:** `f127bd9c1c3e345530c1c6262b36860953886106`. **CI:** [48048643849](https://github.com/clevertondecker/europe-trip/actions/runs/48048643849), conclusão success, checks e validate aprovados; quatro shards com 628, 544, 585 e 589 testes executados, respectivamente (2.346 testes ao todo). [Log shard 3](https://github.com/clevertondecker/europe-trip/actions/runs/48048643849/job/147416514308) contém oito testes FIN06A aprovados e markers `FIN06A_CLI_OBSERVED` e `FIN06A_UI_OBSERVED`. CLI executado por subprocesso Python conforme seção 13; regressões executadas pela descoberta completa unittest. Não se afirma execução local.

| Operação canônica / cenário | Esperado (BRL) | Observado (BRL) | Pendências de passeio antes → depois |
|---|---:|---:|---|
| Roteiro vazio | 66.183,00 | 66.183,00 | Não selecionado (1 aviso) |
| Incluir Nancy | 66.359,40 | 66.359,40 | 1 → 2: atividades, retorno/última milha |
| Incluir Interlaken sem tarifa | 66.359,40 | 66.359,40 | 2 → 5: acrescem atividades, transporte e pernoite |
| Incluir Mulhouse | 66.359,40 | 66.359,40 | 5 → 7: atividades e transporte de Mulhouse |
| Selecionar Cité du Train | 66.561,00 | 66.561,00 | 7 → 6: atividade de Mulhouse definida; transporte pendente |
| Retirar ingresso | 66.359,40 | 66.359,40 | 6 → 7: atividade de Mulhouse volta a definir |
| Retirar todos os destinos | 66.183,00 | 66.183,00 | 7 → 1: nenhum passeio selecionado |
| Mudar somente meta de 60k para 70k | 66.359,40 | 66.359,40 | 2 → 2 |

As operações confirmaram revisões sucessivas, sincronia packages/flexible_visits, IDs canônicos e manutenção de Nancy em Minha lista após remoção do roteiro. Sem divergência entre valores esperados e observados. Pendência desconhecida não é tarifa zero; o aviso de seleção vazia não é despesa. Em todos esses casos permanecem seis pendências gerais: validade 2027, aéreo/seguro/diversos, Itália histórica, encargos de moradia, cobertura complementar de passeios e caução.

| Itália / temporada / total | Hipótese | Itália (BRL) | Moradia | Alimentação | Urbano | Subtotal |
|---|---|---:|---:|---:|---:|---:|---:|
| 10/60/70 | Histórica | 14.636,00 | 10.937,00 | 13.832,00 | 1.158,00 | 66.183,00 |
| 15/55/70 | Histórica | 14.636,00 | 10.025,58 | 12.679,34 | 1.061,50 | 64.022,42 |
| 15/55/70 | FIN03B injetada | 21.059,64 | 10.025,58 | 12.679,34 | 1.061,50 | 70.446,06 |
| 15/60/75 | Histórica | 14.636,00 | 10.937,00 | 13.832,00 | 1.158,00 | 66.183,00 |
| 15/60/75 | FIN03B injetada | 21.059,64 | 10.937,00 | 13.832,00 | 1.158,00 | 72.606,64 |

Valores acima observados no CLI. As invariantes esperadas foram aprovadas: redistribuição reduz provisões europeias em R$2.160,58; ampliação sem hipótese mantém subtotal; substituição italiana incrementa R$6.423,64 nos dois cenários de 15 dias. Não é previsão de preço. Sem hipótese há uma pendência adicional explícita de duração incompatível (7 gerais); com hipótese há 9 gerais, incluindo validar hospedagem/taxas/alimentação, deslocamentos e atividades. Em todos os cinco cenários, nenhum passeio europeu foi selecionado; permanece o aviso correspondente. Aéreo, reserva e outras despesas permanecem invariantes.

| Consumidor | Esperado | Observado no AppTest | Destinos do fixture | Premissas / resultado |
|---|---:|---:|---:|---|
| Planejar | 66.986,88 | 66.986,88 | 5 | Equivalentes; passou |
| Visão financeira | 66.986,88 | 66.986,88 | 5 | Equivalentes; passou |
| Simulações (renderer) | 66.986,88 | 66.986,88 | 5 | Equivalentes; passou |
| Memória atual | 66.986,88 | 66.986,88 | 5 | Equivalentes; passou |
| Cotações | 10.937,00 | 10.937,00 | 5 | Somente aluguel; passou |
| Memória histórica | 69.683,00 | 69.683,00 | 5 | Escopo histórico distinto; diferença esperada |

O subtotal da cesta de paridade contém R$803,88 de passeios conhecidos (Nancy, Strasbourg, Cité du Train) e não é preço completo dos cinco destinos. AppTest verificou métricas dos renderizadores reais; não percorreu o formulário completo de Simulações, nem confirmou adoção de hipóteses na UI ou acessou cotações privadas. As regressões FIN02, FIN03B, FIN04A, FIN05A/C/D e CONS01 participam da suite integral; nenhuma modificação produtiva foi realizada. Não foi comprovada inconsistência de soma sob premissas equivalentes. As limitações de integração permanecem para FIN06B; FIN06C depende das lacunas após reaproveitamento. A precisão dos preços históricos e a cobertura 2027 não foram certificadas.

**Conclusão de aceite:** evidências de cálculo e renderização registradas; pronto para revisão final após a CI da consolidação documental. Manter draft e não realizar merge sem autorização.
