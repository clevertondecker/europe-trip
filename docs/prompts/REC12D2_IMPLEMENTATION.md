# REC12D2 — Comparação dos deslocamentos individuais e agrupados

> Prompt de implementação — planejamento, não código executado.

## Dependência
REC12D1 precisa estar revisada e mergeada. Use o contrato final entregue por D1, não uma interface inventada antecipadamente.

## Contexto e restrições obrigatórias
Atue como Staff Software Engineer com experiência em Python, Streamlit, engenharia de dados e planejamento multimodal. O Europe Trip é um aplicativo pessoal de planejamento de viagem, não uma plataforma comercial de roteamento. Priorize a decisão real do casal: aproximadamente dois meses de trabalho remoto na Europa, passeios sobretudo nos fins de semana e pernoites ocasionais. Não presuma datas, preferências ou seleções privadas; use o escopo confirmado e o plano recebido explicitamente. Leia a main atual, os contratos dos módulos citados e os PRs predecessores antes de programar; os nomes de módulos abaixo são pontos de partida, não autorização para duplicá-los. Reutilize REC12B, REC12C, REC11 e UX48; não crie outro motor de recomendação, organizador de viagens, repositório de preços ou plano paralelo. Não alterar planos oficiais, dados privados, orçamento ou persistência. Referência histórica != horário confirmado para 2027. Ausência de evidência != zero ou inviabilidade. Não inverta uma direção, não some mínimos independentes como se fossem um itinerário, não equipare estações distintas. Nenhuma nova dependência sem justificativa. Preserve todos os checks e benchmark; mudanças intencionais de apresentação precisam de validação explícita, não exclusões genéricas de paridade. Produza diff pequeno, testes unitários e de integração proporcionais, documentação dos contratos, relatório de impacto e review final. Não faça merge sem aprovação e CI verde.

## Objetivo
Comparar alternativas para exatamente os mesmos destinos e mesmas bases, mostrando oportunidades reais de reduzir deslocamentos, sem confundir mínimos históricos com uma viagem operacional.

## Implementação proposta
1. Leia o contrato final de D1, rec12c_grouped_outings_model.py, rec11_evidence_model.py, weekend_return_validation_model.py, rail_temporal_contract.py e rail_transfer_contract.py. Reutilize a partição de grupos e consulta direcional existentes; mantenha a ordem proposta pela REC12C, sem procurar rotas ótimas ou adicionar destinos.
2. Projete dois cenários por base e grupo: individuais = ida e retorno explícitos de cada destino; agrupado = entrada, cada conexão interna e retorno do último. Destinos não agrupados são idênticos nos dois cenários e não contam duas vezes. Cada destino mantém prioridade. Separe trechos locais, referências indicativas, lacunas, incompatibilidades e cadeias temporais verificadas. Nunca assuma retorno simétrico.
3. Compare apenas escopos, unidades e semânticas compatíveis. Duração mínima histórica isolada serve para análise de referências por trecho, não para total de itinerário ou economia. Para calcular duração acumulada de transporte ou diferença, exija cobertura integral dos trechos necessários e evidência temporal/estação compatível em cada estratégia, com transferências explícitas; se não atendido, total e delta nulos, com razões e contagem de lacunas. Diferencie tempo em trânsito, conexão e intervalo de estadia/visita; não compute o intervalo entre dias como tempo em transporte. Datas amostrais distintas entre estratégias exigem premissas equivalentes e identificação clara; não extrapole para 2027. Uma cadeia de transporte coerente não comprova visita nem fim de semana viável.
4. Produza modelo puro (rec12d_strategy_model.py ou extensão proporcional), comparação por grupo e resumo em escopo comum. Não misture comparações parciais entre bases; não ranqueie quando a cobertura diverge. Se houver apenas ganho estrutural de menos partidas da base, exiba como contagem hipotética, não economia de minutos, tarifas ou noites.
5. Não introduza cálculo de custo neste PR. Preserve números de tarifas existentes; D4 só poderá integrar comparações econômicas se tiver escopo compatível e componentes completos.

## Aceite e testes
- Exemplo sintético integral, com horários explícitos e endpoints coerentes, demonstra cálculo aritmético verificável de transporte e delta; exemplo de mínimos independentes nunca produz total.
- Falta de retorno, conexão incompatível, estação distinta, evidência disputada, modo/semântica incompatível, cruzamento de meia-noite e local não tratado resultam em bloqueio ou ressalva adequada.
- Estratégias têm a mesma cobertura de destinos; nenhuma duplicação em grupos/individuais; resultado determinístico e não mutante.
- Relatório real para Mulhouse, Colmar e Strasbourg, com dados de D1, indicando quantos grupos são comparáveis e por quê. Zero grupos comparáveis é resultado válido, não motivo para afrouxar o contrato.
- Nenhuma mudança em REC12B, UX48, orçamento ou UI principal nesta etapa.

## Entrega final
Relate módulos reutilizados, arquivos alterados, decisões, métricas e limitações; execute os testes relevantes e a CI, faça review do diff e mantenha o PR aberto até aprovação.