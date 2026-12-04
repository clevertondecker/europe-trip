# DATA47D — Suficiência de dados para decidir a base

## Objetivo e limite

Ajudar duas pessoas a escolher uma cidade-base para trabalho remoto e passeios. Não perseguir cobertura integral ou a completude de uma fila. DATA46B, REC10, REC08 e REC09 continuam sendo os contratos canônicos. Nenhuma cidade excluída por falta de dados; sem nova nota, ranking, finalistas ou orçamento oficial.

## Entrega deste PR (revisão do HEAD 1801291)

- Uma projeção somente de leitura do relatório DATA46B. A cidade, seus sinais, as lacunas por componente, as referências, os limites coletivos REC10 e as confirmações futuras continuam no relatório canônico.
- Contabilizar separadamente lacunas que permitem pesquisa agora, pesquisa adiada pelo gate, lacunas documentais bloqueadas e confirmação futura. Não confundir lacunas com esforço.
- Lotes exclusivos das pesquisas atualmente liberadas: moradia e contexto remoto por cidade (mesma investigação, requisitos validados separadamente), rotas por destino/prioridade/ação, custo diário por cidade. Leads com origem e status explícitos; não elevar evidência. P1/P2/P3 são ordem editorial, não ranking nem estimativa causal. Rotas obrigatórias recebem P1; sensibilidade coletiva não eleva isoladamente todas as rotas da cidade. P4 não precisa de prioridade porque confirmações futuras não são pesquisa atual.
- Remover projeção duplicada de cidades, índice separado de fontes, vínculos redundantes, flags e contadores de propósito/fase/ação por tarefa. Não há consumidor de produção desses campos novos no PR; os testes passam a verificar conservação de lacunas, escopo, agrupamento e gate.
- Distinguir ausência de entrada do produtor em REC08, entrada vazia, ausência de registros para componente ou cidade, cesta incompatível e registro coincidente. Uma coleção fornecida não demonstra um produtor funcional. REC08 continua validando registros efetivamente aplicáveis. O loader atual não fornece totais integrais das seis rubricas adicionais.
- Consolidar bloqueios de entrada documental por razão e componentes afetados por cidade. Apenas a ausência da entrada indica falta de configuração; registros vazios/incompatíveis são diagnósticos do snapshot, não prova de inexistência de produtor. Datas/agrupamentos ficam em um mapa separado de decisão de cenário. Contagens disjuntas: data_input_blocked e scenario_only_blocked; a sobreposição continua visível no mapa. Uma rubrica conta como uma lacuna. O consumidor exige o contrato explícito do produtor em vez de inferir configuração ausente de uma chave faltante.
- Preservar integralmente a triagem mínima e o gate DATA46B; nenhuma pesquisa DATA47E, alteração de dados, cálculo de orçamento, roteiro, ou merge nesta rodada.

## Medição de referência

CI do HEAD 1801291 (run 47340403960): 1.903 testes, três skips, sucesso. Catálogo: 34 cidades, seis com baseline completa, 485 lacunas (73 baseline, 344 aprofundamento, 68 confirmações). Reagrupamento calculado sobre os 34 relatórios DATA46B dessa execução: 73 lacunas pesquisáveis em 41 lotes (22 moradia/trabalho, 12 rotas, 7 custo cotidiano); 106 pesquisas adiadas, 238 lacunas bloqueadas distintas (204 por ausência de entrada do produtor e 68 por cenário, sobreposição de 34), 68 confirmações futuras. A nova CI deve conferir esses números, sem fixá-los no modelo.

## Revisão do gate (proposta, não implementada)

- A — manter: preserva comparabilidade uniforme, mas impede investigações úteis inclusive nas seis cidades com baseline completa (medição anterior).
- B — permitir exploração por cidade com baseline completa: regra simples, preserva todas as cidades e permite avançar incrementalmente, porém privilegia locais já documentados.
- C — relevância decisória: preferir investigação explícita de destinos obrigatórios, alternativas de hospedagem e incertezas capazes de alterar uma comparação. Usar limites REC10 apenas como limites coletivos, sem score por rota; não excluir indeterminadas. Recomendação: B como regra mínima de exploração e C como critério editorial, sem transformar exploração em seleção.
- A CI imprime os IDs de baseline completa e as lacunas de rotas fora do núcleo para cidades prontas e sensíveis; esses conjuntos podem se sobrepor e não são ranking. Não liberam tarefas no relatório produtivo.
- A decisão sobre finalistas permanece separada. Não alterar contratos DATA46B, REC05, REC10 ou REC09 até aprovação da política de exploração.

## Próxima decisão de arquitetura (proposta, não implementada)

O gate global de DATA46B é útil para impedir seleção enviesada por cobertura desigual, mas desproporcional para impedir investigação exploratória. Propor uma rodada separada de avaliação: manter baseline comparável para todas, permitir aprofundamento exploratório de bases escolhidas pelo usuário e de cidades com sinal logístico promissor ou incerteza capaz de mudar a classificação. Manter investigações relevantes das indeterminadas; não descartar cidades com lacunas. Não confundir exploração com finalistas ou decisão definitiva. Reavaliar a exigência de baseline completa para decisão somente com evidência de que incertezas restantes não podem alterar a escolha. REC10 não muda. Não criar um score, nova política de ranking ou workflow genérico.

## Comparação financeira proporcional (proposta, não implementada)

REC08 já tem planning_references, compare_explicit_hypotheses, shared_categories e common_subtotals; FIN02 já separa custo, caução, taxas, utilidades e adoção explícita no orçamento; REC09 compõe evidências e relações por pares. Reutilizar esses caminhos, não construir outro cálculo.

1. Planejamento: mesmas noites, dois adultos, apartamento inteiro, condições e frequência de viagens explicitadas. Cenários baixo/base/alto com hipóteses escolhidas pelo usuário; comparar rubricas compartilhadas quando parciais. Sem valor desconhecido igual a zero, sem selecionar automaticamente o anúncio mais barato.
2. Documentação: reduzir a incerteza dos fatores que diferenciam cidades (moradia e adequação remota, viagens obrigatórias, transporte local quando relevante). Referência mensal não é cotação de 59 noites. Usar estimativas comuns para supermercado, refeições e itens de escopo realmente comum quando fizer sentido; documentar a base da hipótese, não presumir igualdade de preços. Atrações idênticas podem ser neutras em diferença de base, mas continuam no orçamento. Frequência e pernoites dependem do cenário. Só construir um produtor de totais documentais se demonstrado necessário.
3. Contratação: cotação nas datas, termos, taxas, disponibilidade, dois espaços de trabalho/internet, confirmação de retorno e reservas. Não promover evidência nem aplicar valores ao orçamento sem escolha explícita.

Exemplo de teste de sensibilidade: calcular a diferença de aluguel no período e quanto uma hipótese de custo de deslocamento teria de mudar para compensá-la, usando apenas rubricas equivalentes do REC08; variar premissas explicitamente, sem concluir vencedor global com custos incompletos.

## Interface e próximos incrementos

- Cobertura (ux132_coverage_page / ux133a): visão documental e blocos de lacunas, sem lista de centenas de tarefas; se integrar DATA47D, identificar a cesta editorial e os bloqueios compartilhados. Não aplicar automaticamente o recorte de 11 destinos ao plano personalizado.
- Comparar bases (REC08/REC09): seleção de 2–5 bases, escopo do usuário, evidências de logística, moradia, custos documentais e cenários explícitos já existentes. Acrescentar somente um resumo de vantagens condicionais, incertezas decisivas e próximos passos, após validação do contrato de exploração. Não mostrar contagem de lacunas como qualidade da base.
- Primeiro validar CI e review do modelo simplificado; depois aprovar a evolução do gate; depois experimentar cenários nas telas existentes; somente então direcionar DATA47E para as lacunas que podem mudar a decisão.

## Aceite

Conservação de lacunas, baseline e semântica canônica; teste de entradas vazias e incompatíveis e de bloqueios sobrepostos; pesquisa agrupada sem liberação indevida; evidências e orçamento intactos; CI aprovada e review antes de merge autorizado. Nenhum resultado hipotético tratado como confirmação.
