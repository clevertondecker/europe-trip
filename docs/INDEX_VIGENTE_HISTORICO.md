# Índice documental — Nossa Europa 2027

**Atualizado:** 04/12/2026 · **referência:** `main` em `12f3fa4` (antes deste incremento ARCH-A).

Este índice distingue **documentação operacional vigente**, **snapshots de pesquisa** e **relatórios históricos**. A data e o estado indicados abaixo não significam que uma rota, preço, horário ou reserva sejam válidos para 2027.

## Fonte da verdade por assunto

| Assunto | Documento/código a consultar | Estado |
|---|---|---|
| Como executar e navegar | [README.md](../README.md) e `app.py` | Vigente; comportamento do código prevalece |
| Roteiro aprovado e estado da sessão | `trip_plan_model.py`, `planning_session.py`, `planning_store.py` | Contrato vigente; não modificar por leitura exploratória |
| Evidência histórica ferroviária | `evidence_query_model.py`, `rail_evidence_unified_model.py`, `routes7_reference_model.py` | Vigente, sujeito à proveniência documentada |
| Seletor da evidência histórica | `evidence_query_model.py` → `rail_evidence_unified_model.py` | Seleção e proveniência de observações de ida, não viabilidade |
| Projeção ferroviária compartilhada | `rail_reference_projection_model.py` | Projeção canônica; categorias históricas, indicativas, locais e desconhecidas |
| Compatibilidade da apresentação antiga | `routes7_comparison_projection.py` | Fachada dos imports anteriores; não é segunda implementação |
| DQ 3.2 e UX503 | `dq32_macro_opportunities_model.py`, `ux503_destination_base_comparison_model.py` | Consumidores da projeção sem modificar wishlist/TripPlan |
| Inventário documental | `rail_gap_coverage_audit_model.py` e `rail_component_contract.py` | Cobertura e pendências por componente, **não** motor de viabilidade |
| Pesquisa ampliada DATA 9 | [DATA9_RAIL_GAPS_2026_11.md](research/DATA9_RAIL_GAPS_2026_11.md) | Snapshot histórico de 2026, não horários 2027 |
| Inventário 30×46 | [DATA9_1_COVERAGE_AUDIT_2026_11.md](research/DATA9_1_COVERAGE_AUDIT_2026_11.md) | Auditoria do snapshot 18/11/2026 |
| Retorno, fuso, conexões | `rail_temporal_contract.py`, `rail_transfer_contract.py`, `weekend_return_validation_model.py` | Contratos vigentes: data e horário devem ser comprovados |
| Acesso urbano e caminhada | `dq30_walking_access_model.py`, `data8_local_access_model.py` | Evidências distintas: documentada ≠ hipótese editorial |
| Validação automatizada | [validate.yml](../.github/workflows/validate.yml) | Workflow vigente, Python 3.11 |
| Segurança de publicação de planos | `public_plan_safety.py` e `private_continuity_store.py` | Separar repositório público de dados privados |

## Histórico de integração de novembro (não é o estado atual)

- **DATA 9.1 / PR #136** já foi incorporado à `main` e fornece 30 bases × 46 destinos no snapshot histórico, sem horários futuros garantidos.
- **PR #137** corrigiu o score do consultor: o dobro do tempo de ida é somente uma penalidade editorial, não retorno documentado.
- **PR #139** foi integrado à `main` e introduziu a projeção compartilhada, mantendo a fachada de compatibilidade da UX503.
- **PR #138** foi integrado à `main` e acrescentou o inventário documental por componente; consulte `docs/LOGISTICS_COMPONENT_BACKLOG_CONTRACT.md`. Ele **não comprova** retorno, última milha, horário nem tarifa de 2027.
- **A PoC do avaliador temporal/multicritério permanece externa ao repositório**, sem API pública nem integração à interface.
- Este trecho registra o estado de integração após #137, #139 e #138, em 18/11/2026. Para merges futuros e o estado do CI, prevalecem os commits e checks do GitHub.

## Mapa dos domínios (pontos de entrada e contratos principais)

Inventário inicial por responsabilidade, não uma proposta de mover diretórios. Nomes abaixo são pontos de orientação no código; não representam um grafo exaustivo de dependências.

| Domínio | Entrada / consumidores | Contratos e fontes principais |
|---|---|---|
| Destinos e atrações | `ux501_destination_discovery_ui.py`, `attractions_ui.py`, `ux502_destination_interests_model.py` | `destination_identity.py`, `catalog.py`, `attractions_model.py`, `trip01_supplemental_discovery.py`; catálogos em data/ |
| Cidades-base | `rec03a_suggestions_ui.py`, `base_explorer_ui.py`, `ux124_city_profile_ui.py` | `base_scenario_model.py`, `base_research_expanded_model.py`, `rec04_candidate_capabilities.py`, `comparison_destinations_model.py`; candidatos não equivalem a bases oficiais do TripPlan |
| Transporte e logística | `rec06_base_research_model.py`, `rec10_recommendation_policy.py`, comparação UX503 | `evidence_query_model.py`, `rail_evidence_unified_model.py`, `rail_reference_projection_model.py`, `rail_component_contract.py`, `rail_temporal_contract.py`, `rec11_evidence_model.py`; ida, retorno e qualidade separados |
| Hospedagem | `housing_assisted_ui.py`, `housing_finance_ui.py`, REC08 | `housing_short_stay_research_model.py`, `data26a_housing_evidence_model.py`, `housing_finance_model.py`, `quote_research_model.py`; referências e cotações privadas distintas |
| Trabalho remoto e custo de vida | Perfis de cidade, comparação econômica e cobertura | `dq20_urban_life_model.py`, `dq21_living_model.py`, `rec08_economic_comparison_model.py`, `rec09_base_fit_model.py`, `data24_d004_audit_model.py` |
| Financeiro | `app.py`, `budget_sections_ui.py`, `rec08_economic_comparison_ui.py` | `official_budget_model.py`, `unified_budget.py`, `money_units.py`, `ux44_finance_comparison_model.py`; premissas Drive e projeções do plano |
| Roteiro e calendário | `itinerary_flow_ui.py`, `ux_planning_journey_ui.py`, `smart_calendar_ui.py` | `trip_plan_model.py`, `planning_session.py`, `itinerary_flow_model.py`, `calendar_assignment_validation.py`, `ux48_weekend_groups_model.py` |
| Pesquisa e evidências | `ux132_coverage_page.py`, `rec05_priority_research_ui.py` | DATA24 e D-004, `ux133a_coverage_model.py`, `evidence_validation.py`, `rec05_priority_research_model.py`; diagnóstico editorial não é pendência do roteiro |
| Interface e navegação | `app.py`, `ux64_navigation_ui.py`, `ux504_guided_journey_ui.py` | `ux_navigation.py`, `ux64_navigation_model.py`, `ux_widget_state.py`, `rec03a_session.py`, `rec03b_handoffs.py` |
| Persistência e estado | `continuity_ui.py`, `planning_session.py`, `sidebar_account_ui.py` | `planning_store.py`, `plan_read_models.py`, `continuity_archive_model.py`, `private_continuity_store.py`, `public_plan_safety.py` |
| Integrações externas | `app.py`, `drive_sync.py`, `commons_client.py` | Drive somente leitura, GCS privado e fontes/fotos públicas; credenciais fora do repositório |
| Pesquisa e auditoria offline | `tools/`, `scripts/`, CI | `tools/validate_research_data.py`, `tools/audit_root_module_reachability.py`, `tools/candidate_coverage_audit.py`; evidências em data/ e docs/audits/ |

## Estado de referência e limites de ARCH-A

- A árvore Git de `12f3fa4` contém 1.056 arquivos: 281 na raiz (254 módulos Python), 315 em tests/ e 310 em docs/. `app.py` tem 1.857 linhas. São indicadores de inventário, não metas de redução.
- [CI da main](https://github.com/clevertondecker/europe-trip/actions/runs/47252740371): 1.894 testes em 614,370 s; único módulo raiz reportado como inalcançável: `arch14_macro_coverage_cache` (allowlist histórica).
- O cache ARCH14 foi isolado como ferramenta diagnóstica em tools/, preservando o benchmark e testes. Ele não acelera a página UX133A. O microbenchmark da main mediu 195,463 ms frio, 0,303 ms quente e 271,117 ms após invalidação; não mede rerun real nem justifica cache novo.
- `app.py` concentra bootstrap, restauração, sincronização Drive, callbacks e despacho de páginas. As extrações ARCH12 existentes continuam; reduzir linhas por transferência mecânica não é objetivo.
- A fachada `routes7_comparison_projection.py` reexporta a projeção compartilhada, sem motor concorrente. Mantê-la até demonstrar que consumidores não precisam do contrato de importação.
- O PR [#336](https://github.com/clevertondecker/europe-trip/pull/336) trata suficiência decisória; [#287](https://github.com/clevertondecker/europe-trip/pull/287) trata múltiplos roteiros privados. Ambos estavam draft na referência de 04/12; este incremento não altera seus arquivos.
- Próximo passo: validar consumidores e casos de restauração antes de consolidar estados; medir chamadas e tempos da UX133A/REC06 no fluxo real antes de otimizar. Não há evidência atual de gargalo produtivo suficiente para justificar cache novo.

## Documentação histórica, preservar sem reescrever

| Documento | Interpretação correta |
|---|---|
| [AGENTS_COORDINATION.md](../AGENTS_COORDINATION.md) | Plano de três agentes de fase anterior; não é a lista atual de PRs abertos |
| [ARCH_STABILIZATION_PLAN.md](ARCH_STABILIZATION_PLAN.md) | Plano original de arquitetura; iniciativas implementadas parcialmente ou em fases posteriores |
| [DQ31_LOGISTICS_FIRST_AUDIT.md](DQ31_LOGISTICS_FIRST_AUDIT.md) | Evidências e decisões da fase DQ 3.1, não cálculo de viagem completa |
| [UX503_DESTINATION_LED_BASE_COMPARISON.md](UX503_DESTINATION_LED_BASE_COMPARISON.md) | Entrega da comparação por wishlist; consultar código para alterações posteriores |
| [ARCH14_PERFORMANCE_BASELINE.md](ARCH14_PERFORMANCE_BASELINE.md) | Microbenchmark de CI da época, não SLA de produção |
| [ARCH10B_DOCUMENTARY_EQUIVALENCE.md](ARCH10B_DOCUMENTARY_EQUIVALENCE.md) | Auditoria de paridade; não converter divergências documentais silenciosamente |
| Relatórios `RELATORIO_*`, prompts `PROMPT_*` | Registro histórico de decisões, não requisitos automaticamente vigentes |

## Semântica que não deve ser perdida

1. Tempo de **ida** não é ida/volta. O retorno necessita observação própria.
2. Deslocamento **local** não requer trem intermunicipal, mas o acesso urbano ainda pode ser desconhecido (`None` não vira zero).
3. Um mínimo publicado sem horário e estação na data não garante passeio.
4. Custos incompletos, ingresso desconhecido e visita externa têm escopos diferentes; ver DATA8.
5. `TripPlan` é o estado oficial; favoritos e comparações exploratórias são read-only até ação explícita.
6. Comparações multicritério somente se dados e cenários forem equivalentes. Cobertura documental não equivale a nota de qualidade ou viabilidade.
7. Dados em `data/user_plans/` requerem decisão separada de privacidade/retenção; não remover ou expor por ajustes documentais.

## Como validar

```bash
python -m compileall -q .
python tools/validate_research_data.py
python tools/audit_root_module_reachability.py
python -m unittest discover -s tests -v
```

**Importante:** este índice não introduz motor logístico, consolidação de dados de 2027, mudança de persistência ou ranking automático.
