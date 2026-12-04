# DATA47D — Suficiência de dados para decisão

## Objetivo
Atue como Staff Software Engineer. Europe Trip é um aplicativo pessoal: melhorar a escolha de uma base para duas pessoas em trabalho remoto, não maximizar cobertura a qualquer custo. Partir da main após DATA47C (#335). As 34 cidades continuam no universo; nenhuma é excluída por falta de dados.

## Contratos e arquitetura
- Consumir o relatório de tools/candidate_coverage_audit.py (DATA46B), que já combina REC10, REC02, REC08 e referências de hospedagem/trabalho remoto. Não recalcular os gates, tempos, preços, identidade, nem implementar um score concorrente.
- Preservar integralmente o gate de triagem uniforme e `selective_deepening_allowed`. Ordenar pendências por natureza, não cidades por preferência. Todos os itens de baseline permanecem obrigatórios, inclusive cidades com desvantagem logística documentada.
- Separar lacunas de rotas obrigatórias, outras rotas que podem mudar os limites de qualificação (limites coletivos, não prova de efeito marginal individual), demais rotas e componentes econômicos/operacionais. Não confundir contexto documental com confirmação operacional.
- Projetar custos documentados em BRL por componente e janela; valores ausentes continuam null. Não converter mensalidades ou ADR em cotações, não somar faixas parciais como totais, não substituir hipóteses explícitas REC08 ou FIN02. Não modificar o orçamento ou ranking oficiais. Não afirmar comparabilidade de hospedagem sem faixa work-ready.
- Projeção pura, determinística, sem acesso à rede, sem nova base persistida e sem mutação de inputs. Cesta e escopo explícitos. Manter evidências negativas e desconhecidas distinguíveis no relatório de origem.

## Incrementos
1. Modelo de suficiência e fila de pesquisa derivada da auditoria canônica. Incluir todas as lacunas da baseline, todas as rotas não resolvidas, componentes de custo faltantes e confirmação de trabalho remoto/reserva, com fase e motivo. Não afirmar que uma tarefa futura está pronta para execução quando a baseline permanece incompleta; confirmações operacionais são posteriores. Preservar os sinais REC10 e os limites existentes, não gerar finalistas.
2. Integração read-only à saída de audit_candidates, teste sintético e de integração com o catálogo real. Medir estado atual sem fixar contagens de cobertura em produção.
3. Próximo incremento: UX de diagnóstico em Comparar bases ou cobertura, somente após inspecionar fluxo e escopo ativo. Usar dados canônicos; para cestas personalizadas não reutilizar a auditoria editorial como se fosse o plano. Apresentar motivo, fonte/limitação, diferença entre custo documental e cotação e próximos passos. Não criar pesquisa privada ou cache de dados de viagem.
4. Posteriormente: comparação de intervalos/sensibilidade financeira apenas em escopo comum por REC08 e hipóteses explícitas, com testes de paridade e sem ranking global; pesquisa dirigida DATA47E somente após revisão do diagnóstico.

## Aceite do primeiro incremento
- Toda cidade e toda tarefa de baseline preservadas; nenhuma seleção/exclusão, mesmo para desvantagem documentada; não liberar aprofundamento seletivo antes do gate.
- Rotas obrigatórias fora do núcleo continuam visíveis; não duplicar a mesma tarefa de rota; ausência de dado não equivale a zero nem derrota.
- Separar contexto documental de confirmação para dois trabalhadores e reserva; não promover preço mensal a custo integral.
- Testes de caso completo/incompleto, sem mutação, determinismo, escopo e preservação dos campos canônicos; CI e review antes de merge.
- Sem novas pesquisas nem alterações de dados nesta etapa. Não mergear sem autorização.


## Revisão de priorização após medição do catálogo (04/12/2026)
A CI aprovada da DATA47C (run 47250954575) registrou 34 cidades, 6 com baseline completa, 73 tarefas obrigatórias (35 rotas, 17 hospedagem, 14 contexto remoto, 7 custo diário), 73 pares não resolvidos no total e nenhum custo integral documentado. A ordem original por fase/cidade não era suficiente para dirigir a pesquisa.

- P1: destino obrigatório, limite coletivo REC10 que ainda pode mudar a qualificação, referências de hospedagem/trabalho remoto e custos integrais de hospedagem/deslocamento intermunicipal.
- P2: demais rotas do núcleo, referências de custo diário e componentes supermercado/restaurante.
- P3: outras rotas e componentes complementares (transporte urbano, last mile, hotel adicional, atrações); a prioridade é editorial e não declara que essas despesas são dispensáveis.
- P4: confirmação operacional para dois trabalhadores e de reserva. Não autorizada pela fila.
- Fase precede prioridade: baseline inteira permanece obrigatória; aprofundamento continua bloqueado pelo gate DATA46B. Não autorizar pesquisas seletivas, excluir cidades ou converter prioridade em ranking.
- Cada tarefa pertence exatamente a um lote primário por fase, prioridade e destino ou assunto/componente. Ordenar lotes pela prioridade, depois quantidade de tarefas (oportunidade de organização, não ganho garantido).
- Índice separado, não aditivo, de URLs explícitas já conhecidas e pertinentes às tarefas da mesma fase/prioridade. Não inventar fonte comum; compartilhar fonte ou destino não comprova que uma consulta resolverá todos os itens.
- Propósito separado (decisão de base, planejamento complementar, confirmação operacional). Preservar razões originais da triagem, as lacunas, valores desconhecidos e os limites de sensibilidade. Testes de paridade, não duplicação e disponibilidade por fase; imprimir medição por prioridade, propósito e lotes na CI. Não coletar dados novos neste incremento.

## Ajustes do review 6189359174
- Preservar a contagem de lacunas e distinguir ações de descoberta, complementação, reconciliação e resolução de pré-requisitos. Custos sem feed integral REC08 e custos intermunicipais/hotel adicional com visitas não datadas ou agrupamento indefinido não são pesquisas imediatamente executáveis, mesmo após a baseline. Os bloqueios são cumulativos; não habilitam novos dados nem alteram o REC08.
- Usar leads do mesmo snapshot: anúncios preliminares/históricos e incompatíveis, contexto remoto negativo e URLs específicas do par de rota. Origem e estado explícitos; não elevar evidências.
- Lotes primários particionados também por ação e disponibilidade. Índices de fontes e vínculos moradia/trabalho por cidade são não aditivos e não autorizam tarefas futuras. Os vínculos indicam oportunidade de investigação conjunta, não equivalência de imóveis ou fechamento automático.
- Assertions de integração separadas em helper com o mesmo catálogo, testes sintéticos de bloqueios e leads. Medir ações, bloqueios e vínculos pela CI. Sem pesquisa externa, dados novos, mudança de critérios ou merge.
