# DOC02C2 — baseline dirigida e auditoria de planejamento

## 1. Base e método
Base funcional congelada `940959e44b4ac2b0ad6a92bd795368e7dd68fa9e` (DOC02C1 integrada). PR #491, draft. Plano [DOC02C2](../prompts/DOC02C2_PLANNING_KNOWLEDGE.md). A árvore retornada não está truncada; cada SHA abaixo foi confrontado com seu blob. Recorte dirigido de fontes, não inventário global completo. Após triagem inicial, 45 consultas foram efetivamente executadas no conector com os intervalos abaixo; bytes UTF-8 do texto retornado (não blob integral; quando intervalo excede fim do arquivo, apenas conteúdo existente). Repetições contam por tarefa. Nenhuma falha nos 45 acessos medidos; um 404 na triagem do PR anterior (nome incorreto de REC04) ficou fora da métrica, como demais leituras exploratórias.

As perguntas P1–P5 são as do plano. A leitura ampla dos prompts REC02, REC04 e UX151/154 corresponde à recuperação dos contratos dispersos e respectivas revisões de escopo; seus números antigos não são adotados como atuais. Essa cesta é um cenário de recuperação documental, não um mínimo teórico, e contém leitura integral de documentos históricos quando o conector devolveu o documento inteiro. Não escolher nova cesta após medir candidato. AGENTS contado em todas as tarefas. FIN e LOG já aprovados fazem parte da baseline e devem continuar no pós; política habitual obrigatória P1/P2 por seleção e avaliação de evidência. P3/P4 são identidade/alterações, P5 é interpretação de hipótese e agrupamento já existente, não admissão de novas evidências; em pesquisa/admissão ler a política também nesses domínios. Código/testes fixos por SHA para medição pós. Não confundir número de acessos com arquivos únicos, nem bytes com tokens reais ou tempo de resposta.

A avaliação é dirigida pelo mesmo avaliador com conhecimento das fontes, não independente nem em contexto fresco. Registrar limitações, presença de regras versus acurácia. As referências de testes foram lidas em trechos, não executadas nesta rodada. Sem dados privados ou pesquisa externa. Baseline mede esforço desta cesta, não custo ótimo de um agente que já conhece o repositório.

| Tarefa | Documentação n/bytes | Código n/bytes | Testes n/bytes | Total bytes |
|---|---:|---:|---:|---:|
| P1 | 5 / 22517 | 2 / 5739 | 1 / 7670 | 35926 |
| P2 | 5 / 24802 | 4 / 17183 | 1 / 6391 | 48376 |
| P3 | 3 / 13944 | 4 / 11682 | 1 / 6779 | 32405 |
| P4 | 4 / 38620 | 3 / 13127 | 2 / 11960 | 63707 |
| P5 | 5 / 19534 | 3 / 16554 | 2 / 12999 | 49087 |
| Total | 22 / 119417 | 16 / 64285 | 7 / 45799 | 229501 |

## 2. Manifesto de acessos
d = documentação, c = código, t = testes; todos na base congelada.

| Tarefa | Tipo | Caminho | Linhas solicitadas | SHA blob | Bytes |
|---|---|---|---|---|---:|
| P1 | d | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P1 | d | `docs/audits/BASE04D_EVALUATION_INTEGRATION.md` | 1–100 | `ec94c3891ad8ef80e39883962c88942bdfe567fd` | 7521 |
| P1 | d | `docs/proposals/REC04_SIMULATION_BUDGET_HANDOFF.md` | 1–120 | `52cb2c7d6256480ceee326a6fab18bd96556e9bf` | 7352 |
| P1 | d | `docs/FINANCIAL_CONTRACT.md` | 5–16 | `25afbb892ddf9cf3f0fe91131ca5e92626c46a79` | 1408 |
| P1 | d | `docs/POLITICA_CONECTIVIDADE_HABITUAL.md` | 1–100 | `9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389` | 3288 |
| P1 | c | `base04d_evaluation_model.py` | 1–60 | `b7017a84d04727548bec4cda92cedd7fb1b2fada` | 2025 |
| P1 | c | `rec04_candidate_capabilities.py` | 15–85 | `31b48d21adcb09ace0618ee34f6f59b7f9eba343` | 3714 |
| P1 | t | `tests/test_base04d_evaluation.py` | 1–140 | `0984e2f23b7acc1540ebe180fcd76125f93abcc2` | 7670 |
| P2 | d | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P2 | d | `docs/rec10-recommendation-qualification.md` | 1–100 | `1a1c3cf8f00cfd2b4107b5d35b59a05752184416` | 2575 |
| P2 | d | `docs/proposals/REC02_LOGISTIC_RECOMMENDATION_ENGINE.md` | 1–120 | `c4b7783ba64bbb4be62c1815cde02bf15e67fbc9` | 12475 |
| P2 | d | `docs/LOGISTICS_CONTRACT.md` | 40–51 | `7af5a839b6bd78973522d8cb3406057c75aa8ff8` | 3516 |
| P2 | d | `docs/POLITICA_CONECTIVIDADE_HABITUAL.md` | 1–100 | `9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389` | 3288 |
| P2 | c | `base_recommendation_evidence_model.py` | 42–135 | `6f7ef49c66b06f5e6cd9ac8241ec9c71b6593f10` | 1873 |
| P2 | c | `recommendation_metrics.py` | 1–50 | `857261e5d1d93bb7b44c1a8501d8ba790cf0ea76` | 1423 |
| P2 | c | `rec10_recommendation_policy.py` | 1–221 | `171e39be79b5e1302cf88c6be1c551fb8d5f0a10` | 11078 |
| P2 | c | `base_research_expanded_model.py` | 83–145 | `b929dc52edbb9b319d9754c163bf3d1f21c158b3` | 2809 |
| P2 | t | `tests/test_rec10_recommendation_qualification.py` | 1–120 | `72bf10d504c5b743676bf701ef525b8d3e7f27dd` | 6391 |
| P3 | d | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P3 | d | `docs/UX502_DESTINATION_WISHLIST.md` | 1–100 | `f07647402cb7203da970c8ba7fac54388cd05820` | 2244 |
| P3 | d | `docs/prompts/UX131_SINGLE_INCLUSION.md` | 1–90 | `360a10ccf78b1890d4280093ed46d55002d0dc7f` | 8752 |
| P3 | c | `destination_identity.py` | 1–60 | `83669c035d51875e1fff6c5d5985b80ef4059208` | 1662 |
| P3 | c | `comparison_destinations_model.py` | 1–58 | `299e3d5b2301078187aeb23dd586b038d56c6911` | 2268 |
| P3 | c | `recommendation_scope_model.py` | 1–150 | `30ecc295fc0f5dcfe7f89614ff4317918d2e7ab6` | 5776 |
| P3 | c | `itinerary_eligibility.py` | 1–50 | `002e4119c70c35f9101f354678ac95f9989a52f1` | 1976 |
| P3 | t | `tests/test_ux131_comparison_destinations.py` | 1–150 | `f5427aff0d754bb600b514f1e9bfe67f0b869add` | 6779 |
| P4 | d | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P4 | d | `docs/prompts/UX151_INTEGRATED_PLANNING_JOURNEY.md` | 1–90 | `bc31f55fd4bacfe9a0b65735ad929b713b1f7a32` | 22947 |
| P4 | d | `docs/prompts/UX154_DESTINATIONS_WORKSPACE.md` | 1–100 | `d1ab48f64aaf4b7f085f10346bff977cc773b357` | 10020 |
| P4 | d | `docs/FINANCIAL_CONTRACT.md` | 49–58 | `25afbb892ddf9cf3f0fe91131ca5e92626c46a79` | 2705 |
| P4 | c | `trip_plan_model.py` | 165–210 | `331de8f2f3317b23d273882c9fd72ee9fe25f168` | 1506 |
| P4 | c | `itinerary_flow_model.py` | 61–192 | `befa75b9f62f99645e250e84288f19feb72c101d` | 7026 |
| P4 | c | `planning_workflow_model.py` | 43–125 | `ea16f463eba5f77f127915ccc789938eb9d472af` | 4595 |
| P4 | t | `tests/test_ux154_workspace.py` | 1–120 | `ea86214d0e7c388866f646cb8b49a28c459a9692` | 6750 |
| P4 | t | `tests/test_ux33_planning_workflow.py` | 1–100 | `88b3de4dd2b2eba7ed8ad846ddf379f76bd097fa` | 5210 |
| P5 | d | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P5 | d | `docs/UX48_WEEKEND_PLANNING_AND_LEGACY_CLEANUP.md` | 1–100 | `d38fbd8f2523acc663f574d8331d9e206e6e7d53` | 5587 |
| P5 | d | `docs/rec12c-grouped-outings.md` | 1–100 | `61583b9ec5e3bb11fe8b4b8e00cdaf545fef794b` | 3143 |
| P5 | d | `docs/LOGISTICS_CONTRACT.md` | 40–51 | `7af5a839b6bd78973522d8cb3406057c75aa8ff8` | 3516 |
| P5 | d | `docs/FINANCIAL_CONTRACT.md` | 73–82 | `25afbb892ddf9cf3f0fe91131ca5e92626c46a79` | 4340 |
| P5 | c | `ux48_weekend_groups_model.py` | 91–178 | `8f29545c4b4c0bffbf08a76e1ac822a7fa1b2ad7` | 5209 |
| P5 | c | `ux48_weekend_groups_model.py` | 261–339 | `8f29545c4b4c0bffbf08a76e1ac822a7fa1b2ad7` | 3962 |
| P5 | c | `rec12c_grouped_outings_model.py` | 321–451 | `7e5a61ba9da436619d5196c5063b90fef51da034` | 7383 |
| P5 | t | `tests/test_ux48_weekend_groups.py` | 1–125 | `83c555f36c34d1cb7d256455ff681e129a01386b` | 6968 |
| P5 | t | `tests/test_rec12c_grouped_outings.py` | 1–110 | `69b765db8e95138ef8d57be94f2e6c02dde47a3f` | 6031 |

## 3. Rastreabilidade inicial dos 20 critérios
A tabela é um gabarito em revisão, não aprovação semântica definitiva. Complementar leituras antes de congelar.

| Item | Autoridade e distinção | Teste/evidência |
|---|---|---|
| P1.1 | rec04_candidate_capabilities.candidate_capabilities deriva capacidades separadas de BASES, VALID_BASES, SUPPORTED_ROUTE_BASES e catálogo; comparable é capacidade de matriz, não comparabilidade efetiva | test_base04d_evaluation.test_catalog_and_capability_boundary; REC04 handoff |
| P1.2 | base04d_evaluation_model.evaluation_catalog/evaluation_projection_options: cópia, overlay revisado isolado, conflito rejeitado e idempotência; injeção explícita para replay | test_base04d_evaluation.test_projection_options_preserve_input_and_reject_conflict, test_full_public_scope_replay_and_benchmark |
| P1.3 | evaluation_capabilities habilita recommendable somente para avaliação das cinco novas; cenário, orçamento detalhado, oficialização e cotação permanecem false; seleção mista sem produtor financeiro oficial | test_base04d_evaluation.test_simulation_handoff_rejects_every_candidate; BASE04D audit; conferir UI mista |
| P1.4 | REC10 mantém todas as cidades no universo, não confundir galeria filtrada com exclusão; Paris não exige proximidade especial no motor REC10; preferência do mantenedor de até 180 min não comprova operação nem deve virar veto novo. BASE04E em andamento; conferir critérios específicos e teste Paris | docs/rec10-recommendation-qualification.md, política habitual, test_rec10_recommendation_qualification |
| P2.1 | REC01 matriz dinâmica; evaluate_matrix exige produto cartesiano completo de células. base_coverage_model é cesta fixa própria; não importar denominadores históricos | test_base04d_evaluation.test_full_public_scope_replay_and_benchmark; revisar REC01/02 |
| P2.2 | recommendation_metrics.weighted_coverage conta presença das categorias TIMED no numerador, inclusive timed com crosscheck_pending; exclui local do denominador, independentemente de planning_time_present. Comparação de mínimos exige guarda adicional. REC02 pares de interseção >=2 (1 escopo unitário), conjuntos explícitos; não comparar médias de cestas diferentes | REC02 proposta; revisar test_rec02_recommendation e planned_only |
| P2.3 | rec10_recommendation_policy.qualify: assessed=rail utilizável+local+integral, cobertura min(simples,ponderada) sobre escopo inteiro inclusive local. Documented não equivale a assessed. 80/50, imperdíveis pendentes, proximidade gradual local/<=120 full, 121–179 decresce, >=180 zero; long >180 distinto, >240 diagnóstico. REC11 não reclassifica. Conferir precedência exata de classify_signals e constantes | test_rec10_recommendation_qualification, doc REC10 |
| P2.4 | base_research_expanded_model.normalized_score exige 100% do peso conhecido e fornece limites quando ausente; decision_readiness mantém eligible_for_final_ranking=False e razões (3 cotações elegíveis, 15 destinos, condições). Não misturar score condicional com prontidão; recorte 56–60 noites é próprio do estudo, não regra da viagem atual | produtores L83–145; revisar testes e coverage_matrix |
| P3.1 | destination_identity canonical_destination_id/outing_destination_id/stored_outing_id: alias explícito, chave salva preservada; sem duplicatas nem inferência geográfica | test_ux131_comparison_destinations.test_union_priority_discarded_and_italy_without_mutation; revisar aliases adicionais |
| P3.2 | ComparisonDestinations união de desejos e escolhas francesas, planned_only se incluído sem desejo ou descartado; prioridade original preservada, unmatched explícito, não persiste wishlist artificial | test_ux131_comparison_destinations.test_union_priority_discarded_and_italy_without_mutation, test_real_matrix_and_handoff_use_same_union_and_weights |
| P3.3 | recommendation_scope_model.confirm_scope/reconcile_scope exige IDs ativos distintos; revisão, snapshot, plan_id; novos ativos pendentes, removidos não substituídos; reset explícito no chamador, revisões antigas/conteúdo alterado falham fechado; revisão do plano isolada não altera intenção | test_ux131_comparison_destinations.test_confirmed_exclusion_new_visit_and_two_source_removal, test_wishlist_replacement_vs_non_material_plan_change, test_legacy_scope_preserves_exclusions_and_reviews_new_visits |
| P3.4 | itinerary_eligibility consulta catálogo de roteiro, status research_only/other_stage/eligible; permite inclusão sem data/atrações, não inferir reserva ou viabilidade | itinerary_eligibility.py; revisar test_ux503_supplemental_itinerary_a/test_itinerary_flow |
| P4.1 | TripPlan, packages/assignments/flexible_visits, identidade e revisão; janela/duração/checkout em FIN F3. Não tornar defaults atuais nem alterar ledger | trip_plan_model.validate_plan/with_revision; conferir validação inicial e testes |
| P4.2 | itinerary_flow_model selected_rows/upsert_choice/add_undated_choices/remove_choice/schedule_italy_day; preservar identidade, etapa e incidência; escolha sem data não é ausência; revisar Itália starter/remoções e coesão com grupos | test_itinerary_flow (revisão adicional) |
| P4.3 | planning_workflow_model.preview_settings/reviewed_changes/approve_settings compara revisão/plan_id/delta; impedir visitas fora da etapa; TripPlan.apply_proposal exige aprovação, base/revisão, rejeita diagnostic_only, preserva datas aprovadas, aceita plan_id ausente legado; calendar_assignment_validation valida novas | test_ux33_planning_workflow.test_settings_preview_only_until_confirmed_and_preserves_itinerary, test_new_duration_cannot_strand_already_dated_visits; revisar planning_store |
| P4.4 | UX151/154 apresentação separada de domínio, organizado vem do timing, filtro/paginação não muda plano, estado salvo sem reserva; confirmar produtor e integração atual | test_ux154_workspace.test_filters_are_accent_insensitive_and_use_canonical_organized_state, test_full_workspace_keeps_all_rows_and_filters_do_not_change_plan, test_eighteen_destinations_saved_with_mock_store (não armazenamento real) |
| P5.1 | ux48_weekend_groups_model.validate_groups/validate_plan_timing_groups: sidecar ligado ao plano, membros selecionados, checkout e restrições; estratégia/topologia e custo FIN F5 | test_ux48_weekend_groups.test_group_single_and_two_destinations_order_without_duplicate_cost, test_weekend_dates_rest_conflict_and_assignment_conflict |
| P5.2 | rec12c_grouped_outings_model hipótese read-only, partição sem destino novo, trechos dirigidos, referência faltante não ausência de serviço, sem inferir soma/economia; não altera REC10 nem UX48 | test_rec12c_grouped_outings.test_scope_and_missing_direction, test_no_unselected_stop_or_reversed_reference, test_real_scope_without_policy_dependency |
| P5.3 | planning_constraints e produtores LOG01C2 consultam grupos e descanso; não promover rascunho a reserva, nem integral/pernoite a data automática; ver LOG L3 | testar calendário/otimizador, aprovação e UX48 em revisão adicional |
| P5.4 | reconciliação de grupos e propostas; FIN F5: custos compartilhados uma vez, ocorrência repetida real não deduplicada por par; manter evidência e não adotar automaticamente | test_ux48_weekend_groups.test_edit_order_name_and_unlink_preserves_canonical; FIN10B/FIN12B a conferir |

## 4. Inventário e disposição inicial
- BASE04D audit e BASE04B handoff: decisões e evidências históricas, código atual governa capacidade de avaliação; BASE04C checkpoints preservam moradia, trabalho, custos e fontes (não certificação de todas as observações).
- REC04 proposta usa número histórico de quatro bases oficiais; não importar quantidade. REC02 proposta antecede REC10 e BASE04D; não reinterpretar “sem corte rígido” de REC02 como ausência dos limiares de REC10. REC10 doc e testes governados pelo produtor atual, REC11 via contrato logístico.
- REC01/05 e BASE03: fontes de evolução de catálogo e contrato, revisar referências específicas antes de consolidar. base_coverage_model é diagnóstico de cesta fixa e base_research_expanded_model estudo multidimensional; não substituir matriz dinâmica REC01 por estes estudos.
- UX502/UX131: distinções de identidade, desejo e roteiro; manter documentos históricos, revisar fluxo atual. UX151/154: revisão de navegação e apresentação; preservar testes/QA e extrair apenas invariantes do domínio, D cobre arquitetura/UX transversal.
- UX48/REC12C: versões de estratégia e hipótese; precedência das alterações integradas em FIN10/FIN12 e LOG01C; não absorver REC12D em aberto. Referenciar FIN/LOG, não duplicar regras de preço ou temporalidade.
- Concorrência inicial BASE04E #487, UX155 #490, REC12D2/4 #365/#367, UX134 #287; todos fora de escopo funcional. Revalidar main, caminhos e mudanças antes de candidato e review. Não certificar documentos ainda não lidos nem assumir que propostas abertas são vigentes.

**Gate A permanece aberto.** Completar verificação dirigida de REC10 limites e ordenação, REC01/02 comparabilidade, universo de BASE04D, BASE04C/D e consumidores mistos, guards TripPlan/itinerary (Itália e remoções), estado de jornada, UX48/REC12C e testes. Registrar fontes e símbolos exatos, congelar gabarito antes de redigir contrato. Não alterar AGENTS/índice, produção ou excluir histórico nesta fase. CI final ainda não avaliada.
