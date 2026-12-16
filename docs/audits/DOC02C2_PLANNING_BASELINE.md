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

## 5. Revisão semântica dirigida — congelamento do gabarito

Revisão de 16/12/2026, mesma main `940959e44b4ac2b0ad6a92bd795368e7dd68fa9e`, HEAD anterior `6d9a334d0f92b8044d769e919404d9632e8d5f41`. BASE04E #487 ainda aberta (HEAD fc2dc43a), UX155 #490 ainda aberta (c05fe9e6); REC12D2 #365, REC12D4 #367 e UX134 #287 também abertas. Não incorporar comportamento futuro. Nenhuma mudança de produção. Os 20 critérios permanecem, com esclarecimentos obrigatórios a seguir. As leituras adicionais de auditoria não são automaticamente acessos da comparação: somente os quatro trechos explícitos da seção 6 passam à cesta congelada antes de existir candidato.

| Severidade | Finding, disposição e fonte |
|---|---|
| P1 | P1.1–3: `base04b_research_comparison_model.research_catalog/scoped_overlay` L21–53 rejeitam candidata já registrada e conflito; `base04d_evaluation_model.evaluation_projection_options` conserva inputs e aceita registro idêntico de forma idempotente, rejeita conflito. Não confundir os dois contratos de overlay. REC03A L935–960 usa avaliação padrão e preserva universo injetado; UX87 L253–310 usa overlay na seleção candidata/mista e não roda produtor de cenário financeiro para ela. Reconciliação de contexto financeiro ainda ocorre; histórico documental das bases tradicionais permanece separado de preço candidato. REC04 histórico “quatro oficiais” está superado: BASES vigente tem 34 IDs; universo BASE04D 39 no replay desta base, não constante futura. |
| P1 | P1.4: `base04b_candidate_evidence_model.paris_screen` L219–233 compara ida e retorno independentemente, em cada data da amostra; ambos presentes e máximo <=10800 segundos gera within_sampled_limit, acima sampled_over_limit, ausente insufficient_sample. all_dates_within_sampled_limit não certifica elegibilidade, 2027 ou retorno. Preferência Paris <=3h não é veto particular de REC10; não promover amostra em aprovação oficial. |
| P1 | P2.1–2: `base_recommendation_evidence_model.build_recommendation_matrix` L42–fim usa IDs ativos exatos, catálogo não vazio sem duplicatas, expansão padrão somente se research não injetado; raw e enriched separados. REC02 L24–81/82–235: pesos 5/3/1 e planned_only default 3, positivos inteiros; presença documental TIMED conta mesmo quando crosscheck_pending, local excluído do denominador; known/minimum comparável não são o numerador de presença. Grupos completos exigem >=2 bases, mesmo conjunto não local completo e local equivalente; pares condicionais >=2 destinos comuns (1 só se escopo unitário), empates por Fraction, partição dos omitidos (conhecido/local/ausente), fronteira documental por inclusão de conjuntos, sem dominância de qualidade ou vitória transitiva. |
| P1 | P2.3: REC10 L1–124/125–221/222–fim: assessed = ferroviário não disputado + local + integral admitido; cobertura menor entre frações simples/ponderada, ambas no escopo total. Precedência de classify_signals: cobertura >=80%, nenhum imperdível pendente e maioria longa entre avaliados => low; <50% ou imperdível pendente => insufficient; >=80% + favorável + proximidade escopo >=50% sem maioria longa => recommended; favorável sem maioria longa => promising; restante <80% => insufficient; senão mixed. Longo >180 (não >=180); muito longo >240 diagnóstico; local e <=120 contribuem integralmente, 121–179 linear, >=180 zero. Ordenação por categoria, cobertura dos imperdíveis (sem imperdíveis = completa para ordenação), proximidade no escopo, cobertura ponderada, nome casefold e ID. Não alterar guarda de evidência ou modo integral, ver LOG L3. |
| P1 | P2.3/P1.4: distinção ausente da formulação inicial, mas necessária para não confundir UI atual com REC10. `rec13a_discovery_model.project_discovery` L82–fim é projeção read-only, preserva strict_category. REC13A recommended requer REC10 recommended e nenhum gap; strong >=80% simples, favorável e com lacuna; promising >=50% simples favorável; alternative >=80% ou >=50% com teto matemático >=50%, sem desvantagem robusta; low se >50% do escopo inteiro com longos conhecidos; senão insufficient. Favorável exclui sinal desfavorável. Teto e minimum_ideal_additions são contrafactuais, não estimativas ou autorização de pesquisa. research_summary conta pares dirigidos de ida, prioriza imperdíveis, não retorno. REC03A L1050–1090 inclui as cinco candidatas nos grupos reais insufficient/low no modo expandido; não forçar classificação. Teste explícito 14/15 com imperdível pendente: REC10 insufficient, REC13A strong. Adicionar fontes ao baseline agora, antes de medir candidato. |
| P2 | P2.4: `base_coverage_model.coverage_matrix` L347–fim usa cesta fixa e documentary_weighted_percent distinto de scoring_weight_percent; não é ranking. `base_research_expanded_model.normalized_score` L102–127 só produz score quando peso conhecido=100; `decision_readiness` L128–145 separadamente sempre retorna eligible_for_final_ranking=False, exige critérios e cotações específicas do estudo. Não afirmar que três cotações por si liberam score/ranking ou que 56–60 noites é duração atual. |
| P2 | P3.1–4: `destination_identity` distingue canonical_destination_id e outing_destination_id (Rome/Naples mapeados para namespace Italy no outing); stored_outing_id mantém chave persistida, colisões no próprio mapa rejeitadas. `comparison_destinations_model.project_comparison_destinations` L22–58 mantém prioridade original, planned_only inclusive descartado mas planejado, lista unmatched; somente escolha França é adicionada à união. `recommendation_scope_model` reset precisa ser passado pelo chamador; não atribuir persistência ou eventos a função pura. `itinerary_eligibility` não prova conexão; `add_undated_choices` L150–177 valida lote 1–50 IDs distintos da etapa, sem pacote vazio. |
| P1 | P4.1–3: `trip_plan_model.validate_plan` L33–164 valida schema v1, base oficial/perfil, revisão, duração (FIN F3), aliases, atrações e metadata; assignments legados são legíveis, validação de novas datas está em `calendar_assignment_validation.validate_new_assignments` L1–fim: escolha europeia existente, dia inteiro livre, sem checkout/trabalho/Itália/instalação, assignments idênticos previamente aprovados são grandfathered. `planning_store.change_plan` L32–70 calcula delta, no-op não incrementa, nova janela não invalida silenciosamente visita antes válida, novos dias de transferência Itália rejeitam conflito, novas adoções Itália exigem duração exata (snapshot antigo de 10 dias é exceção de leitura). `itinerary_flow_model` L106–215: França sem atrações continua metadata-only, atrações escolhidas geram packages; remove_choice França retira também assignments e metadata; Itália exact_date independente. `apply_proposal` L172–fim preserva visitas confirmadas, status diagnostic_only rejeitado, aprovação explícita e revisão/base; plan_id ausente é compatibilidade histórica, não recomendar para nova proposta. |
| P2 | P4.4: `ux63_timeline_model.project_timeline` L9–fim: organized = período/data individual ou período/intervalo de grupo, dated = data individual; pertencer a grupo sem período/data não organiza; não inferir dia individual do intervalo. `ux61_destination_board_model.build_destination_board/board_metrics` mantém facets independentes; `ux_planning_journey_model.project_planning/review_agenda` diferencia next/editor_next, estado de revisão/salvamento não é reserva e permite salvar rascunho sem datas. UX154 filtros e paginação apenas apresentação; teste de 18 destinos salvo usa mock, não confirma persistência remota real. |
| P1 | P5.1: `ux48_weekend_groups_model.validate_strategy/group_strategy_legs` L26–63 e validate_groups L91–178: lado canônico de grupos ligado a plan_id, membros 1–6 únicos selecionados França e não repetidos entre grupos, noites 0–3, início sábado, intervalo max(2,noites+1). Não bloquear todos os dias úteis: três noites podem ocupar seg/ter no sidecar; isso não comprova folga de trabalho, calendário de dia inteiro é outra regra. Validar janela França/instalação, sobreposição, assignments existentes e descanso; checkout novo bloqueado por prepare_group_change/validate_plan_timing_groups, compatibilidade legada preservada. undefined, independent sem noites externas, continuous ordem confirmada, temporary_base com local externo do grupo e noites; FIN F5 governa custo/topologia. |
| P2 | P5.2–3: `rec12c_grouped_outings_model.group_hypotheses` L206–229 particiona escopo confirmado, grupos >=2, prioridades preservadas, sem cluster/otimização, weekends_required=None e sem mutação. `travel_optimizer.propose_schedule` L13–103 usa packages, planning_constraints, bloqueia datas de grupos/descanso, mantém atribuições, deixa pernoite e referências não qualificadas pendentes, opt-in pesquisa e limite 420 ida+visitas LOG L3; score editorial de duas vezes ida não é tempo de retorno, não calcular viabilidade. Distinção proposta individual versus grupo permanece. |
| P2 | P5.4: `ux48_weekend_groups_model.reconcile_removed_outings/prepare_plan_groups` L215–309 retém ordem/estratégia válida, revoga quando local/noites inválidos, remove grupo vazio, limpa data antiga conflitante preservando grupo; novas assignments validam sem deslocar grupos/descanso. Mudança de identidade exige revisão ou sidecar novo conforme entrada; não promover reconciliação automática a aprovação financeira. Repetição de pares dirigidos permanece ocorrência; FIN F5 evita duplicação. |

Testes adicionais conferidos por nome e/ou trecho: test_rec02_recommendation (fast_partial_does_not_defeat_complete, partial_overlap_no_global_ranking_or_transitive_chain, local_is_never_zero_or_train_coverage, single_scope_and_missing_must, complete_ties_and_mixed_evidence, more_indicative_references_is_not_a_quality_win), test_rec10_recommendation_qualification (coverage_boundaries, missing_priority_and_long_priority, real_scope_diagnostic), test_rec13a_discovery (fourteen_of_fifteen_missing_mandatory, thresholds_and_robust_long, research_summary_and_ideal_bound), test_rec04_capabilities_handoff (all_current_candidates_are_represented_with_french_bases_supported, suggestion_to_budget_and_back_preserves_authoritative_decisions), test_itinerary_flow (existing_schema_v1_backup_without_new_field_is_still_readable, italian_and_french_choices_use_one_plan_without_duplicating_costs, legacy_editor_updates_and_removes_new_flexible_metadata, exact_italy_day_is_independent_of_french_calendar, italy_proposal_requires_two_separate_user_clicks), test_ux48_weekend_groups (three_nights_occupy_following_weekdays, reconciliation_preserves_groups_when_old_dates_conflict, portable_json_plan_scoping_and_invalid_import), test_log01c2_planning (real_research_draft_and_explicit_approval, integral_candidate_does_not_pass_rail_limit_or_day_guard, shared_weekend_constraints_and_no_mutation). Leitura estática, não nova execução nem prova de ausência de regressão.

## 6. Complemento pré-candidato e baseline congelada

Antes de redigir qualquer contrato, incluir REC13A e guarda Paris no recorte controlado. As quatro consultas foram efetivamente realizadas e SHAs confrontados com árvore da mesma base; são fontes relevantes que a primeira rodada não contabilizava. A seção 2 permanece registro original. O pós deve preservar todos os 26 acessos código/testes e seus SHAs e FIN/LOG/política nos mesmos domínios; usar os 49 acessos abaixo (seções 2 + 6) como baseline final, não alternar cestas após ver o ganho.

| Tarefa | Tipo | Caminho | Linhas solicitadas | SHA blob | Bytes |
|---|---|---|---|---|---:|
| P2 | d | `docs/prompts/REC13A_DISCOVERY_POTENTIAL.md` | 1–100 | `421020673e50a50b000cf1afc92788f5e583c211` | 3583 |
| P2 | c | `rec13a_discovery_model.py` | 82–180 | `ddcb6faaca7003db92412e18a61497b06a7bf629` | 5103 |
| P2 | t | `tests/test_rec13a_discovery.py` | 1–100 | `5e4f99e4d76406661bc608a9b771d54675f37ceb` | 6030 |
| P1 | c | `base04b_candidate_evidence_model.py` | 219–233 | `a5af5a5bf148e7bd7a867eaac97eb01a88c16489` | 912 |

| Tarefa | Documentação n/bytes | Código n/bytes | Testes n/bytes | Total bytes |
|---|---:|---:|---:|---:|
| P1 | 5 / 22517 | 3 / 6651 | 1 / 7670 | 36838 |
| P2 | 6 / 28385 | 5 / 22286 | 2 / 12421 | 63092 |
| P3 | 3 / 13944 | 4 / 11682 | 1 / 6779 | 32405 |
| P4 | 4 / 38620 | 3 / 13127 | 2 / 11960 | 63707 |
| P5 | 5 / 19534 | 3 / 16554 | 2 / 12999 | 49087 |
| Total | 23 / 123000 | 18 / 70300 | 8 / 51829 | 245129 |

**Parecer Gate A:** revisão dirigida suficiente para congelar 20 critérios com esclarecimentos acima e criar candidato reversível P1–P5. Não significa auditoria exaustiva de todos os prompts ou validação independente. Nenhuma alteração de política, produção, AGENTS/índice ou histórico. Candidato, medição pós, review formal e CI pendentes. Se main mudar, verificar deltas antes de promover contrato; BASE04E não é comportamento vigente enquanto aberta.

## 7. Candidato e medição pós dirigida

Candidato `97f2c7485459adfb95adb0afaf5361727dffccfc`, blob `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` em [PLANNING_CONTRACT](../PLANNING_CONTRACT.md). Main ainda `940959e44b4ac2b0ad6a92bd795368e7dd68fa9e`. Árvore completa comparada: 1890→1893 blobs, exatamente três adições Markdown DOC02C2, nenhum blob original alterado/removido. Todos os 49 SHAs dos acessos congelados preservados. 43 links do candidato conferidos (38 destinos relativos e cinco âncoras internas), nenhum inválido. A navegação aponta produtores/testes por tarefa, não reproduz fontes históricas como vigentes.

Medição dirigida em 22 consultas documentais reais, divididas em dois lotes após limite de chamadas do conector no lote inicial (tentativa abortada excluída, sem resultados parciais contabilizados). AGENTS anterior nos dois lados para comparação controlada. Ler mapa L1–16 e seção específica, manter os mesmos acessos FIN/LOG/política de cada tarefa. Todos os 26 acessos de código/testes preservados por SHA; não contados como nova leitura. Caminho do candidato conhecido; sem agente independente, sem medir descoberta ou tokens reais. Não medir novamente por mudança de cesta.

| Tarefa | Arquivo | Linhas | SHA | Bytes |
|---|---|---|---|---:|
| P1 | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P1 | `docs/PLANNING_CONTRACT.md` | 1–16 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 1729 |
| P1 | `docs/PLANNING_CONTRACT.md` | 17–28 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 3013 |
| P1 | `docs/FINANCIAL_CONTRACT.md` | 5–16 | `25afbb892ddf9cf3f0fe91131ca5e92626c46a79` | 1408 |
| P1 | `docs/POLITICA_CONECTIVIDADE_HABITUAL.md` | 1–100 | `9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389` | 3288 |
| P2 | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P2 | `docs/PLANNING_CONTRACT.md` | 1–16 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 1729 |
| P2 | `docs/PLANNING_CONTRACT.md` | 29–42 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 4683 |
| P2 | `docs/LOGISTICS_CONTRACT.md` | 40–51 | `7af5a839b6bd78973522d8cb3406057c75aa8ff8` | 3516 |
| P2 | `docs/POLITICA_CONECTIVIDADE_HABITUAL.md` | 1–100 | `9d4eaf741b03c2b8d03f4cdf79e365d90a5ec389` | 3288 |
| P3 | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P3 | `docs/PLANNING_CONTRACT.md` | 1–16 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 1729 |
| P3 | `docs/PLANNING_CONTRACT.md` | 43–54 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 2463 |
| P4 | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P4 | `docs/PLANNING_CONTRACT.md` | 1–16 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 1729 |
| P4 | `docs/PLANNING_CONTRACT.md` | 55–66 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 3346 |
| P4 | `docs/FINANCIAL_CONTRACT.md` | 49–58 | `25afbb892ddf9cf3f0fe91131ca5e92626c46a79` | 2705 |
| P5 | `AGENTS.md` | 1–100 | `7fbc556d1e8f289e3296968951a80d20e9ababe0` | 2948 |
| P5 | `docs/PLANNING_CONTRACT.md` | 1–16 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 1729 |
| P5 | `docs/PLANNING_CONTRACT.md` | 67–78 | `8c76ccf8ee36b77778e13aa73257d5f35ada70ad` | 3181 |
| P5 | `docs/LOGISTICS_CONTRACT.md` | 40–51 | `7af5a839b6bd78973522d8cb3406057c75aa8ff8` | 3516 |
| P5 | `docs/FINANCIAL_CONTRACT.md` | 73–82 | `25afbb892ddf9cf3f0fe91131ca5e92626c46a79` | 4340 |

| Tarefa | Doc pré | Doc pós | Código/testes fixos | Total pré | Total pós |
|---|---:|---:|---:|---:|---:|
| P1 | 22517 | 12386 | 14321 | 36838 | 26707 |
| P2 | 28385 | 16164 | 34707 | 63092 | 50871 |
| P3 | 13944 | 7140 | 18461 | 32405 | 25601 |
| P4 | 38620 | 10728 | 25087 | 63707 | 35815 |
| P5 | 19534 | 15714 | 29553 | 49087 | 45267 |
| Total | 123000 | 62132 | 122129 | 245129 | 184261 |

Documentação −49.49%; total controlado −24.83%. Acessos documentais 23→22, total 49→48; ganho principal é volume e localização, não número de chamadas. Medida anterior ao roteamento final, que deve ser aferido. FIN/LOG e política não foram substituídos pelo candidato.

### Paridade inicial (20 critérios)
P1.1 Universos distintos; P1.2 BASE04D; P1.3 Handoff; P1.4 Lacunas e Paris. P2.1 Matriz; P2.2 Matriz/Comparabilidade; P2.3 REC10 estrito/REC13A descoberta, inclusive diferença de denominadores, sinais e ordenação; P2.4 Estudo multidimensional. P3.1 Identidade; P3.2 Projeção; P3.3 Escopo; P3.4 Elegibilidade. P4.1 Estado canônico; P4.2 Escolhas; P4.3 Alterações; P4.4 Projeções de jornada. P5.1 Sidecar UX48; P5.2 Hipóteses REC12C; P5.3 Propostas; P5.4 Reconciliação e custo. Todos localizados na inspeção dirigida contra gabarito congelado §§3/5/6. Nenhuma omissão material identificada nesta rodada; não equivale a respostas independentes ou certificação global. Revisar especialmente fronteiras de política (REC10 vs REC13A), identidade e compatibilidade legado, concorrência BASE04E e guardas de grupo antes de aceite.

**Gate B:** candidato e medição inicial concluídos. Próximo: verificar mudanças concorrentes, atualizar AGENTS/índice como candidato de navegação e medir impacto final, review formal e CI. Nenhuma exclusão ou alteração funcional.

## 8. Roteamento candidato e revalidação de concorrência

Commit `056744a5acd118208c185377ac2c522b8024f0a7`: AGENTS.md e índice passam a apontar para PLANNING_CONTRACT como candidato em revisão, sem declarar vigência na main antes do aceite. Política habitual, FIN/LOG, privacidade e retenção preservadas. Header atualizado para refletir medição concluída; seções P1–P5 inalteradas. Árvore completa: 1890→1893 blobs, três adições e duas alterações Markdown, zero deleções e zero diffs não Markdown. Todos os 44 acessos congelados fora de AGENTS mantêm SHA; cinco leituras de AGENTS substituídas deliberadamente pelo novo roteamento.

Concorrência em 16/12/2026: BASE04E #487 HEAD c64a3140, 116 caminhos em duas páginas; UX155 #490 HEAD 21ab8283, 16 caminhos; #367 (1), #365 (1), #287 (5). Nenhuma interseção com os cinco caminhos DOC02C2. BASE04E altera produtores relevantes (base04d_evaluation_model.py, rec06_base_research_model.py e testes); leitura da branch mostra integração proposta de registry semanal revisado ao overlay isolado, com rejeição de sobreposição com BASE04B e conflitos de registros. Não é contrato integrado: main continua congelada. Se BASE04E mergear antes de DOC02C2, reavaliar a admissão semanal, replays e proteção de capacidades, sincronizar main e registrar impacto sobre baseline antes do aceite. Não transportar regras/dados entre branches.

Releitura real de AGENTS 1–100: 3447 bytes, blob `d8239abc8e85a03e4d64de0110498a1083250c78` (+499 por tarefa); mapa do contrato 1–16: 1748 bytes (+19 por tarefa), blob `069ada07a751cc905ae244f864f20c430f269549`. Releitura das seções 17–28, 29–42, 43–54, 55–66, 67–78: respectivamente 3013, 4683, 2463, 3346, 3181 bytes, iguais à seção 7. Mesmo FIN/LOG/política e código/testes. Índice é entrada alternativa e não foi lido na cesta medida, conforme protocolo; não afirmar economia de descoberta independente.

| Tarefa | Doc pré | Doc pós roteamento | Código/testes fixos | Total pós |
|---|---:|---:|---:|---:|
| P1 | 22517 | 12904 | 14321 | 27225 |
| P2 | 28385 | 16682 | 34707 | 51389 |
| P3 | 13944 | 7658 | 18461 | 26119 |
| P4 | 38620 | 11246 | 25087 | 36333 |
| P5 | 19534 | 16232 | 29553 | 45785 |
| Total | 123000 | 64722 | 122129 | 186851 |

Redução documental 47.38%; total controlado 23.77%. 23→22 acessos documentais e 49→48 totais. Métrica dirigida, não tokens efetivos nem latência. Verificados 76 links relativos/internos nos cinco documentos (5 âncoras internas), zero ausentes; 6 links externos não reconsultados nesta verificação estática. Nenhum histórico removido.

**Gate C:** roteamento candidato e medição pós-roteamento concluídos; concorrência sem sobreposição atual. Próximo Gate D: review formal dos 20 critérios contra fontes, correções se necessário, CI final e aceite explícito. Não mergear automaticamente.

## 9. Review formal dirigido — parecer e correções

Review em 16/12/2026 sobre HEAD `66ae6b4238d5e3399721c114fc926d1cd760998f`, main `940959e44b4ac2b0ad6a92bd795368e7dd68fa9e`, branch sincronizada e mergeable. Escopo exclusivamente documental. Releitura integral do candidato, gabarito §§3/5/6 e produtores/testes adicionais; mesmo avaliador, não independente. CI 49869006350 pendente quando consultada; exige nova validação após correções.

| Critérios | Parecer e evidência |
|---|---|
| P1.1–3 | Conforme. BASE04D/REC04, replay 34/39, overlay idempotente, bloqueio de simulação; UX87 seleção mista. Símbolo BASES precisado para trip_plan_model.BASES. |
| P1.4 | Conforme: paris_screen L219–233 confirma direções, amostra, limite e flags false; preferência não veto REC10, lacuna não exclusão. |
| P2.1–2 | Conforme: REC01/REC02 pesos, denominadores, comparabilidade, não dominância, distinto REC10. |
| P2.3 | **P2 corrigido:** qualify_candidates L222–fim usa chave -fração quando há imperdíveis, 1 quando não há (constante comum); ausência não significa cobertura completa. Retifica §5 sem reescrever snapshot. REC13A promising explicita favorável sem desfavorável. Testes REC10 coverage_boundaries/missing_priority_and_long_priority/priorities_and_order e REC13A fourteen_of_fifteen_missing_mandatory/thresholds_and_robust_long. |
| P2.4 | Conforme: normalized_score e decision_readiness independentes; cesta fixa não ranking contextual. |
| P3.1–3 | Conforme: destination_identity, ComparisonDestinations, reconcile_scope; prioridade original, sem persistência, reset pelo chamador. |
| P3.4 | **P2 esclarecido:** itinerary_flow_model.destinations L40–54 inclui escolhas suplementares validadas; ux62_supplemental_outings.supplemental_choices. planning_session.commit_undated_destinations L155–163 exige confirmação. test_ux77_undated_itinerary cobre lote atômico, inválido, etapa, confirmação. |
| P4.1–2 | Conforme: selected_rows L61–90 mantém metadata-only e datas França sem pacote; Itália independente, escolha sem atrações não gera pacote vazio. Leitura conservadora de rascunhos antigos. |
| P4.3 | **P2 corrigido:** travel_optimizer.propose_schedule L90–104 inclui plan_id em proposal_id, não em campo separado. trip_plan_model.apply_proposal L172–fim rejeita plan_id incompatível quando fornecido, aceita ausente e não valida proposal_id como identidade. Não alegar que só propostas legadas carecem do campo. Limite da guarda documentado, eventual fortalecimento exige PR funcional independente e revisão dos consumidores. planning_session._commit L36–70 reconcilia grupos/tarifas, limpa propostas e marca dirty; update_fields valida timing dos grupos. |
| P4.4 | Conforme: timeline organized/dated distinto, board/journey read-only. UX63 group_without_date_is_not_organized/group_period_has_no_fictitious_date e UX154 workspace; mock não prova armazenamento remoto. |
| P5.1–3 | Conforme: UX48 checkout/legado, intervalo pode incluir dias úteis; REC12C project_grouped_outings L399–451 mantém totais/economia/noites None, sem garantia; otimizador bloqueia grupo/descanso, preserva assignments, LOG L3. |
| P5.4 | **P3 esclarecido:** planning_session.save_weekend_groups L72–87 reconcilia tarifas e invalida propostas quando sidecar muda; sessão alterada não é persistência privada. FIN F5 preserva topologia/ocorrências. |

Nenhum P1 remanescente identificado. Achados documentais P2/P3 corrigidos, sem alterar código, dados, testes, workflows ou contratos FIN/LOG. Header atualizado. 20 critérios rastreáveis por inspeção dirigida. Método com cesta e caminho conhecidos, sem tokens reais, não prova latência, descoberta independente ou equivalência integral. Testes lidos, não reexecutados nesta revisão. Todos os originais preservados. Conferir árvore, links e medida final por releitura, concorrência BASE04E e CI do HEAD corrigido.

**Parecer favorável condicionado** à verificação pós-correção, CI verde e aceite explícito do mantenedor dos limites. Não declarar contrato aprovado ainda, não mergear automaticamente, nenhum Gate E autorizado.

## 10. Aceite e encerramento reversível

Mantenedor autorizou expressamente o merge em 16/12/2026, após review formal e comunicação da limitação real de identidade das propostas; autorização registrada no PR #491. CI [49869453787](https://github.com/clevertondecker/europe-trip/actions/runs/49869453787) do HEAD `2f14ff62c936b5a1e08b2eba456c4ef8dd726749` concluída com sucesso nos seis jobs (checks, shards 0–3, validate). Parecer favorável e aceite para navegação canônica, sem exclusão de histórico ou alteração funcional. Não confundir revisão dirigida com avaliação independente.

Main avançou para `42b6a33bd4f2fe11c3ab6f574106d13080bf6483` (UX155 #490, 18 caminhos). Revisão do delta: bandeiras decorativas e hierarquia financeira/visual; nomes e IDs canônicos preservados, nenhuma mudança de regra de domínio ou interseção nos cinco caminhos DOC02C2. Os 49 acessos congelados mantêm seus SHAs na nova main; BASE04E permanece aberta e não é contrato vigente. Sincronização usa árvore integral da nova main com somente os cinco caminhos documentais do PR, sem descartar UX155. Métrica pós-review (65.514/123.000 bytes documentais, 187.643/245.129 total; redução 46,74%/23,45%) é snapshot anterior ao encerramento, já registrada no corpo do PR; não afirmar medida idêntica após mudança de status.

AGENTS, índice e contrato formalizam aceite. CI do HEAD de encerramento/sincronização deve passar antes do squash merge autorizado. Nenhum Gate E ou mudança funcional autorizado; DOC02D permanece etapa separada.
