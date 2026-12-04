# DATA47D — Suficiência de dados para decidir a base

## Objetivo e limite

Ajudar duas pessoas a escolher uma cidade-base para trabalho remoto e passeios. Não perseguir cobertura integral ou a completude de uma fila. DATA46B, REC10, REC08 e REC09 continuam sendo os contratos canônicos. Nenhuma cidade excluída por falta de dados; sem nova nota, ranking, finalistas ou orçamento oficial.

## Entrega deste PR (revisão do HEAD 1801291)

- Uma projeção somente de leitura do relatório DATA46B. A cidade, seus sinais, as lacunas por componente, as referências, os limites coletivos REC10 e as confirmações futuras continuam no relatório canônico.
- Contabilizar separadamente lacunas que permitem pesquisa agora, pesquisa exploratória ainda não justificada, lacunas documentais bloqueadas e confirmação futura. Não confundir lacunas com esforço.
- Lotes exclusivos das pesquisas atualmente liberadas: moradia e contexto remoto por cidade (mesma investigação, requisitos validados separadamente), rotas por destino/prioridade/ação, custo diário por cidade. Leads com origem e status explícitos; não elevar evidência. P1/P2/P3 são ordem editorial, não ranking nem estimativa causal. Rotas obrigatórias recebem P1; sensibilidade coletiva não eleva isoladamente todas as rotas da cidade. P4 não precisa de prioridade porque confirmações futuras não são pesquisa atual.
- Remover projeção duplicada de cidades, índice separado de fontes, vínculos redundantes, flags e contadores de propósito/fase/ação por tarefa. Não há consumidor de produção desses campos novos no PR; os testes passam a verificar conservação de lacunas, escopo, agrupamento e gate.
- Distinguir ausência de entrada do produtor em REC08, entrada vazia, ausência de registros para componente ou cidade, cesta incompatível e registro coincidente. Uma coleção fornecida não demonstra um produtor funcional. REC08 continua validando registros efetivamente aplicáveis. O loader atual não fornece totais integrais das seis rubricas adicionais.
- Consolidar bloqueios de entrada documental por razão e componentes afetados por cidade. Apenas a ausência da entrada indica falta de configuração; registros vazios/incompatíveis são diagnósticos do snapshot, não prova de inexistência de produtor. Datas/agrupamentos ficam em um mapa separado de decisão de cenário. Contagens disjuntas: data_input_blocked e scenario_only_blocked; a sobreposição continua visível no mapa. Uma rubrica conta como uma lacuna. O consumidor exige o contrato explícito do produtor em vez de inferir configuração ausente de uma chave faltante.
- Preservar integralmente a triagem mínima e o gate de seleção DATA46B; nenhuma pesquisa DATA47E, alteração de dados, cálculo de orçamento, roteiro, ou merge nesta rodada.

## Medição de referência

CI do HEAD 1801291 (run 47340403960): 1.903 testes, três skips, sucesso. Catálogo: 34 cidades, seis com baseline completa, 485 lacunas (73 baseline, 344 aprofundamento, 68 confirmações). Reagrupamento calculado sobre os 34 relatórios DATA46B dessa execução: 73 lacunas pesquisáveis em 41 lotes (22 moradia/trabalho, 12 rotas, 7 custo cotidiano); 106 pesquisas adiadas, 238 lacunas bloqueadas distintas (204 por ausência de entrada do produtor e 68 por cenário, sobreposição de 34), 68 confirmações futuras. A nova CI deve conferir esses números, sem fixá-los no modelo.

## Revisão do gate (alternativas avaliadas antes da aprovação)

- A — manter: preserva comparabilidade uniforme, mas impede investigações úteis inclusive nas seis cidades com baseline completa (medição anterior).
- B — permitir exploração por cidade com baseline completa: regra simples, preserva todas as cidades e permite avançar incrementalmente, porém privilegia locais já documentados.
- C — relevância decisória: preferir investigação explícita de destinos obrigatórios, alternativas de hospedagem e incertezas capazes de alterar uma comparação. Usar limites REC10 apenas como limites coletivos, sem score por rota; não excluir indeterminadas. Recomendação: B como regra mínima de exploração e C como critério editorial, sem transformar exploração em seleção.
- A CI imprime os IDs de baseline completa e as lacunas de rotas fora do núcleo para cidades prontas e sensíveis; esses conjuntos podem se sobrepor e não são ranking.
- A decisão sobre finalistas permanece separada. A exploração B+C aprovada abaixo altera somente DATA47D.

## Medição das alternativas e da simplificação

Recalculado sobre os 34 registros DATA46B_BASE emitidos pela CI bem-sucedida 47340403960 (HEAD 1801291); não é uma nova execução da CI. As alterações não modificam catálogo ou gates.

| Indicador | HEAD 1801291 | Revisão pré-B+C (recalculado) |
|---|---:|---:|
| Lacunas documentais (sem confirmação operacional) | 417 | 417 |
| Lacunas pesquisáveis agora | 73 | 73 |
| Lotes de pesquisa imediata | não comparável | 36 (22 stay, 7 route, 7 daily_cost) |
| Lacunas de aprofundamento adiadas | 106 | 106 |
| Causa estrutural compartilhada (entrada ausente) | 1 | 1 |
| Lacunas de entrada financeira | 204 | 204 |
| Lacunas de cenário | 68 | 68 (34 exclusivamente; 34 sobrepostas) |
| Confirmações futuras | 68 | 68 |
| Baselines completas | 6 | 6 |
| Chaves de saída DATA47D | 19 | 5 |
| Linhas do modelo produtivo DATA47D | 315 | 171 |

A: mantém 73 lacunas abertas para pesquisa e impede aprofundamento exploratório. B: as seis cidades com baseline completa são Colmar, Karlsruhe, Lille, Metz, Mulhouse e Strasbourg. Liberaria adicionalmente 14 lacunas investigáveis (12 de moradia/work-ready, duas rotas fora do núcleo), sem alterar lacunas de entrada ou de cenário. C: o limite coletivo de logística indica 11 cidades, dez ainda sem baseline completa; suas 14 rotas fora do núcleo incluem uma de Karlsruhe. Não são 14 impactos individuais demonstrados. Não usar esse limite para excluir as demais; Sélestat, por exemplo, já tem sinal logístico competitivo, mas baseline incompleta. A avaliação econômica continua dependendo de hipóteses explícitas comparáveis.

A proposta B+C é apenas exploração, sem seleção definitiva: manter baseline em todas, pesquisar simultaneamente moradia nas cidades prontas e lacunas com justificativa decisória nas indeterminadas. Evitar promover recomendações ou criar uma fila persistente. REC05 segue responsável pela pesquisa personalizada da wishlist, REC08 pelas rubricas e comparações econômicas, REC09 pela composição da decisão, REC10 pela qualificação logística, DATA46B pela triagem editorial e UX133A pela cobertura; UX37/UX504 seguem responsáveis pelas ações do planejamento. DATA47D só resume o diagnóstico editorial e não substitui nenhuma dessas políticas. Não há integração UI nova neste PR.

A medição final e a integração adicional com snapshots REC08 fornecidos dependem da CI do HEAD final.

## Política B+C aprovada e implementada

O gate global DATA46B conserva seu contrato e não libera finalistas, recomendações ou adoção de valores. DATA47D não o usa como bloqueio para exploração:

- Baseline de todas as cidades continua pesquisável; nenhum candidato é excluído. Lotes com baseline aparecem antes de lotes exclusivamente exploratórios.
- B: baseline completa de uma cidade permite aprofundar suas rotas e custos investigáveis.
- C: preferência explícita já recebida por DATA46B permite aprofundar essa cidade mesmo com baseline incompleta. Um sinal observado competitivo/potencialmente competitivo permite investigar moradia/custos; um limite coletivo REC10 sensível permite investigar rotas restantes, sem atribuir impacto individual. Rotas obrigatórias sempre podem ser investigadas. As demais continuam no universo e na baseline.
- Bloqueios de entrada REC08, decisões de cenário e confirmações futuras não são liberados por B+C. Não há promoção de evidência, ranking, exclusão, finalistas, orçamento ou alteração de REC05/08/09/10.
- O marcador existente baseline diferencia itens obrigatórios da exploração. Não adicionar novas flags, scoring ou fila persistente. Agrupar moradia baseline e aprofundamento numa mesma investigação quando elegível.

Recalculando a regra sobre os 34 registros da CI histórica 47340403960, sem preferências explícitas: 73 lacunas de baseline + 45 exploratórias (30 de moradia/work-ready em 15 cidades e 15 rotas em sete cidades) = 118 pesquisáveis em 50 lotes (30 stay, 13 route, 7 daily_cost), 61 adiadas, 204 de entrada, 34 exclusivamente de cenário e 68 futuras. A exploração alcança 18 cidades, não uma lista de finalistas; o total segue 485. Contagens dependem de confirmação pela CI do HEAD atual. Nenhuma pesquisa ou evidência foi adicionada nesta alteração.

## Ajustes do review final

- Leads de preço preservam o basis canônico, inclusive planning_estimate, sem promovê-lo a evidência documental. Limites de duração explicitamente não atendidos são incompatíveis; limites desconhecidos/negociáveis são desconhecidos, não rejeições. Evidência preliminar com limites conhecidos não é incompatível apenas por não satisfazer o gate. Nenhuma dessas etiquetas confirma disponibilidade.
- Campos legados research_phase e selective_deepening_allowed continuam representando a comparação formal uniforme do DATA46B. Não controlam a exploração do DATA47D; sem renomear campos ou alterar consumidores existentes.
- Regressão de destino obrigatório adicional usa recomendação e produtor DATA46B sobre o catálogo real: toda rota faltante para esse destino entra na baseline e tem P1. Não simular destino obrigatório fora da baseline como caso normal.
- Tarifas preliminares sem datas ficam para investigação proporcional via hipóteses REC08; não confundir com custo integral documentado.

## Comparação financeira proporcional (proposta, não implementada)

REC08 já tem planning_references, compare_explicit_hypotheses, shared_categories e common_subtotals; FIN02 já separa custo, caução, taxas, utilidades e adoção explícita no orçamento; REC09 compõe evidências e relações por pares. Reutilizar esses caminhos, não construir outro cálculo.

1. Planejamento: mesmas noites, dois adultos, apartamento inteiro, condições e frequência de viagens explicitadas. Cenários baixo/base/alto com hipóteses escolhidas pelo usuário; comparar rubricas compartilhadas quando parciais. Sem valor desconhecido igual a zero, sem selecionar automaticamente o anúncio mais barato.
2. Documentação: reduzir a incerteza dos fatores que diferenciam cidades (moradia e adequação remota, viagens obrigatórias, transporte local quando relevante). Referência mensal não é cotação de 59 noites. Usar estimativas comuns para supermercado, refeições e itens de escopo realmente comum quando fizer sentido; documentar a base da hipótese, não presumir igualdade de preços. Atrações idênticas podem ser neutras em diferença de base, mas continuam no orçamento. Frequência e pernoites dependem do cenário. Só construir um produtor de totais documentais se demonstrado necessário.
3. Contratação: cotação nas datas, termos, taxas, disponibilidade, dois espaços de trabalho/internet, confirmação de retorno e reservas. Não promover evidência nem aplicar valores ao orçamento sem escolha explícita.

Exemplo de teste de sensibilidade: calcular a diferença de aluguel no período e quanto uma hipótese de custo de deslocamento teria de mudar para compensá-la, usando apenas rubricas equivalentes do REC08; variar premissas explicitamente, sem concluir vencedor global com custos incompletos.

## Interface e próximos incrementos

- Cobertura (ux132_coverage_page / ux133a): visão documental e blocos de lacunas, sem lista de centenas de tarefas; se integrar DATA47D, identificar a cesta editorial e os bloqueios compartilhados. Não aplicar automaticamente o recorte de 11 destinos ao plano personalizado.
- Comparar bases (REC08/REC09): seleção de 2–5 bases, escopo do usuário, evidências de logística, moradia, custos documentais e cenários explícitos já existentes. Acrescentar somente um resumo de vantagens condicionais, incertezas decisivas e próximos passos, após validação do contrato de exploração. Não mostrar contagem de lacunas como qualidade da base.
- Validar CI e review do modelo simplificado e da política de exploração aprovada; depois experimentar cenários nas telas existentes; somente então direcionar DATA47E para as lacunas que podem mudar a decisão.

## Aceite

Conservação de lacunas, baseline e semântica canônica; teste de entradas vazias e incompatíveis e de bloqueios sobrepostos; pesquisa agrupada sem liberação indevida; evidências e orçamento intactos; CI aprovada e review antes de merge autorizado. Nenhum resultado hipotético tratado como confirmação.
