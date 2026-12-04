# LOG01B — diagnóstico e validação
Estado: implementação inicial, CI pendente. Baseline aprovada no run 47407984971: 2.006 pares, 612 núcleo, 356 qualificados, 341 sem tempo primário (262 ferroviários e 79 integrais), 299 com referência aninhada, 188 candidatos ferroviários não-pernoite e 4 diferenças de projeção.

## Divergências localizadas
A LOG01A aprovada identifica uma divergência em cada base abaixo. A inspeção do dataset rec06_base_research_2026_11.json e da precedência literal rec06.get(key) / rec06.get(source_key) identifica a causa: planejamento transformava luxembourg em luxembourg_city; a referência é cadastrada na chave pública luxembourg. Cada opção é trem + transporte urbano entre estações parisienses, não mínimo ferroviário. As datas/tempos são observações históricas, não horários 2027.

| Origem | Destino UX503 / planejamento anterior | REC06 integral | Fonte | Consulta |
|---|---|---:|---|---|
| angers | luxembourg / luxembourg_city | 307 min | https://www.sncf-connect.com/train/horaires/angers/luxembourg | 2026-12-01 |
| annecy | luxembourg / luxembourg_city | 442 min | https://www.sncf-connect.com/train/horaires/annecy/luxembourg | 2026-12-01 |
| le_mans | luxembourg / luxembourg_city | 243 min | https://www.sncf-connect.com/train/horaires/le-mans/luxembourg | 2026-12-01 |
| rennes | luxembourg / luxembourg_city | 303 min | https://www.sncf-connect.com/train/horaires/rennes/luxembourg | 2026-12-01 |

O caminho antigo não encontra esses registros pela chave; a caracterização completa da célula e eventual evidência alternativa é registrada por LOG01B_BEFORE_DIFFERENCE na CI, não presumida. A correção mantém IDs de catálogo e TripPlan, normaliza pesquisa dentro de get_rail_evidence e mantém o vínculo literal de REC06 composto. Nenhuma transferência de composição entre estações. A diferença de finalidade do known_route histórico é legítima e mantida, inclusive seus metadados.

## Precedência e alternativa
complete_nonrail_reference exige category=no_time, portanto a hipótese de combinar um tempo ferroviário selecionado com uma opção integral selecionada não ocorre em células válidas. Não alterar REC10. selected_duration descreve a observação selecionada: para histórico, fonte/data da linha selecionada e estações somente quando a observação exata é inequívoca; para referência indicativa, seus próprios campos; para integral, dados da opção selecionada. O campo de trem permanece nulo no caso integral. A qualificação não equivale a operação. Preservar a distinção entre metadados de reconsulta e metadados da duração. Preferida a pequena extração em rail_pair_projection_model, sem módulos novos de produção, em vez de um resolvedor paralelo. UX97 e planejamento consomem selected_duration de decorate_comparison live; projeções históricas permanecem sem esse campo.

## Validação pendente
O teste de integração registra LOG01B_BEFORE_DIFFERENCE por par e LOG01B_BEFORE/AFTER/TIMING. Valores antes/depois e benchmarks do novo HEAD dependem da CI; baseline conhecida da LOG01A não é um resultado pós-implementação. O teste compara todos os pares de mesmo escopo através do resolvedor unitário real e matriz real. A auditoria mantém modo explícito legado para reproduzir diferenças, sem mascarar métricas. A suite integral verifica REC02, REC10, REC11 e regressões. A LOG01C deverá consumir selected_duration com seus próprios requisitos de modalidade, agenda e viabilidade; LOG01D continua responsável por tarifas. Sem alteração de horário, retorno, custo ou lógica financeira. Sem execução local disponível nesta etapa.

## Complemento de integração e proveniência
A semântica temporal de overlays aditivos passa a vir do contrato responsável pela duração (gap_evidence_type, duration_kind REC06, tipo de fonte do overlay); não herda fastest_provenance de snapshot ROUTES7 que possa representar outra observação. O painel UX87 identifica duração e fonte selecionadas separadamente das alternativas; REC11 usa a proveniência selecionada em células live, sem alterar sua classificação histórica nem promover evidência. Teste adicional exercita build_recommendation_matrix → evaluate_matrix (REC02/REC10) → classify_evidence (REC11) sobre os quatro pares reais, sem mocks. Medições e regressões integrais ainda pendentes; não foi introduzido cache de produção.
