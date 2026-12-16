# DOC02C1 — baseline e auditoria de contratos logísticos

## 1. Base e protocolo
Base congelada `3780b695a75a44290296b25e40e47e44938bf7ab` (DOC02A/B integrada). PR #489, draft. Política vigente preservada. Recorte dirigido, não inventário exaustivo de todos os documentos DATA/LOG/REC. Foram realizadas leituras preliminares de política, produtores, prompts, auditorias e nomes de testes; depois os 42 acessos abaixo foram efetivamente requisitados ao conector GitHub, com intervalos fixados e bytes UTF-8 do texto retornado (não tamanho integral do blob). Intervalos podem exceder fim do arquivo; conector devolve apenas conteúdo existente. Todos os SHAs verificados na árvore completa da base. Sem consultas externas, leitura privada, execução local de testes ou revalidação de operação de transporte. Nenhuma falha nas 42 consultas medidas.

A seleção é dirigida pelo mesmo avaliador que estudou as fontes e o plano; não é replay independente ou contexto fresco. Leituras exploratórias anteriores não contabilizadas. Repetições de AGENTS, política e índice contam por tarefa, não como arquivos únicos. Pós deve manter os acessos de código/teste fixos (se base funcional congelada), contar AGENTS em todas as tarefas e preservar leitura obrigatória da política onde pertinente. Índice somente quando necessário. Sem inferir consumo de tokens, latência ou desempenho real do agente. Medir pós antes de decidir benefício; não alterar gabarito para facilitar comparação.

| Tarefa | Documentação (n/bytes) | Código (n/bytes) | Testes (n/bytes) | Total |
|---|---:|---:|---:|---:|
| L1 | 3 / 9255 | 3 / 16392 | 3 / 10752 | 36399 |
| L2 | 6 / 32592 | 2 / 9289 | 2 / 7418 | 49299 |
| L3 | 5 / 32168 | 4 / 16018 | 2 / 9619 | 57805 |
| L4 | 6 / 38119 | 3 / 15020 | 3 / 12699 | 65838 |
| Total | 20 / 112134 | 12 / 56719 | 10 / 40488 | 209341 |

## 2. Registro reproduzível dos acessos
d = documentação, c = código, t = testes. Todos os caminhos na base acima.

| Tarefa | Tipo | Caminho | Linhas pedidas | SHA blob | Bytes |
|---|---|---|---|---|---:|
| L1 | d | `AGENTS.md` | 1–100 | `c268623688b4668d6d9409c604c42aefca157ba9` | 2594 |
| L1 | d | `docs/POLITICA_CONECTIVIDADE_HABITUAL.md` | 1–100 | `9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389` | 3288 |
| L1 | d | `docs/LOGISTICS_COMPONENT_BACKLOG_CONTRACT.md` | 1–100 | `8d347245e791ce6b69932b66f45612342891909f` | 3373 |
| L1 | c | `rail_temporal_contract.py` | 47–120 | `924ad5662c81005ca12d25bd607c7ff030908177` | 3424 |
| L1 | c | `rail_transfer_contract.py` | 13–90 | `d29913fb8a68aef3132c97ca97957f893d83e1bb` | 3446 |
| L1 | c | `weekend_return_validation_model.py` | 33–190 | `fe360e0f129516fbf2fe8408e8fed94737e3ccaa` | 9522 |
| L1 | t | `tests/test_weekend_return_validation_model.py` | 33–149 | `58dd7526603b8832b256cfa907e8b542da2219cb` | 6288 |
| L1 | t | `tests/test_rail_temporal_contract.py` | 8–60 | `2bab07ae7a3c68c488fba1b2417627defc938508` | 2463 |
| L1 | t | `tests/test_rail_transfer_contract.py` | 14–60 | `a45482ae247f257a7f14de49d5f9cd37b6d8cc5b` | 2001 |
| L2 | d | `AGENTS.md` | 1–100 | `c268623688b4668d6d9409c604c42aefca157ba9` | 2594 |
| L2 | d | `docs/POLITICA_CONECTIVIDADE_HABITUAL.md` | 1–100 | `9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389` | 3288 |
| L2 | d | `docs/audits/DATA61A_EVIDENCE_INTEGRITY.md` | 1–100 | `0d39dab7f76cd895b4569580d11073bb7f81f213` | 2538 |
| L2 | d | `docs/audits/DATA62_DIRECT_RECOVERY.md` | 1–100 | `ebc523b747a838a0b6aa5acfe5b935d4f6b073a5` | 7801 |
| L2 | d | `docs/audits/DATA63_PRIORITY_BASES.md` | 1–100 | `c427144c9d04b546654298bbbe988b13a3780dce` | 11253 |
| L2 | d | `docs/audits/REC11B_EVIDENCE_LEVELS.md` | 1–100 | `0c0662fcdabddd2a8e8db6b2b04421296e05669f` | 5118 |
| L2 | c | `rec06_base_research_model.py` | 287–355 | `0c0c47c1d8c93b15f7b05c8453942f8101f94265` | 3851 |
| L2 | c | `rail_component_contract.py` | 118–208 | `3d5e50f3fe62b4b3bd5ecc1b6920ec38493ab0c4` | 5438 |
| L2 | t | `tests/test_data61a_integrity.py` | 1–60 | `45e0fe5694c97de2418cd6679ea28ad96bf3c748` | 2418 |
| L2 | t | `tests/test_rec11b_evidence_levels.py` | 51–131 | `b81ad5c1a82d85cbd15253d1c7b4314a18bad366` | 5000 |
| L3 | d | `AGENTS.md` | 1–100 | `c268623688b4668d6d9409c604c42aefca157ba9` | 2594 |
| L3 | d | `docs/INDEX_VIGENTE_HISTORICO.md` | 1–400 | `7e41db1e62660122f6c7df8d48ccbeec88f39a4c` | 14024 |
| L3 | d | `docs/audits/LOG01B_SHARED_RESOLUTION.md` | 1–100 | `c23c4968791df8f901bc7c4863fdb4c82dfa76fb` | 6797 |
| L3 | d | `docs/audits/LOG01C2_PLANNING.md` | 1–100 | `17adc0218680b8e0c59eb59372ec7b0b7685b55a` | 3635 |
| L3 | d | `docs/audits/REC11B_EVIDENCE_LEVELS.md` | 1–100 | `0c0662fcdabddd2a8e8db6b2b04421296e05669f` | 5118 |
| L3 | c | `base_change_model.py` | 51–101 | `3c3f936ce33d25936d346041f0108fbc514bc0e2` | 2508 |
| L3 | c | `rail_pair_projection_model.py` | 1–160 | `90515eccde7dbea45b7d188041f3db6a76e61878` | 6490 |
| L3 | c | `rec10_recommendation_policy.py` | 30–100 | `171e39be79b5e1302cf88c6be1c551fb8d5f0a10` | 3246 |
| L3 | c | `rec11_evidence_model.py` | 193–270 | `215d042dd2d573e22e6248ebe7e3308eae89aced` | 3774 |
| L3 | t | `tests/test_log01b_shared_resolution.py` | 124–205 | `9660ac511e1892d85d8a1798e38d4d82db560b22` | 5062 |
| L3 | t | `tests/test_log01c2_planning.py` | 99–173 | `e47f2c5488fa324fbf088912f538bf08ba1ecd49` | 4557 |
| L4 | d | `AGENTS.md` | 1–100 | `c268623688b4668d6d9409c604c42aefca157ba9` | 2594 |
| L4 | d | `docs/INDEX_VIGENTE_HISTORICO.md` | 1–400 | `7e41db1e62660122f6c7df8d48ccbeec88f39a4c` | 14024 |
| L4 | d | `docs/prompts/LOG02B1_AIRPORT_ACCESS.md` | 1–100 | `58ad8088e40027d5a9555b527c6d704a90765f8d` | 8349 |
| L4 | d | `docs/prompts/LOG02B2_CONNECTIVITY.md` | 1–100 | `4da5839d8d20c115ac39854e4a290a4dd7a3a4d8` | 5938 |
| L4 | d | `docs/prompts/LOG02B3_COMPARISON_INTEGRATION.md` | 1–100 | `77ed50a9c19c47f2a5f14c25da16464ad72f810c` | 3014 |
| L4 | d | `docs/audits/LOG01D_FARE_EVIDENCE_PLANNING.md` | 1–100 | `1947409f5bb0eca7d309bbca867d93ae9990eafb` | 4200 |
| L4 | c | `log01d_fare_planning_model.py` | 208–300 | `b7f6bd18743eebfa3ce931d750925a9aac267ca9` | 5489 |
| L4 | c | `log02b3_connectivity_ui.py` | 29–188 | `c7fd144a1291731be5b44cff20460404bfd5a9bd` | 7632 |
| L4 | c | `data8_local_access_model.py` | 70–110 | `ed48463e1ee5c11e6286954ea5668a3746fe4aa0` | 1899 |
| L4 | t | `tests/test_log01d_fare_planning.py` | 45–118 | `26c96b6c8057a6e5863e677bb7fe633c711f23e5` | 5148 |
| L4 | t | `tests/test_log02b1_airport_inventory.py` | 36–114 | `08094a9f471c1e92fc37b1d957547d8973041411` | 4489 |
| L4 | t | `tests/test_log02b2_connectivity.py` | 30–75 | `f7cafe2b43e01a04c683627d1d2816f5a6aa96bc` | 3062 |

## 3. Gabarito dirigido — revisão inicial das 16 regras
As referências de teste abaixo foram localizadas no código; nomes de testes e partes relevantes lidos, não execução nesta rodada. As quatro perguntas do plano permanecem fixas. A cobertura semântica completa do gabarito ainda deve ser revisada antes da consolidação.

| Item | Regra/autoridade verificável | Teste ou evidência |
|---|---|---|
| L1.1 | validate_service_leg e weekend_roundtrip_evidence: par invertido compatível, fonte HTTPS, IDs de estações, sem deduzir volta; rail_evidence_unified_model.route_evidence preserva observações | test_weekend_return_validation_model: test_missing_leg, test_direction_calendar_station_and_order |
| L1.2 | normalize_service_instants L47+: offset explícito, ordem UTC, validação IANA se fornecido, legado HH:MM sem offset local_clock_only, não inventar data noturna | test_rail_temporal_contract: test_crosses_midnight_without_arrival_date_not_inferred, test_dst_fall_back_same_wall_hour_with_different_offsets |
| L1.3 | normalize_transfers e validate_transfer_chain: contagem/legado, detalhes quando exigidos, fonte, IDs e cronologia; não garantia de conexão | test_rail_transfer_contract; test_weekend_return_validation_model.test_transfer_chain_and_positive_time |
| L1.4 | weekend_roundtrip_evidence exige dois sentidos, calendário de cada amostra, fim de semana, acesso em ambos os sentidos e janela/visita; inclusive sábado→domingo coerente; resultado histórico não confirma outing_feasible/valid_for_2027 | test_weekend_return_validation_model.test_never_claims_future_viability_from_documents, test_both_last_mile_directions_are_required, test_saturday_outbound_sunday_return_is_valid_historical_pair |
| L2.1 | Política habitual aprovada, restrição pontual fora da viagem não veto isolado, sem afirmar circulação; DATA61A preserva Kehl nominal | test_data61a_integrity.test_temporary_restriction_does_not_remove_nominal_connectivity |
| L2.2 | DATA61A/62/63: extratos e hashes, calendário/permissões/clocks/IDs, distinguir coleta de replay e aprovação; não republicar backup privado; compactação não é feed integral | test_data61a_integrity.test_source_extract_hashes; revisar validadores e replay DATA62/63 |
| L2.3 | source_crosscheck_pending; validate_official_multimodal; REC11 fonte selecionada; DATA62 mesmo operador não independente, coincidência de relógio não prova serviço; DATA63 ônibus substitutivo não trem mesmo com route_type=2 | test_rec11b_evidence_levels.test_exact_service_requires_same_sample_and_station; test_rec11d_pilots (revisão adicional) |
| L2.4 | build_component_records: par único, categorias e estados independentes, local sem tempo ferroviário, fonte selecionada, não modificar precedência; DATA/BASE snapshots conservam denominador | test_rail_component_contract_review (revisão adicional); BASE04B/LOG01A histórico |
| L3.1 | planning_route_reference(s), pair_projection_row, selected_duration; preserva chaves públicas e alias explícito, fonte/data da duração, não metadata alheia; opt-out para reprodução histórica | test_log01b_shared_resolution.test_four_actual_luxembourg_pairs_and_legacy_contract, test_real_batch_and_unit_parity_and_baseline |
| L3.2 | usable_time e select_integral_option: qualificação histórica/indicativa não disputada, integral separado com validação, minutos positivos inteiros na seleção; local separado | test_log01b_shared_resolution.test_integral_modality_is_not_a_rail_minimum; test_rec10_recommendation_qualification (revisão adicional) |
| L3.3 | classify_evidence/evidence_purposes: A direto exato independente; B direto oficial íntegro sem independência, ou official_dated_multimodal validado; composição nominal C, contrato conflitante/pending D, local separado. B multimodal não amostra ferroviária. Diagnóstico não novo veto/ranking | test_rec11b_evidence_levels.test_exact_service_requires_same_sample_and_station, test_diagnostic_failure_cannot_interrupt_recommendation; REC11D |
| L3.4 | LOG01C2: referência ferroviária qualificada opt-in, integral não passa filtro rail nem rascunho de um dia; aprovação explícita e não mutação; limite editorial de 420 min exige confirmar produtor vigente | test_log01c2_planning.test_real_research_draft_and_explicit_approval, test_integral_candidate_does_not_pass_rail_limit_or_day_guard; revisar consumidores atuais |
| L4.1 | LOG02B1/B2 e dq21_travel_model: aeroporto BSL/MLH/EAP único, direção e endpoints, serviço, amostra e composição não sincronizada, rota/anúncio aéreo separado | test_log02b1_airport_inventory.test_pilot_preserved_and_alias_not_duplicated, test_reject_invalid_catalog_sources_samples_and_composed_totals; test_log02b2_connectivity.test_announced_not_current_and_legacy_preserved |
| L4.2 | dq20 compare_airport_access, data8 local_access_scenario, last mile efetiva em ambos sentidos; não porta a porta nem caminhada editorial como prova | test_data8_local_access_model e test_attraction_last_mile_model (revisão adicional); LOG02B1 |
| L4.3 | LOG01D directional fares, calendário observado precede desde legado qualificado, faixa de anúncios não bilhete selecionado, condição explícita, dois adultos por direção, sem retorno inferido | test_log01d_fare_planning.test_direction_and_precedence, test_products_are_alternatives |
| L4.4 | LOG01D pares de escopo equivalente, grupos incertos não somados, local só interurbano não aplicável; LOG02B3 referências de só ida e provisão preservada; FINANCIAL_CONTRACT rege ledger | test_log01d_fare_planning.test_pair_partial_local_and_grouping, test_data47e_and_log01d_coexist_in_comparison; test_log02b3_connectivity_ui (revisão adicional) |

## 4. Disposições iniciais de fontes e limites
- Política habitual: contrato explícito vigente; não copiar ou reduzir seu alcance. LOGISTICS_COMPONENT_BACKLOG_CONTRACT: estado e contagens do snapshot, sem converter em cobertura atual.
- LOG01A/B/C1/C2/D: auditorias históricas de transição de consumidores; preservar métricas e falhas específicas. Reutilizar apenas invariantes conferidos nos produtores. LOG02B1/B2/B3: snapshots de coleta/acesso e decisões de integração; separar métricas e estado de CI histórico de fatos atuais.
- DATA61A: decisão vigente da política e evidência histórica de integridade; DATA62/63: decisões de admissão específicas, condições, ledger e backup. Não substituir hashes, datas, critérios do lote ou notas de operação. REC11B/C/D: distinção da classificação diagnóstica e evidência de exemplos; não generalizar B como exclusivamente direto.
- BASE04B: comparação pública e registro de captura; não promover candidata ou generalizar parâmetros do recorte. BASE04D: capacidades e elegibilidade ficam para C2; BASE04E/UX154/REC12D/UX134 em andamento não são contrato integrado.
- Inventário dirigido da árvore incluiu 25 prompts/auditorias LOG/DATA/REC/BASE e testes pertinentes; ainda falta classificação individual das demais fontes relevantes e leitura dirigida de validadores de captura (GTFS, multimodal, composição, registro candidato), consumidores de rascunho e contratos de aeroporto/última milha e respectivos testes. Não afirmar exaustividade nem iniciar remoções.
- Main e branch estavam alinhadas no início do lote. Gate A de C1 ainda aberto: completar lacunas acima e congelar gabarito final antes de criar contrato, AGENTS ou índice. CI ainda não verificada. Nenhuma mudança funcional.

## 5. Fechamento da revisão dirigida do gabarito — antes do candidato

Base funcional inalterada. Releitura de produtores, contratos e testes complementares, sem execução de testes nesta rodada. Estas leituras são preparação do gabarito, não acrescentadas retroativamente aos 42 acessos medidos. Uma consulta ao prompt C1 na base congelada retornou 404 (o prompt existe apenas na branch); não foi acesso da baseline, não implica arquivo removido. Regras L1–L4 fixadas conforme seção 3, com esclarecimentos abaixo; não reduzir os 16 itens para acomodar o candidato.

| Severidade | Finding e disposição |
|---|---|
| P1 | Não transformar exceções de captura em norma genérica. rec06_data52_crossfeed.validate_capture L124–154 fixa fonte/hash/run/artifact, data, trip/route/agency/service, calendário e exceções, sequência, pickup/drop-off e relógios; rejeita templates de frequência. Tipos 2/102/106 aceitos no contrato ferroviário; 101/103/116 apenas capturas explicitamente revisadas. DATA63 demonstra que route_type=2 isolado não prova trem (ônibus substitutivo). Não declarar extensão global da whitelist. |
| P1 | Composições C não são serviço direto B. rec06_composed_rail.validate_composed_rail L685–755 e rec06_data52_crossfeed._validate_registry L257–342 conferem vínculos, data, estação, espera editorial >=20 min no registro crossfeed e mínimo publicado quando presente; somente blocos DELFI expressamente admitidos podem unir dois trip_ids do mesmo serviço. Sem retorno, tarifa, operação ou independência. rec06_data52_multimodal.validate_multimodal_composition L147–213 tem registro específico, segundos arredondados para cima, calendário e margens do par; não generalizar L500 sazonal. REC11D official_dated_multimodal validado é B e não amostra ferroviária. |
| P1 | LOG01D original em EUR não é todo o produtor vigente: log01d_fare_planning_model.directed_fare_references L256–fim mantém EUR/CHF nativos, tarifas publicadas (eligibility_verified=False) e ofertas regulares observadas separadamente. Não transferir preço, validade ou condição para outra direção; decisão de adoção/ledger pertence ao contrato financeiro. |
| P2 | LOG01C2: attractions_model.provisional_day_input L372–400 aplica 420 min de ida+visitas em modo pesquisa; local exige visita válida e acesso urbano pendente. Integral não entra em rascunho de um dia; pernoite e grupos são tratados antes da alocação. smart_calendar_model._visit_explanation L121–165 distingue legado (420 min só visitas), travel_optimizer.propose_schedule L13–103 usa modo pesquisa explícito, mantém rascunho não aprovado, não estima retorno. Não converter limite editorial em veto de destino ou política de viabilidade. |
| P2 | Última milha: attraction_last_mile_model.station_to_attraction_duration L122–137 exige uma única amostra verificada compatível; bidirectional_access L138–182 exige uma por sentido, estação/atração/entrada e data quando solicitadas; saída de outro terminal é possível, não espelhar ida. tourism_visit_evidence_model.evaluate_visit_window L81–148 verifica janela histórica com fuso, validade, exceções e temporadas, não confirma abertura futura. |
| P2 | Aeroporto: dq21_travel_model.load_airport_inventory L123–206 rejeita aliases duplicados, preço/duração em direção both, soma de cadeias sem sincronização, amostra incoerente e duplicação por alteração de metadados. connectivity_by_base L401–439 combina apenas acesso terrestre do sentido correto com rota aérea dirigida; GRU é escopo do catálogo, não destino final assumido. route_month_context distingue unknown/observed/outside; anúncio não oferta. log02b3_connectivity_ui.render_budget_access L279+ não retorna delta, provisão agregada preservada. |
| P2 | BASE04B rec06_base04b_direct.validate_entry/build_registry/validate_registry L57–137 valida capturas exatas SNCF/Fluo, mesmas identidades/serviço/calendário/horas, hashes e escopo. 221 observações únicas/21 direções são invariantes daquele registro, não frequência nem cobertura total; overlay isolado não autoriza adoção. BASE04D e capacidades ficam para C2. |
| P3 | Preservar códigos/identidades e snapshots. selected_duration não é seletor novo, usa usable_time e select_integral_option; variante de fonte/data não é contradição automática; categoria no_time necessária para opção integral; modo desconhecido não herda modo de segmentos. |

Testes complementares localizados: test_data62_direct (strict_json_types/reject_mutations), test_data63_gtfs (global_capture_namespace/seasonal_multimodal_return), test_data63_nominal (date_and_scope_mutations), test_base04b_direct_registry (exact_registry_fails_closed/scoped_admission), test_rail_component_contract_review (independent_last_miles, missing_return_last_mile, partial_fare, local), test_attraction_last_mile_model (reverse_leg_must_be_independent_and_dated), test_data8_local_access_model (cannot_turn_editorial_into_verified_duration), test_log02b3_connectivity_ui (price_units_and_exchange_are_read_only/budget_panel_does_not_change_plan_or_reference), test_data26b1_fare_references (revision_requires_matching_currency_units_direction_and_date). Nomes e trechos dirigidos, sem nova execução. Todos os detalhes históricos, manifests, registros e hashes originais permanecem intactos.

**Parecer do recorte:** suficiente para criar candidato reversível L1–L4, sem descarte ou promoção de autoridade. Gabarito de 16 itens congelado com as exceções acima. Auditoria global de todos os documentos DATA/LOG/REC não certificada; manter escopo dirigido e reconhecer necessidade de revisão dos consumidores e das fontes específicas em cada alteração futura. Os acessos exploratórios não integram métrica comparável. Política habitual permanece autoridade e deve ser lida diretamente em L1/L2; não duplicá-la como novo contrato. Sem atualização de AGENTS/índice até validar candidato e medir pós. CI final e aceite pendentes.

## 6. Medição pós dirigida e revisão de paridade inicial

Candidato b02301c2 (commit e79e51b); main atual 00938aee (UX154 #488), merge de sincronização e2a48431. Comparação integral de árvores: 1.887 blobs na main, 1.890 no merge, exatamente três adições DOC02C1, sem sobreposição com alterações UX154. Os 42 SHAs da baseline permanecem idênticos; consumidores logísticos medidos não mudaram. UX154 altera apresentação de destinos e QA, não os produtores do gabarito. PRs ativos #487 (78 caminhos), #367 (1), #365 (1), #287 (5): nenhum conflito com os cinco caminhos DOC02C1 previstos. Revalidar na revisão final.

14 consultas documentais pós efetivamente executadas no candidato sincronizado; manter os 22 acessos de código/teste da baseline por SHA idêntico (não nova leitura contabilizada). AGENTS antigo mantido nos dois lados nesta medição de navegação controlada. Política lida integralmente L1/L2; para L3/L4 a pergunta é sobre interpretação de referências, não nova seleção/rejeição de evidência; em tarefa real de pesquisa, ler a política obrigatoriamente também nesses domínios. Acesso direto ao mapa por caminho conhecido; não medir descoberta independente. Nenhuma consulta malsucedida.

| Tarefa | Arquivo | Linhas | SHA | Bytes |
|---|---|---|---|---:|
| L1 | `AGENTS.md` | 1–100 | `c268623688b4668d6d9409c604c42aefca157ba9` | 2594 |
| L1 | `docs/LOGISTICS_CONTRACT.md` | 1–15 | `b02301c2df131b462e6cb90b1bb474c6b6a5489a` | 1929 |
| L1 | `docs/LOGISTICS_CONTRACT.md` | 16–27 | `b02301c2df131b462e6cb90b1bb474c6b6a5489a` | 2646 |
| L1 | `docs/POLITICA_CONECTIVIDADE_HABITUAL.md` | 1–100 | `9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389` | 3288 |
| L2 | `AGENTS.md` | 1–100 | `c268623688b4668d6d9409c604c42aefca157ba9` | 2594 |
| L2 | `docs/LOGISTICS_CONTRACT.md` | 1–15 | `b02301c2df131b462e6cb90b1bb474c6b6a5489a` | 1929 |
| L2 | `docs/LOGISTICS_CONTRACT.md` | 28–39 | `b02301c2df131b462e6cb90b1bb474c6b6a5489a` | 3934 |
| L2 | `docs/POLITICA_CONECTIVIDADE_HABITUAL.md` | 1–100 | `9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389` | 3288 |
| L3 | `AGENTS.md` | 1–100 | `c268623688b4668d6d9409c604c42aefca157ba9` | 2594 |
| L3 | `docs/LOGISTICS_CONTRACT.md` | 1–15 | `b02301c2df131b462e6cb90b1bb474c6b6a5489a` | 1929 |
| L3 | `docs/LOGISTICS_CONTRACT.md` | 40–51 | `b02301c2df131b462e6cb90b1bb474c6b6a5489a` | 3516 |
| L4 | `AGENTS.md` | 1–100 | `c268623688b4668d6d9409c604c42aefca157ba9` | 2594 |
| L4 | `docs/LOGISTICS_CONTRACT.md` | 1–15 | `b02301c2df131b462e6cb90b1bb474c6b6a5489a` | 1929 |
| L4 | `docs/LOGISTICS_CONTRACT.md` | 52–63 | `b02301c2df131b462e6cb90b1bb474c6b6a5489a` | 3339 |

| Tarefa | Doc pré | Doc pós | Código/testes fixos | Total pré | Total pós |
|---|---:|---:|---:|---:|---:|
| L1 | 9255 | 10457 | 27144 | 36399 | 37601 |
| L2 | 32592 | 11745 | 16707 | 49299 | 28452 |
| L3 | 32168 | 8039 | 25637 | 57805 | 33676 |
| L4 | 38119 | 7862 | 27719 | 65838 | 35581 |
| Total | 112134 | 38103 | 97207 | 209341 | 135310 |

Documentação −66,02%; total controlado −35,36%; acessos documentais 20→14, total 42→36. L1 aumenta 1202 bytes (+12,99%) por mapa/consulta de seção além da política; não esconder esse custo. Medição não independente, não prova economia de tokens. Não comparar com métricas DOC02B como mesma cesta. Ajuste de roteamento neste commit adiciona 382 bytes ao AGENTS, repetidos nas quatro tarefas; estimativa conservadora com roteamento: 39631 bytes documentais (−64.66%) e 136838 total (−34.63%). Confirmar conteúdo efetivamente retornado no HEAD final. Não contabilizar índice atualizado porque o caminho direto o dispensa nas tarefas medidas.

### Paridade dirigida
L1.1 identidade dirigida e não inferência de retorno: seção L1 Identidade; L1.2 UTC/offset/DST: Tempo; L1.3 contagem e detalhes sem proteção comercial: Transferência; L1.4 calendário, visita e dois acessos sem futuro confirmado: Janela. L2.1 política e restrições: Política vigente + documento integral; L2.2 provenance e replay: Proveniência; L2.3 feed, composição, exceções e modalidade: Corroboração e composição; L2.4 cobertura dirigida/independente: Cobertura + L3. L3.1 resolução/proveniência: Resolução compartilhada; L3.2 guardas: Admissão; L3.3 A/B/C/D/local: Diagnóstico, B multimodal distinto de ferroviário; L3.4 triagem/opt-in: Uso no planejamento. L4.1 aeroportos/direção: Aeroportos; L4.2 acesso: Última milha; L4.3 moeda/condições/direção: Tarifa; L4.4 incompletude/ledger: Escopo financeiro. Os 16 itens têm referência localizada no candidato e correspondência dirigida com seção 3/5; zero omissões materiais identificadas nesta inspeção, não teste independente de respostas nem certificação integral do histórico.

46 links Markdown do contrato resolvidos na árvore; quatro âncoras internas e âncora F5 conferidas nos títulos. Mantidos todos os originais. Parecer inicial favorável ao roteamento como **candidato**; AGENTS preserva política obrigatória e demais instruções, índice marca revisão. Gate de aceite/CI ainda aberto. Review formal deve verificar símbolos e limites dos produtores, medições com roteamento final, links do delta integral e estado de main. Nenhuma exclusão ou alteração funcional.

## 7. Review formal — 16/12/2026

HEAD revisado 35ba3cd0, main 00938aee (UX154); árvore completa 1887→1890 blobs, somente cinco Markdown DOC02C1 (3 adições, 2 modificações), zero deleções e zero diferenças não Markdown. Verificados 75 links Markdown relativos nos cinco arquivos, cinco âncoras, zero destinos ausentes. Política explícita e contrato financeiro preservados. PRs abertos #490 (2 caminhos), #487 (80), #367 (1), #365 (1), #287 (5): nenhuma sobreposição no recorte. CI 49855566257 do HEAD pré-correção estava em andamento; não é aprovação do commit final.

| Severidade | Finding/disposição |
|---|---|
| P1 | Nenhum bloqueador identificado na revisão dirigida de código e documentação. Rechecados validate_capture e _validate_registry do crossfeed, validate_multimodal_composition, registro candidato, classify_evidence, provisional_day_input, bidirectional_access, load_airport_inventory e directed_fare_references. Distinções por direção, precisão, composição, fonte e tarifa preservadas. |
| P2 | Resumo L2 dizia apenas amostras representativas, omitindo preferência explícita por domingos e flags de não confirmação. Corrigido no candidato: preferência, não exclusividade; manter flags indicativas e não inferir por analogia. Política original continua íntegra e obrigatória. |
| P2 | Limite metodológico: os 16 critérios têm correspondência dirigida com gabarito e produtores; não há avaliação independente, replay de agente em contexto fresco nem equivalência integral de todas as fontes históricas certificada. Aceite deve considerar esse risco residual. Não autoriza descarte. |
| P3 | Estado do candidato desatualizado após a medição: corrigido para revisão e medição realizadas, CI/aceite pendentes. L1 aumenta contexto por política preservada; reportar transparentemente. |

Rechecados nomes exatos de testes complementares: test_data62_direct.test_strict_json_types/test_reject_mutations; test_data63_gtfs.test_global_capture_namespace/test_seasonal_multimodal_return; test_data63_nominal.test_date_and_scope_mutations; test_base04b_direct_registry.test_exact_registry_fails_closed/test_scoped_admission_does_not_change_production; test_rail_component_contract_review.test_independent_last_miles_and_different_stations/test_missing_return_last_mile_never_inherits_outbound/test_partial_fare_and_historical_calendar_never_confirm/test_local_has_unknown_two_direction_urban_access; test_attraction_last_mile_model.test_reverse_leg_must_be_independent_and_dated; test_data8_local_access_model.test_cannot_turn_editorial_into_verified_duration; test_log02b3_connectivity_ui.test_price_units_and_exchange_are_read_only/test_budget_panel_does_not_change_plan_or_reference; test_data26b1_fare_references.test_revision_requires_matching_currency_units_direction_and_date. Inspeção estática, não execução local.

AGENTS no HEAD revisado: 2976 bytes retornados, blob 8712b984eeeaed9556368708eb02cd8017e3328b, confirma 39631 bytes doc e 136838 total do candidato pré-correção (−64,66%/−34,63%). Correção proposta acrescenta 27 bytes ao mapa por tarefa e 230 a L2; estimativa ajustada 39969 doc / 137176 total (−64.36%/−34.47%), confirmar pelo conector após commit. Nenhum novo acesso histórico necessário ao cenário controlado. Métricas antigas preservadas como snapshot.

Parecer favorável condicionado à validação da correção, CI do HEAD final e aceite explícito do mantenedor da abordagem dirigida e seus limites. Manter draft e histórico integral; nenhum merge/exclusão automática. Se aprovado, atualizar estado/roteamento em um único commit, revalidar CI e pedir autorização de merge. C2 permanece separado e depende de coordenação com BASE04E; nenhuma alteração funcional nesta etapa.

## 8. Encerramento do gate DOC02C1

Aceite condicionado registrado no PR #489 em 16/12/2026. CI [49856535667](https://github.com/clevertondecker/europe-trip/actions/runs/49856535667) do HEAD `fde5f5b7c7e75d7d4d693a5d9869bd45edc9a989` concluída com sucesso em todos os seis jobs: checks, shards 0–3 e validate. Main `00938aee5d6c52b9e5655d7ced612ca4d8d98acb` sincronizada, sem conflitos. Gate de consolidação reversível satisfeito: medição dirigida de 16 critérios, review formal e correções, sem avaliação independente ou certificação de todo o histórico. Nenhuma exclusão autorizada. Promover somente o estado do contrato e roteamento AGENTS/índice; números da seção 7 permanecem snapshot da avaliação pré-encerramento. CI do commit de encerramento obrigatória antes do merge; PR permanece draft até autorização expressa. DOC02C2 em PR separado, coordenado com BASE04E e demais frentes, sem iniciar automaticamente.
