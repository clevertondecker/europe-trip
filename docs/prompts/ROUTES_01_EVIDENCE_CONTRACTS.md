# PROMPT 1/7 — Contratos e validação de evidências ferroviárias

> STATUS: **SOMENTE PROPOSTA PARA REVISÃO POR OUTRA IA.** Este PR contém apenas este prompt, não código funcional nem pesquisa nova. Não executar implementação, merge ou deploy antes de avaliação/autorizações explícitas. Após aprovação, abrir PRs de implementação **novos e separados**; esta branch permanece somente especificação.
>
> Projeto: Nossa Europa 2027 — `clevertondecker/europe-trip`. Referência obrigatória: auditoria de cobertura **PR #108** (30 bases, 46 destinos, 94 atrações; 1.380 pares base–destino, dos quais 54 com tempo histórico, 25 parciais, 1.271 não pesquisados e 30 locais). Como #108 pode ainda não estar na main, consultar o PR/branch e não presumir integração.
>
> Antes de programar: sincronizar `main`, verificar PRs concorrentes e CI, ler [AGENTS_COORDINATION.md](https://github.com/clevertondecker/europe-trip/blob/74e3a5d8f849078345512b683d8f7e505d0dbd9f/AGENTS_COORDINATION.md) (registro histórico, não vigente), `evidence_query_model.py`, `rail_evidence_unified_model.py`, `ux503_destination_base_comparison_model.py`, os dados de origem e testes. Respeitar ownership: integrador único para arquivos compartilhados. Cada PR deverá ter diff focado, validação de fontes, testes, documentação e CI verde.
>
> **Restrições gerais:** viagem somente APÓS 04/09/2027, sazonalidade set.–nov. 2027; não inventar horários, preços, tempos, rotas, conexões, retornos ou alugueis de 2027. Ausência de dados ≠ ausência de transporte. Tempo estação–estação ≠ porta–porta. Preservar `TripPlan`, base oficial, desejos/prioridades, backups, persistência, navegação legada e a semântica de `get_rail_evidence()`. Nenhum ranking automático por volume de evidências.
>
> **A revisão por outra IA deve entregar:** (a) pontos P0/P1/P2, com explicação; (b) contratos existentes reutilizados; (c) dados/fontes ausentes e como verificar sem pressuposições; (d) riscos de regressão ou duplicação; (e) sugestões de teste e escopo; (f) parecer "apto para implementação / ajustar prompt". NÃO executar código apenas porque este PR foi aberto.


## Objetivo
Construir a capacidade **aditiva, rastreável e reutilizável** para pesquisas ferroviárias e acessos sem reimplementar regras nem alterar dados consolidados. Evitar que os PRs de pesquisa usem campos incompatíveis.

## Diagnóstico e desenho exigidos
1. Inspecionar os esquemas em `data/five_base_comparison_evidence_2026_11.json`, `data/base_city_rail_evidence_expanded_2026_11.json`, `data/dq30_mobility_pilot_2026_11.json`, `data/base_destination_routes_2027.json`, `data/exploration_bases_2027.json` e a auditoria #108.
2. Identificar no código a autoridade para alias/identidade de cidades e estações (`canonical_place`), precedência de evidência e observações alternativas. **Não alterar a semântica de `get_rail_evidence()`**.
3. Propor um contrato versionado de **observação de rota**, não de "conexão garantida": IDs canônicos origem/destino + estação de partida/chegada (com ID, operador e país quando verificados), escopo de viagem, duração mínima/representativa (nulos permitidos), transfers opcionais, serviço/dia pesquisado, source_url, checked_at, observed_at, unidade, período e status `historical_observation|operator_summary|partial|unknown|local`. Proteger distinção entre horário exato, exemplos e alegações gerais de operador.
4. Propor **referências de acesso às atrações** por `destination_id` + `canonical_attraction_id` + estação, com modo, distância/duração verificadas, fonte e data. Nunca derivar uma caminhada da distância em linha reta.
5. Validadores puros: identidade, fontes HTTPS, tempo estritamente positivo quando presente, nulos honestos, datas reais, duplicação com chaves de identidade corretas, múltiplas observações conflitantes preservadas, impossibilidade de afirmar `valid_for_2027` sem fonte e dia aplicável.
6. Compatibilidade: explicar como ligar essa estrutura ao adaptador atual, e quando **não** alterar o adaptador por falta de integração aprovada. Dados novos não substituem evidência anterior sem auditoria de precedência.

## Entrega após aprovação
- Documento ADR com contrato, campos, status e exemplos completos de registros válido, parcial, local e divergente.
- Módulo puro de validação/projeção e testes, se indispensável, sem segunda lógica ferroviária; relatório de compatibilidade com os esquemas existentes.
- Arquivos sugeridos: novo `route_research_evidence_model.py`, `tests/test_route_research_evidence_model.py`, `docs/ROUTE_RESEARCH_CONTRACTS.md`. Mudanças em arquivos de ownership do integrador **somente** via integrador.

## Critérios de aceite
Validação de fontes/identidade e nulos, tratamento explícito de dados divergentes, preservação do TripPlan e das observações antigas, zero novas rotas ou estimativas. Testes cobrem erro de origem/destino, alias, fonte ausente, valores zero/negativos, data impossível, duplicados, fontes contraditórias e estados locais.

## Fora de escopo
Coletar tempos, recomendar cidade-base, calcular notas, automatizar itinerário, integrar UI ou alterar persistência.


## Contrato de revisão
Este é um documento de instruções. O diff desta PR **não implementa a funcionalidade**. Comentários de outra IA devem ser publicados neste PR, preferencialmente organizados por P0/P1/P2 e com mudanças propostas ao texto; só após aceite será autorizada a implementação.

## Revisão de alinhamento — 17/11/2026

**Escopo deste PR: somente especificação.** Implementações futuras terão PR próprio, após aprovação. A auditoria #108 é baseline histórico, não a definição do catálogo de 2027.

### Contrato proposto (dimensões independentes)
1. `source_nature` (o **que** a fonte é): `operator_date_specific_schedule | operator_route_summary | verified_secondary_reference | manual_editorial_note`. O tipo editorial jamais vira duração ferroviária comprovada.
2. `evidence_state` (o **que** foi efetivamente comprovado): `timed_observation | partial | unknown | conflict | local_access_unknown`. `conflict` representa **coleção de observações divergentes**, não fonte descartada. `unknown` não significa transporte inexistente.
3. `temporal_validity` (para **quando** vale): `historical_sample | future_date_explicitly_verified | validity_unknown | not_applicable`, sempre acompanhado dos campos independentes `sample_travel_date`, `checked_at`, `published_at` quando conhecidos e `valid_from/valid_until` quando comprovados. Nomes de arquivo com “2027” não constituem validade temporal.
4. Separar claramente `observation_id` único e estável de `journey_identity`: normalizar origem/destino **direcionais**, país, estação e identificador real de serviço quando disponível, modo, data e horário local da partida (incluindo fuso); compor `observation_id` com a origem documental/versão da fonte, preservando múltiplas observações do mesmo serviço. Para resumos sem serviço ou horário, usar uma identidade de observação de escopo **não específica** (não inventar valores). Coleta repetida idêntica deve ser idempotente; fontes distintas e horários/data distintos não colapsam.
5. Um par de cidades não é chave suficiente para horário/retorno. Guardar origem/chegada de estação e referências canônicas, `direction`, transfers com estações intermediárias quando documentados, duração positiva quando conhecida e proveniência. Campos não verificados devem ser `null`, não 0 ou aproximações.

### Compatibilidade e precedência
- **Reutilizar** `rail_evidence_unified_model.canonical_place`, `load_rail_evidence()`, `route_evidence()`, `evidence_query_model.get_rail_evidence()`, `dq30_mobility_evidence_model.validate_mobility_pilot()` e `ux503_destination_base_comparison_model.compare_wishlist_bases()`.
- O adaptador atual escolhe uma evidência **apenas para exibição**, preservando `observations` e prioridade de fontes. Nenhum contrato novo pode alterar implicitamente `status`, `minimum_oneway_min`, `source_url`, `source_dataset`, `return_2027_verified`, `comparable` ou a precedência existente.
- Propor uma projeção opt-in e puramente de leitura com versionamento explícito; preservar a coleção de conflitos e detalhes de proveniência mesmo quando a UI exibir um registro prioritário. **Não** somar observações de viagens diferentes.

### Riscos e aceite para PR de implementação futuro
- **P1 resolvido em especificação:** fonte, grau de evidência e validade temporal não são a mesma dimensão; conflito não é sobrescrito; identidade inclui direção/estação/serviço/data.
- **P2 resolvido em especificação:** ausência de dados e amostra de 2026 não viram indisponibilidade ou garantia para 2027; aliases normalizados não criam duplicatas.
- **Dependência:** auditoria #108 revisada para estabelecer snapshot/proveniência. Contrato 1 deve estar aprovado antes de **publicar** observações estruturadas novas; pesquisa exploratória independente pode levantar lacunas sem escrever no adaptador.
- **Critérios verificáveis:** testes para colisão de alias, duas estações da mesma cidade, direções opostas, dois serviços no mesmo dia, resumo sem horário, fonte repetida idempotente, divergências mantidas, amostra 2026, validade 2027 não inferida e projeção backward-compatible byte a byte dos campos legados. Nenhuma escrita em TripPlan/wishlist/base oficial.


## Rastreabilidade da implementação — revisão final 17/11/2026

- PR de implementação separado para revisão: [#116](https://github.com/clevertondecker/europe-trip/pull/116).
- Implementação independente: três eixos source_nature / evidence_state / temporal_validity, identidade direcional de serviço/estação/data, preservação de conflitos; adaptador legado inalterado.
- Este PR permanece **somente especificação**. Nenhum merge/deploy de implementação está autorizado até revisão do conjunto. Os testes de CI no PR de implementação validam contratos/código, não substituem confirmação de horários, aluguéis e acesso para datas de 2027.

## Adendo do code review — identidade de tempo e fontes corroborantes (P1)

- Para o **mesmo serviço** (IDs, direção, estações, partida local, data e contexto temporal equivalentes), duas fontes com a **mesma duração/chegada** devem ser preservadas como **corroboração**, não como conflito. O URL da fonte é atributo de proveniência e parte da identidade da observação, **não** critério de divergência. Durações/chegadas distintas do mesmo serviço são conflitos. Serviços distintos não são agrupados como conflito mesmo que compartilhem cidades.
- Contrato temporal compartilhado com #112: representar **instantes canônicos** como `departure_at`/`arrival_at` (ISO 8601 com offsets explícitos); aceitar referências históricas `travel_date + departure_local/arrival_local` HH:MM apenas como relógio local sem precisão de instante, a menos que data de chegada e offsets sejam comprovados. Nunca presumir fuso nem mudança de dia. Suportar `origin_timezone`/`destination_timezone` IANA para validar offsets quando informados.
- Testes mandatórios: duas fontes com 35 min concordantes, duas com 35/40 min divergentes, dois serviços distintos, HH:MM sem fuso, chegada no dia seguinte, mudança de offset e horário de verão; validar que `get_rail_evidence()` permanece inalterado.
- Implementação corretiva: [#116](https://github.com/clevertondecker/europe-trip/pull/116). O contrato temporal é disponibilizado também na branch #119 para permitir CI independente; convergir para **um único arquivo compartilhado idêntico** antes da integração, sem manter duplicações após os merges.

## Contrato final da integração vertical (18/11/2026)

- Distinguir `journey_identity()` (serviço direcional, estação, data e instante), `observation_id()` (conteúdo normalizado + proveniência), e `_claim_disagreement()` (divergência apenas em fatos conhecidos). Alterações em transfers, validade, source_id, checked_at, fonte e valor documentado não se perdem em deduplicação. Fontes concordantes são corroboradas.
- **Transferências:** `normalize_transfers()` produz `transfer_count` e `transfer_legs`. Legado `transfers: int` representa somente contagem; legado `transfers: list` contém detalhes; ambos são aceitos explicitamente. Uma quantidade positiva sem detalhes **não comprova a conexão**. `validate_transfer_chain()` conserva ordem de estação e cronologia UTC.
- Os módulos #116/#119 usam os mesmos arquivos `rail_temporal_contract.py` e `rail_transfer_contract.py`, sem segunda implementação de regra. Critérios de aceite: testes de mesma fonte/serviço, fontes independentes concordantes, durações conflitantes, serviço diferente, offset desconhecido, meia-noite, DST e formatos legado/novo.
