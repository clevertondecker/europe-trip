# LOG01B — Resolução compartilhada de evidências logísticas

## Estado e dependência

Proposta para implementação, ainda não executada. BASE03B (#342) integrada à main; 34 bases oficiais, matriz legada de 4 × 18 = 72 pares e 612 pares dirigidos no catálogo principal. LOG01A (#343) integrada à main no commit 168477f10b2b04ab6c2be431f8797339a838d31f após aprovação da CI 47407984971 do HEAD b2c2234 (1.944 testes, 0 falhas, 3 skips). Baseline confirmada: 2.006 pares, 612 núcleo, 68 suplementares, 1.326 apenas descoberta; 356 qualificados no núcleo, 341 sem duração primária (262 ferroviários, 79 integrais), 299 com referência aninhada, 188 candidatos ferroviários não-pernoite afetados pela guarda de duração; 4 diferenças entre projeções. Esses números são diagnóstico e não confirmação operacional. Reproduzir a auditoria antes de implementar. Não confundir escopo de 612 pares com cobertura de evidência útil. Não pressupor resultados da auditoria. Este PR permanece draft de prompt; a dependência foi integrada e a branch é reconciliada com a main antes da implementação. O diff isolado deve conter somente LOG01B.

## Papel e objetivo

Atue como Staff Software Engineer especialista em Python, arquitetura pragmática, Streamlit e evidências logísticas multimodais.

O aplicativo é pessoal: escolher cidade-base e planejar passeios durante trabalho remoto. A BASE03B habilitou todas as cidades pesquisadas, mas a comparação de bases e o planejamento oficial ainda interpretam parte das evidências por caminhos distintos. O planejamento parcial já possui planning_reference, mas consumidores antigos leem campos da matriz congelada. Não criar um novo motor, nem solucionar isso copiando números de pesquisa para campos legados que implicitamente habilitam estimativas, custos ou agenda.

Objetivo desta etapa: resolver uma mesma referência dirigida de modo consistente e rastreável no caminho contemporâneo de comparação e planejamento, com diferenças de finalidade explícitas. Aumentar reutilização de dados existentes, sem aumentar artificialmente cobertura ou viabilidade. LOG01C cuidará da adoção funcional pelos consumidores; LOG01D, de tarifas e orçamento.

## 1. Começar pela evidência da LOG01A

- Ler o relatório de auditoria, o código, os testes e os logs LOG01A_TOTALS/LOG01A_BASE da CI aprovada do HEAD efetivamente integrado. Executar `python tools/log01a_logistics_audit.py` (com e sem --summary-only) sobre a main atual e registrar commit, escopo e medidas.
- Identificar quais diferenças são reais: referência ferroviária qualificada ausente do campo primário, conexão integral multimodal, diferenças de identidade, de proveniência, de escopo ou de qualidade. Separar os destinos do núcleo, UX62 e exclusivamente exploratórios.
- Priorizar os casos de maior ganho demonstrado. Diferença entre duas fontes, um serviço datado e um mínimo, ou entre projeção histórica e contemporânea não é automaticamente bug. Se uma divergência for intencional, documentar o motivo e preservar o contrato. Não forçar métricas para zero.
- Se a CI ou a medição LOG01A ainda estiver pendente, não iniciar migração de produção nem inventar números. Obter baseline antes/depois com a mesma cesta.

## 2. Revisar arquitetura e escolher a menor mudança

Rastrear get_rail_evidence (evidence_query_model.py), canonical_place (rail_evidence_unified_model.py), pair_projection_row (rail_pair_projection_model.py), decorate_comparison (rail_reference_projection_model.py), current_projection_options (rec06_base_research_model.py), usable_time/time_evidence_disputed/select_integral_option (rec10_recommendation_policy.py), critérios REC11, build_destination_matrix (UX503), base_change_model.planning_route_reference e known_route, attractions_model.route_for/_partial_planning_route, destination_impact e os testes históricos.

Primeira hipótese: extrair/reutilizar a menor etapa de resolução/projeção compartilhada e um adaptador de apresentação que consuma a célula canônica já existente; suportar uso unitário e em lote pelos consumidores atuais. Antes de criar módulo, avaliar se cabe em rail_pair_projection_model ou no contrato de projeção existente. Não adicionar uma segunda hierarquia de tipos, normalizador paralelo, novo índice, novo dataset ou cache persistente. Manter interfaces antigas compatíveis onde houver consumidores; evitar dependência circular base_change_model ↔ attractions_model. Não transformar uma auditoria offline em dependência de produção.

A chave da entidade exibida, a chave canônica de pesquisa e a ligação explícita a estações não são necessariamente iguais. Inspecionar DATA23, REC06 composed e Luxemburgo: normalização genérica não pode transferir uma composição de estações a outra chave sem autorização do contrato. Preservar a proteção de vínculo exato e as chaves persistidas de TripPlan. Resolver o conflito entre caminhos somente onde equivalência estiver demonstrada; manter distinções auditáveis se a evidência não puder ser compartilhada com segurança.

## 3. Contrato mínimo de referência contemporânea

Derivar do contrato existente, evitando campos duplicados. O consumidor deve conseguir distinguir:
- origem e destino dirigidos, identidade do par e estações/escopo quando documentados;
- local (sem trem intermunicipal; acesso urbano desconhecido), ferroviário histórico, indicativo qualificado, opção integral não ferroviária, evidência disputada, parcial ou sem duração;
- duração de ida positiva, unidade, modalidade, semântica (mínimo, serviço datado, opção integral), e comparabilidade; não representar ônibus ou soma de segmentos como tempo de trem;
- fonte e data da observação selecionada, separadas da fonte e data de exibição se distintas; preservar a informação original e as ressalvas. Não associar a uma duração antiga data de consulta de outra referência;
- decisão REC10, conflitos, restrições de estação e ausência de validação para 2027, sem novo score ou nível de evidência.
- retorno, última milha, tarifas, validade e disponibilidade são dimensões independentes; manter desconhecidos e não calcular ida/volta automaticamente.

Não exigir campo sem uso demonstrado. Reutilizar o resultado já selecionado por REC06/REC10/REC11; preservar os metadados existentes do known_route (tarifa condicional, operador, frequência, estações, transferências) de sua observação exata, sem recombinar referências não equivalentes.

## 4. Implementação incremental

A. Estabelecer testes de caracterização antes de alterar código. Criar projeção compartilhada mínima, testando equivalência entre chamada unitária e lote sobre pares idênticos, com os mesmos overlays. Não mudar precedência dos datasets históricos nem escopo dos relatórios DATA9/10/11/13.
B. Adaptar planning_route_reference e o caminho contemporâneo UX503/REC06 de comparação para consumir essa resolução, preservando as chaves públicas, sem duplicar critérios de seleção. Examinar known_route/destination_impact: incorporar resolução somente onde semanticamente compatível e preservar comparações de mínimos equivalentes; uma referência REC10 utilizável para triagem não é necessariamente comparável estação a estação. Não transformar uma diferença indicativa em afirmação de melhor/pior cidade.
C. Expor a referência no contrato parcial do planejamento e, se justificado pela auditoria, disponibilizá-la também para pares legados sem alterar campos primários, tarifas ou guardas. Manter route_for e os 72 registros históricos intactos em semântica; testar consumidores antigos, incluindo orçamentos. Se houver mudança de UI, limitar à compatibilidade estritamente necessária; integração ampla de filtros, recomendações, sugestões de agenda e otimizador pertence à LOG01C.
D. Executar a auditoria novamente. Registrar diferenças com identificação de pares, fontes, datas e razão. O objetivo não é fazer as métricas de ausência de campo primário sumirem (elas podem permanecer até LOG01C), mas oferecer uma referência única e confiável aos consumidores. Não alterar a LOG01A para mascarar divergências nem fixar contagens no código.

## 5. Testes e validação

- Cobrir as 34 bases e todos os pares da cesta comparável com escopo dinâmico, e o núcleo de 18 destinos separadamente; preservar denominadores históricos.
- Paridade unitário/lote com fontes, datas, modalidade, semântica e decisão de qualificação; testes de alias Luxemburgo nos dois sentidos e de serviço composto com ligação exata de estações.
- Rotas locais, indicações qualificadas, disputa sem promoção, reconciliação explícita, integral não ferroviária, parcial, ausência de duração, números inválidos (None, zero, bool, negativo, fração, string).
- Mesma duração com fontes distintas, datas ausentes, mesma cidade com acesso urbano desconhecido, tarifa de ida sem retorno, transferência e estação não inferidas. Demonstrar que a origem dos metadados não é perdida.
- Regressões de troca de base, UX503/REC02/REC10, guide/route_for, calendário/otimizador, orçamento, arquivos TripPlan v1 e snapshots históricos. Não transformar a resolução em validação de horário, nem alterar regra de aplicação explícita de roteiro. Testes de não mutação sobre os próprios objetos.
- Medir custo de execução unitário/lote, reaproveitar entradas e overlays quando necessário, sem cache novo por padrão. Não duplicar as chamadas repetidamente em loops de renderização.
- Executar compileall, tools/validate_research_data.py, tools/audit_root_module_reachability.py --evidence e unittest discover -s tests -v. CI completa do HEAD final e review crítico. Se não houver execução local, declarar e usar CI como evidência, sem prometer resultado futuro.

## 6. Critérios de aceite

1. Referências contemporâneas equivalentes no mesmo par são resolvidas de modo consistente; diferenças deliberadas são documentadas e testadas, inclusive aliases e mínimos vs serviços datados.
2. Cobertura de 34 bases e conservação dos pares do mesmo escopo, nenhuma fonte inventada, nenhuma promoção de evidência disputada/indicativa a operação confirmada.
3. Dados e metadados legados preservados; não se perde evidência qualificada nem se introduz tarifa, custo ou retorno artificial. Nenhuma mudança de regra de recomendação, orçamento, agenda ou escolha oficial.
4. Uma única lógica de seleção reaproveitada; não introduzir novo motor, dataset, score ou arquitetura desproporcional.
5. Relatório antes/depois com resultados reais da LOG01A, divergências corrigidas e justificadas, limitações restantes para LOG01C/LOG01D e análise de regressão. CI integral aprovada; merge somente mediante autorização.

## Fora do escopo
Nova coleta externa, seleção de finalistas, ranking, reprecificação, preencher train_minutes_one_way com qualquer referência, viabilidade de passeio, planejamento automático, refatoração generalizada, alteração de schema, UX ampla, novos workflows e mudanças em arquivos privados. Se o problema estiver restrito a poucos consumidores ou pares, reduzir ainda mais o escopo em vez de criar uma camada nova.


## Revisão pragmática LOG01B (04/12/2026)
A implementação reduzida tem como alvo a divergência de chave de catálogo, não a infraestrutura inteira. A CI LOG01A identificou as quatro origens Angers, Annecy, Le Mans e Rennes; os registros REC06 versionados indicam quatro opções integrais para o destino público luxembourg (307, 442, 243 e 303 min, respectivamente, SNCF Connect, consultadas 01/12/2026). O planejamento normalizava o destino para luxembourg_city antes do overlay e perdia a chave literal. A comparação mantém luxembourg. Não alterar canonical_place nem o vínculo exato de REC06 composto: preservar a chave pública de destino antes da projeção, com pesquisa histórica canonicalizada internamente. A investigação da paridade completa e a medição antes/depois serão verificadas na CI.
 
A hipótese de coexistência de uma referência ferroviária selecionada e integral é limitada por complete_nonrail_reference: somente category=no_time habilita select_integral_option; REC10 também exclui timed/local. O problema comprovado de proveniência é a possibilidade de metadados ROUTES7 distintos da duração histórica selecionada; a apresentação contemporânea recebe a pequena descrição selected_duration no próprio rail_pair_projection_model, usando o seletor existente, e mantém metadados de overlay separados. Não promove opções integrais ao campo ferroviário, nem muda a política REC10. Comparação visual e planning_route_reference consomem a mesma descrição; known_route mantém deliberadamente o caminho histórico de comparação de mínimos e metadados, sem live services.
 
O LOG01A recebe opção --legacy-planning-keys para reproduzir a baseline de chaves e exibir detalhes de divergências; execução padrão representa a resolução atual. Testes exercitam comparação UX503, projeção ao vivo, visualização UX97, route_for e known_route sem injeção, 72 linhas históricas, precedência e paridade unitário/lote. LOG01B_BEFORE/AFTER e LOG01B_TIMING registrarão medições reais na CI, não estimativas. A suíte REC02/10/11 existente continua necessária. Não há otimização ou cache adicional, novas fontes ou migração de calendário. 
