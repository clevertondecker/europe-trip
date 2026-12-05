# BASE01 — Auditoria de elegibilidade (04/12/2026)

Baseline [a3b6c5a](https://github.com/clevertondecker/europe-trip/commit/a3b6c5ade988a7ea11afebb4184d1041a8b37a15); DATA47D e ARCH-A integrados. UX134 (#287) é planejamento, fora do escopo. Nenhum acesso a dados privados.

## Matriz de capacidades atual

REC04 é a política existente: base_options(include_candidates=True) reúne exploração e pesquisa ampliada, com 30 cidades históricas + Angers, Le Mans, Annecy e Rennes (DATA23). As quatro bases oficiais têm 72 linhas na matriz de atrações (18 destinos por base). As demais podem ser comparadas e selecionadas em cenário, mas não adotadas no TripPlan. Comparável significa elegível ao motor, não cobertura suficiente.

| Cidades | Pesquisa/perfil/comparação/seleção hipotética | TripPlan e persistência oficial | Matriz clássica de atrações | Adequação |
|---|---|---|---|---|
| Mulhouse, Strasbourg, Metz, Nancy | Sim | Sim | Sim | Não determinada |
| Colmar, Sélestat, Saint-Louis, Belfort, Besançon, Thionville, Haguenau, Saverne, Reims, Lille, Arras, Dijon, Angers, Le Mans, Annecy, Rennes | Sim | Não | Não | Não determinada |
| Freiburg, Offenburg, Kehl, Karlsruhe, Baden-Baden, Saarbrücken, Trier, Lörrach, Aachen | Sim | Não | Não | Não determinada |
| Arlon, Liège, Namur, Luxembourg City, Esch | Sim | Não | Não | Não determinada |
| Basel (controle suíço) | Destino catalogado; não base candidata | Não | Não | Fora do universo atual |

A suíte BASE01 emite matriz individual REC04 e verifica as três classes experimentais (Colmar, Freiburg, Basel), sem relaxar a produção. Basel não é uma das 34 cidades: não confundir destino com base. Não adicionar a Suíça por efeito colateral.

## Impedimentos comprovados e consumidores

| Contrato / evidência | Causa / efeito | Ação piloto |
|---|---|---|
| trip_plan_model.BASES, validate_plan; planning_store.create_from_legacy/change_plan; planning_workflow_model.preview_settings/compare_alternative; city_decision_model.review_base_application | Validação v1 restringe bases; comparador hipotético contorna apenas validação de base, não autoriza adoção | Habilitar somente após revisar todos os consumidores; preservar revisão, restauração e backups |
| base_scenario_model.base_options, official_supported vindo de exploration e False no overlay; REC04 cruza BASES e SUPPORTED_ROUTE_BASES | Políticas duplicadas e rótulos que podem divergir | Derivar capacidade oficial de um contrato; não igualar suporte a cobertura |
| base_scenario_impact.SUPPORTED_ROUTE_BASES | Bloqueia projeção de impacto fora das quatro, apesar de referências REC06/08 | Usar contrato de custos parcial existente sem inventar tarifa |
| attractions_model.VALID_BASES, validate_attractions, validate_routes, places_for_base, route_for | Validação exige 5 atrações por base e matriz cartesiana completa; places_for_base requer coordenadas e rota; package_cost já tolera rota ausente | Separar validade de datasets históricos de suporte de plano; reutilizar projeção logística e representar ausências |
| advisor_finance.city_reference_rent; unified_budget; official_budget_model.official_budget_for_plan | Referência histórica de moradia depende de catálogo original; oficial mantém cenário de planilha; package_cost mantém desconhecidos | Preservar fallback explícito, não promover hipótese a orçamento oficial |
| calendar_assignment_validation, planning_store.add_assignment | Calendário valida estágio França, instalação e trabalho; não depende diretamente da cidade, mas mutação valida TripPlan | Manter calendário independente de evidência incompleta; revisar rótulo de estágio antes de suportar exterior |
| continuity_archive_model.make_archive/validate_archive/import_archive; validate_flow_backup | Validação canônica de plano bloqueia backup de base não admitida | Testar roundtrip sintético/local e persistência GCS fake antes de habilitar |
| app.py, base_change_ui, city_decision_ui, planning_context_ui, travel_advisor_ui, attractions_ui | Superfícies de seleção e projeções precisam ser revisadas individualmente | Inventário de call sites e AppTests antes de alterar allowlist |

O teste de inventário estático emite referências de todos os módulos Python raiz a BASES, VALID_BASES, SUPPORTED_ROUTE_BASES, flags de capacidade e funções de entrada relevantes. O resultado é uma trilha reproduzível de revisão, não um grafo transitivo exaustivo; verificar também consumidores por literal, UI e import dinâmico. Sem clone local por DNS; CI executará experimentos sintéticos. Sem teste autenticado ou GCS real. Não inferir que todo consumidor aceitará nova base apenas porque orçamento puro consegue calcular subtotal.

## Revisão dos experimentos

A [CI inicial](https://github.com/clevertondecker/europe-trip/actions/runs/47354823012) passou 1.904 testes: REC04 confirmou 34 opções, quatro oficiais; referências históricas de ida Colmar→Strasbourg 27 min, Freiburg→Strasbourg 64 min, Basel sem valor no adaptador consultado. Isso não representa viabilidade em 2027. O novo teste relaxa apenas a validação do TripPlan, em escopo temporário, e exercita Colmar com catálogo real, passeio, calendário, orçamento parcial, projeção de simulação, arquivo de continuidade e transporte GCS simulado; testa separadamente os bloqueios de places_for_base, validate_routes e scenario_impact. A CI do novo HEAD deverá confirmar os resultados. Sem alteração do código produtivo. O número de candidatas deixa de ser uma assertiva fixa; continua medido e confrontado com o catálogo.

## Piloto proposto: Colmar (a aprovar)

Já é destino na matriz clássica (identidade e coordenadas), cidade francesa em EUR, possui referências REC06 e suporte exploratório. Reduz variáveis de moeda, país e estágio em relação a Freiburg. Não é recomendação de viagem. Primeiro validar seleção e projeções, depois habilitar apenas Colmar no contrato oficial, mantendo originais. Rejeitar expansão em massa ou matriz artificial preenchida com zero. Critérios: criação/mutação, passeio e calendário, orçamento parcial coerente, simulação, backup e recuperação com mock de armazenamento, AppTest; regressão das quatro bases; sem alteração de schema sem justificativa.

## Roadmap mínimo

- BASE01 (este PR): auditoria, matriz e experimentos de fronteira. Não habilita cidade.
- FIN01 integração DATA47B independente: preço e prazo qualificados, adoção explícita REC08/FIN02, origem e deduplicação, sem mutação oficial.
- BASE02 piloto após aprovação BASE01; revisar evidência do experimento e consumidores antes de ampliar.
- REC: reaproveitar comparação REC08/09/10 e UX44; custos comuns vs incrementais, trabalho remoto junto à moradia, incertezas; só mudar o que os fluxos não cobrem.
- UX: validar jornada wishlist → comparação → simulação → roteiro → escolha → orçamento; corrigir handoffs comprovados, não novo estado.
- DATA47E: recalcular DATA47D no catálogo e priorizar lacunas capazes de alterar escolhas, não 100%. Pode ocorrer em paralelo apenas se pesquisa executável e relevante.
- ARCH-B amplo, expansão do catálogo e UX134 ficam em espera. Consolidação pontual dentro de integração, sem duplicar políticas.

Os experimentos deste PR não habilitam uma nova base em produção nem executam GCS real. Métricas DATA47D não recalculadas nesta etapa; devem ser verificadas antes da pesquisa dirigida.

**Nota BASE02:** esta auditoria registra o estado histórico de 04/12/2026 anterior à habilitação de Colmar. Os experimentos passam a ser regressões do piloto real no PR BASE02, sem alterar a matriz documental congelada.