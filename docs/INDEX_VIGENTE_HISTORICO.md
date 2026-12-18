# Índice documental — Nossa Europa 2027

O código e os checks da branch integrada prevalecem sobre descrições históricas.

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
| Conectividade habitual e restrições temporárias | [Política vigente](POLITICA_CONECTIVIDADE_HABITUAL.md) | Regra geral para pesquisas DATA e comparações; operação real é verificada nas datas da viagem |
| Retorno, fuso, conexões | `rail_temporal_contract.py`, `rail_transfer_contract.py`, `weekend_return_validation_model.py` | Contratos vigentes: data e horário devem ser comprovados |
| Acesso urbano e caminhada | `dq30_walking_access_model.py`, `data8_local_access_model.py` | Evidências distintas: documentada ≠ hipótese editorial |
| Validação automatizada | [validate.yml](../.github/workflows/validate.yml) | Workflow vigente, Python 3.11 |
| Financeiro — contratos e recuperação seletiva | [Contrato financeiro (piloto DOC02B)](FINANCIAL_CONTRACT.md) | Entrada canônica aprovada no Gate B; código/testes integrados prevalecem, histórico preservado |
| Logística — contratos e recuperação seletiva | [Contrato logístico (DOC02C1)](LOGISTICS_CONTRACT.md) | Entrada canônica aprovada no gate DOC02C1; política habitual, código/testes e evidência original prevalecem |
| Planejamento — contratos e recuperação seletiva | [Contrato de planejamento (DOC02C2)](PLANNING_CONTRACT.md) | Entrada canônica aprovada no gate DOC02C2; capacidades, escopo, TripPlan e grupos distintos; código/testes e contratos FIN/LOG prevalecem |
| Arquitetura, estado, continuidade e integrações | [Contrato técnico (DOC02D1)](ARCHITECTURE_CONTRACT.md) | Entrada canônica aprovada pelo mantenedor; código/testes integrados prevalecem; privacidade, identidade e persistência são fronteiras distintas |
| UX, navegação e QA visual | [Contrato UX (DOC02D2)](UX_CONTRACT.md) | Entrada canônica aprovada pelo mantenedor; comportamento integrado prevalece; QA estrutural não comprova aparência |
| Pesquisa, proveniência e qualidade de dados | [Contrato de pesquisa (DOC02D3)](RESEARCH_CONTRACT.md) | Entrada canônica aprovada pelo mantenedor; política habitual, catálogo de fontes, evidência original e contratos de domínio prevalecem |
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
| Pesquisa e evidências | `ux132_coverage_page.py`, `rec05_priority_research_ui.py`, `tools/candidate_coverage_audit.py` | DATA24 e D-004, `ux133a_coverage_model.py`, `evidence_validation.py`, `rec05_priority_research_model.py`, `data47d_decision_sufficiency_model.py` (auditoria offline); diagnóstico editorial, suficiência decisória e pendências do roteiro têm escopos distintos |
| Interface e navegação | `app.py`, `ux64_navigation_ui.py`, `ux504_guided_journey_ui.py` | `ux_navigation.py`, `ux64_navigation_model.py`, `ux_widget_state.py`, `rec03a_session.py`, `rec03b_handoffs.py` |
| Persistência e estado | `continuity_ui.py`, `planning_session.py`, `sidebar_account_ui.py` | `planning_store.py`, `plan_read_models.py`, `continuity_archive_model.py`, `private_continuity_store.py`, `public_plan_safety.py` |
| Integrações externas | `app.py`, `drive_sync.py`, `commons_client.py` | Drive somente leitura, GCS privado e fontes/fotos públicas; credenciais fora do repositório |
| Pesquisa e auditoria offline | `tools/`, `scripts/`, CI | `tools/validate_research_data.py`, `tools/audit_root_module_reachability.py`, `tools/candidate_coverage_audit.py`; evidências em data/ e docs/audits/ |

## Limites da arquitetura e da auditoria

- `app.py` concentra bootstrap, restauração, sincronização Drive, callbacks e despacho de páginas; reutilizar as extrações ARCH12 sem transferir código por estética.
- A fachada `routes7_comparison_projection.py` reexporta a projeção compartilhada, sem motor concorrente. Preservar o contrato de importação enquanto houver consumidores.
- A auditoria de alcance da CI verifica imports dos módulos raiz; não certifica a utilidade de toda ferramenta, nem cobre automaticamente imports dinâmicos não literais. Antes de remover código, verificar referências, finalidade operacional, scripts, testes e compatibilidade.
- O histórico de inventário e limpeza está em [ARCH15E / ARCH-A](ARCH15E_ORPHAN_MODULES_AUDIT.md). O estado dos PRs e da CI deve ser consultado diretamente no GitHub.

## Documentação histórica, preservar sem reescrever

| Documento | Interpretação correta |
|---|---|
| [AGENTS_COORDINATION.md](https://github.com/clevertondecker/europe-trip/blob/74e3a5d8f849078345512b683d8f7e505d0dbd9f/AGENTS_COORDINATION.md) | Plano de três agentes de fase anterior; não é a lista atual de PRs abertos |
| [ARCH_STABILIZATION_PLAN.md](ARCH_STABILIZATION_PLAN.md) | Plano original de arquitetura; iniciativas implementadas parcialmente ou em fases posteriores |
| [DQ31_LOGISTICS_FIRST_AUDIT.md](DQ31_LOGISTICS_FIRST_AUDIT.md) | Evidências e decisões da fase DQ 3.1, não cálculo de viagem completa |
| [UX503_DESTINATION_LED_BASE_COMPARISON.md](UX503_DESTINATION_LED_BASE_COMPARISON.md) | Entrega da comparação por wishlist; consultar código para alterações posteriores |
| [ARCH14_PERFORMANCE_BASELINE.md](ARCH14_PERFORMANCE_BASELINE.md) | Microbenchmark de CI da época, não SLA de produção |
| [ARCH10B_DOCUMENTARY_EQUIVALENCE.md](ARCH10B_DOCUMENTARY_EQUIVALENCE.md) | Auditoria de paridade; não converter divergências documentais silenciosamente |
| [Arquivo histórico](archive/README.md), relatórios `RELATORIO_*`, prompts `PROMPT_*` | Registro histórico de decisões, não requisitos automaticamente vigentes |

## Semântica que não deve ser perdida

1. Tempo de **ida** não é ida/volta. O retorno necessita observação própria.
2. Deslocamento **local** não requer trem intermunicipal, mas o acesso urbano ainda pode ser desconhecido (`None` não vira zero).
3. Um mínimo publicado sem horário e estação na data não garante passeio.
4. Custos incompletos, ingresso desconhecido e visita externa têm escopos diferentes; ver DATA8.
5. `TripPlan` é o estado oficial; favoritos e comparações exploratórias são read-only até ação explícita.
6. Comparações multicritério somente se dados e cenários forem equivalentes. Cobertura documental não equivale a nota de qualidade ou viabilidade.
7. Dados em `data/user_plans/` requerem decisão separada de privacidade/retenção; não remover ou expor por ajustes documentais.

8. Verbas já consideradas não são somadas novamente; saldo nominal de provisão e margem não são dinheiro livre garantido. Caução, reservas, hipóteses e compromissos têm estados próprios. Tarifas condicionais não provam tarifa normal, e observação parcial de alimentação não representa cesta mensal.
9. Extrações de interface preservam contratos, fontes, fotos licenciadas e ações canônicas, com regressões verificáveis. QA estrutural não certifica a aparência real nem persistência externa autenticada.

## Ciclo de vida e recuperação documental

A política de fechamento de PR está em [AGENTS.md](../AGENTS.md). Documentos substituídos ou executados podem ser consultados no commit original, sem segunda cópia na árvore vigente. Não utilizar tetos, cestas e configurações de novembro de 2026 como premissas atuais.

**DOC01 / [PR #482](https://github.com/clevertondecker/europe-trip/pull/482):** [manifesto de classificação e recuperação](https://github.com/clevertondecker/europe-trip/blob/6f4e31a2ff42f83350ec8e833dcd0f3fc3e10767/docs/audits/doc01a_candidate_dependency_review_2026_12.tsv) (176 candidatos; 37 propostas aprovadas; caminho, origem, condição, substituto e permalink por linha). [Auditoria e plano aprovados](https://github.com/clevertondecker/europe-trip/blob/bb1beb9816c6f2b05bc8321ad246e4aecc6f9e2d/docs/audits/DOC01A_INITIAL_INVENTORY.md). Relatórios e evidências substitutos continuam versionados.

Baselines históricos (não indicadores atuais):

- [DATA44C, #324](https://github.com/clevertondecker/europe-trip/pull/324): alvo de 300/374 pares prioritários, 80%; não inferir resultado não confirmado. [DATA50B2](audits/DATA50B2_RESEARCH_ROUNDS.md): 19 composições e 8/13 destinos públicos por base; não identifica cesta privada de 14 destinos.
- [DATA51A, #396](https://github.com/clevertondecker/europe-trip/pull/396): CI histórica 47870772036 confirmou 281/340 requisitos, 348/442 ocorrências, sete baselines completas, zero hipóteses REC12D2 aptas à revisão bilateral. Paris obrigatório é sensibilidade, não alteração de escopo. [DATA51C1](audits/DATA51C1_DIRECTED_LOGISTICS.md): 55 admissões em 128 tentativas, 108 pares, sem equivalência à viabilidade operacional.
- [LOG01C1](audits/LOG01C1_CONSULTATION.md): 345 oportunidades, 42 referências não aninhadas; [DATA63](audits/DATA63_PRIORITY_BASES.md): 29 admissões, duas referências Paris mantidas, Riquewihr diferida. Preservar ledgers, fontes e hashes.
- [Pesquisa das cinco bases](../PESQUISA_COMPARATIVA_5_BASES_2027.md) e [pacotes de pesquisa](CITY_RESEARCH_PACKS_1_2_3_RESULTS.md): janelas, universos e lacunas históricos. Os relatórios [custos/logística](archive/PESQUISA_CUSTOS_LOGISTICA_NOV2026.md), [conciliação alimentar](archive/PESQUISA_COMPLEMENTAR_GASTOS_NOV2026.md) e [lua de mel](../RELATORIO_REVISAO_LUA_DE_MEL_ITALIA_2027.md) preservam fontes e resultados parciais, não cotações futuras.
- Ficha inicial e propostas UX106/109/124B/124C foram substituídas pela ficha única e [registro de implementação UX124B](ux124b_implementation_review.md), mantendo ressalvas de QA e testes. O antigo painel redundante de roteiro (UX46) não deve ser recriado. Não interpretar proposta documental como implementação comprovada.

## Como validar

```bash
python -m compileall -q .
python tools/validate_research_data.py
python tools/audit_root_module_reachability.py
python -m unittest discover -s tests -v
```

**Importante:** este índice não introduz motor logístico, consolidação de dados de 2027, mudança de persistência ou ranking automático.

## Encerramento DOC02F

Auditoria dirigida da main `523f95c3c941846f6cff2fb3ffefd450ee69de24`: 358 links locais sem destinos ausentes, 29 âncoras internas dos contratos válidas e cinco referências históricas canônicas recuperáveis. DOC02E (#497) removeu 35 documentos históricos e um inventário preliminar, preservando 19 candidatos. Reconciliação dirigida dos PRs #499 e #500 nos contratos financeiro, planejamento, UX e arquitetura; sem novas exclusões ou mudanças funcionais.

| Domínio | Redução documental histórica | Redução do contexto total histórico |
|---|---:|---:|
| Financeiro | 36,95% | 21,33% |
| Logística | 66,02% | 35,36% |
| Planejamento | 46,74% | 23,45% |
| Arquitetura | 34,82% | 11,89% |
| UX | 56,05% | 27,69% |
| Pesquisa | 52,04% | 30,68% |

Métricas das rodadas históricas A–D, não nova medição de tokens nem certificação integral de equivalência semântica. Encerramento condicionado à revisão e CI deste PR; manter governança do AGENTS.md.
