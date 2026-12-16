# DOC02C1 — Contratos logísticos e recuperação seletiva

## Estado e limites
Continuação de DOC02 (#484), Gate B aprovado e integrado em 3780b695a75a44290296b25e40e47e44938bf7ab. Este PR é documental, em draft. Não modificar código, dados, testes, workflows, evidências, planos privados, parâmetros de recomendação ou preços. Nenhuma exclusão. Não consultar fontes externas para substituir observações versionadas; não executar novas coletas Transitous/GTFS. Coordenação obrigatória com BASE04E #487, UX154 #488, REC12D #365/#367 e UX134 #287; não editar seus prompts nem cristalizar funcionalidades em implementação. DOC02C2 tratará cidades-base, capacidades, destinos, recomendações e planejamento; DOC02D tratará arquitetura/persistência/UX/qualidade. Não absorver esses escopos.

## Objetivo
Diminuir o contexto necessário para encontrar regras logísticas corretas, mantendo rastreabilidade e sem criar segunda autoridade. Preservar integralmente a política do mantenedor em docs/POLITICA_CONECTIVIDADE_HABITUAL.md; reutilizar LOGISTICS_COMPONENT_BACKLOG_CONTRACT.md conforme escopo e estado vigente, sem transformar números antigos em cobertura atual. Referenciar FINANCIAL_CONTRACT.md para incidência financeira, não duplicar ledger. Avaliar se uma única página canônica de navegação é suficiente; evitar catálogos, taxonomias ou índices paralelos.

## 1. Inventário e baseline
Congelar base funcional e inventariar fontes DATA/LOG/REC e auditorias relevantes por caminho/SHA/tamanho, estado histórico/vigente, produtor, consumidor, teste e risco de perda. Reutilizar manifestos DOC02A como inventário histórico, atualizar apenas o recorte necessário. Ler política aprovada, LOG01A/B/C1/C2/D, LOG02B1/B2/B3, DATA61A e demais fontes que alterem os contratos, BASE04B/BASE04D apenas para fronteiras de admissão. Não assumir número do último PR como precedência global. Localizar regras nos módulos rail_temporal_contract, rail_transfer_contract, rail_component_contract, rail_evidence_unified_model, rail_pair_projection_model, rail_reference_projection_model, evidence_query_model, weekend_return_validation_model, rec06_base_research_model, rec10_recommendation_policy, rec11_evidence_model, base_change_model, log01d_fare_planning_model, dq20_trip_logistics_model, dq21_travel_model, attraction_last_mile_model, data8_local_access_model, tourism_visit_evidence_model e consumidores. Acrescentar módulos necessários.

Fixar as perguntas L1–L4 e o gabarito verificável abaixo antes da consolidação; baseline de recuperação seletiva na main congelada, registrar acessos de fato, linhas/SHA/bytes UTF-8, consultas falhas, justificativa e regra encontrada. Separar documentação, código e teste. Incluir AGENTS no pré/pós de modo simétrico e índice somente quando realmente necessário. Mesmo orçamento de contexto e perguntas, sem comparar tamanho integral com trecho. Preferir avaliação independente/contexto fresco se disponível; se não, usar protocolo manual reproduzível, declarar viés, distinguir presença de regra de acurácia e não alegar tokens efetivos. Não impor percentual arbitrário.

## 2. Perguntas fixas e critérios iniciais (16 itens)
L1 — Como qualificar ida e retorno para um passeio de fim de semana sem confundir horário nominal com operação ou viabilidade?
- L1.1 Identidade dirigida e estações, fonte independente de cada sentido, sem espelhar ida nem declarar falta como impossibilidade.
- L1.2 Instantes ISO com offsets, ordem em UTC, fuso IANA/DST quando fornecido; relógio histórico sem data/offset não confirma cronologia nem inferir virada de dia.
- L1.3 Transbordo com quantidade e detalhes de estação/instantes/fonte, inconsistência rejeitada; contagem e cadeia temporal não comprovam proteção comercial.
- L1.4 Ida/volta compatíveis no calendário concreto de fim de semana, última milha nos dois sentidos, abertura e duração de visita; até resultado coerente histórico mantém outing_feasible=False e valid_for_2027=False.

L2 — Como tratar obras, greves, fontes GTFS e evidência conflitante ao pesquisar conectividade habitual?
- L2.1 Política habitual aprovada: restrição pontual fora da janela não veta isoladamente, não afirmar operação na data afetada; restrição na janela exige validação operacional, encerramento permanente/recorrência investigados e duração incerta não presumida breve.
- L2.2 Preservar data da amostra e consulta, serviço/estações, sentido, horários e calendários, permissões, extratos/hashes; data nominal não prova disponibilidade futura.
- L2.3 Pesquisa preliminar/serviço composto, divergência e corroboração: não equiparar mesmo feed à fonte independente; não converter ônibus excepcional em trem habitual, não somar segmentos incompatíveis nem promover disputa.
- L2.4 Distinguir tempo selecionado da evidência anexada, proveniência exata e lacunas; cobertura por componente/mesmo denominador, sem contar observações repetidas como pares nem elevar hipóteses a confirmação.

L3 — Qual referência pode alimentar comparação e planejamento, e quais guardas impedem promoção?
- L3.1 Projeção compartilhada dirigida unitária/lote, identidade/alias exato, selected_duration e fonte/data correspondentes; não preencher campos históricos para contornar guardas.
- L3.2 REC10 usable_time histórico/indicativo não disputado, opção integral não ferroviária validada separadamente, minutos positivos inteiros; local não é deslocamento de zero minuto e ausência permanece desconhecida.
- L3.3 REC11 classifica fonte efetivamente selecionada A/B/C/D/local, não novo veto ou ranking; distinguir amostra oficial direta corroborada independentemente de feed compartilhado, composição C, pendência D.
- L3.4 Referência indicativa pode apoiar triagem/rascunho conforme contrato atual, não agenda confirmada, retorno inferido, adoção automática ou comparação estação-a-estação incompatível. Verificar a política atual dos consumidores LOG01C, sem copiar limites antigos como vigentes.

L4 — Como interpretar acesso aeroportuário, última milha e tarifas sem falsa completude?
- L4.1 Aeroporto canônico (BSL/MLH/EAP único), direção, pontos, natureza da observação, separar acesso terrestre de rota aérea e voo/anúncio; cadeia não sincronizada não é itinerário completo.
- L4.2 Estação urbana não é aeroporto/hotel, sem somar tempo porta a porta; evidência local editorial não equivale a amostra documentada, ida/volta locais independentes.
- L4.3 Tarifa por sentido/serviço/condição/unidade/moeda, preço desde/faixa observada não cotação; dois adultos uma vez por direção, sem pressupor desconto, cartão, bilhete integrado ou retorno; tarifa não deriva de horário.
- L4.4 Comparabilidade parcial explícita; não transformar passagem ida/volta em preço só ida, nem promover subtotal parcial a orçamento; usar contratos financeiros existentes, sem duplicar passagem/transfer/reserva.

Estes critérios iniciais derivam da leitura de política, código e prompts LOG já realizada na base; completar referências de testes e detalhes antes de congelar gabarito final. Se divergência entre proposta e código, registrar finding e preservar autoridade integrada, não alterar comportamento neste PR.

## 3. Implementação documental e gates
A. Inventário dirigido e baseline medida, gabarito por símbolo/arquivo/teste e decisões históricas. Revisão formal do recorte antes da consolidação.
B. Consolidar regras e mapa de tarefas, com escopo/exceções e referências, sem repetir tabelas históricas. Comparar cada item; repetir recuperação pós no mesmo protocolo e registrar omissões/contradições.
C. Só após validação das fontes, atualizar índice e AGENTS com instrução curta sem substituir política explícita. Validar links/âncoras, símbolos, árvore contra main, preservação de todos os originais e concorrência. Se main avançar, revisar deltas sem misturar baselines.
D. Review formal por severidade, corrigir findings, CI completa do HEAD final, aceite explícito do mantenedor. Nenhuma exclusão, alteração funcional ou merge automático. Se redução não demonstrada ou regra material perdida, corrigir ou limitar entrega. Não declarar qualidade integral por CI verde.

Entregáveis mínimos: este plano, um relatório de baseline/revisão com manifesto recuperável, página canônica somente se justificada, índice/AGENTS após gate. Evitar novos relatórios temporários redundantes. DOC02C2 somente após aceite e coordenação com BASE04E.
