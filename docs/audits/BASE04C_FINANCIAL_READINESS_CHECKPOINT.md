# BASE04C — baseline financeiro e início da qualificação (15/12/2026)

## Estado de entrada
Main congelada em `71a0f86943cbeee93697d677ebbc9ed1721e9e78` (BASE04B). A e B concluídas, FIN14 encerrada parcialmente. O [prompt revisado](../prompts/BASE04C_FINANCE_PLAN_INTEGRATION.md) distingue pesquisa, comparação de custo e adoção autorizada. Nenhuma candidata tem autorização de promoção ou cotação integral. Sem acesso a plano privado, TinyFish, reserva, contato ou gastos.

## Reconstituição auditável
[Triagem FIN14](base04c_fin14_housing_triage_2026_12.json) contém 26 IDs de anúncios individuais, 5 séries de duração (21/25 células com display), linhas da fonte e o blob Git `57a0136244e47152b39e0f01c727c1447a368999`. Os 21 displays não são 21 imóveis; cinco repetem os IDs na janela de 29 noites, quatro lacunas são Rouffach. Há 42 combinações ID/janela com display na união dos dois quadros (26 + 16). Não inferir independência física entre canais, preço integral ou disponibilidade. Uma observação de Châtenois 50968714 tem quatro componentes reconciliados: EUR 1339,30 exibidos, não valor final. Demais observações permanecem exclusivamente na triagem, sem preencher componentes desconhecidos com zeros.

[Pipeline 49452969189](https://github.com/clevertondecker/europe-trip/actions/runs/49452969189), HEAD fd65ac9, três testes aprovados. Artefato 16838258777 SHA256 `be73bde29058bf3f8aa80016a3ba8d802a65afedd03825002d60a74f71b42d56`. O script `tools/base04c_finance_inventory.py` reaproveita DATA26A e FIN02 explicitamente, sem alterar o JSON produtivo. As linhas existentes do produtor de moradia permaneceram idênticas nas cinco janelas, após filtrar o escopo candidato. Não é ainda replay completo FIN13/FIN08 independente.

| Base | IDs históricos 29 noites | Células na série individual | Amostras Paris dentro do limite bilateral /3 | Referência de moradia candidata utilizável |
|---|---:|---:|---:|---:|
| Benfeld | 5 | 5 | 3 | 0 |
| Brumath | 6 | 5 | 2 | 0 |
| Rouffach | 5 | 1 | 0 | 0 |
| Barr | 5 | 5 | 0 | 0 |
| Châtenois | 5 | 5 | 0 | 0 |

Paris é apenas evidência preliminar da BASE04B. FIN14 tem exemplos adicionais noutras datas e margens diferentes, que não serão descartados nem fundidos como itinerário único. 

O produtor canônico, mesmas cinco janelas e FX de referência, retornou os seguintes **tipos de referência**, não orçamento completo:
| Base existente | 29 noites | 34/39/44/49 noites | Amostras somadas em grupos mensais por janela longa |
|---|---|---|---:|
| Colmar | sem referência ordinária | mensal | 1 |
| Sélestat | sazonal | sazonal | 0 |
| Strasbourg | sem referência ordinária | mensal | 6 |
| Mulhouse | sem referência ordinária | mensal | 1 |
| Saverne | sem referência ordinária | sem referência ordinária | 0 |
Este diagnóstico consulta planning_housing_reference, não toda a cadeia de fallback do orçamento (ex.: paid_month_housing_reference). Grupos diferentes não formam uma amostra homogênea. Zero cotações integrais aplicáveis das dez cidades; não inferir ausência de moradia.

## Primeiro lote dirigido — Benfeld (rechecagem pública em 15/12/2026)
- [Roomlala 191655](https://www.roomlala.fr/listing/centre-alsace-colmar-selestat-strasbourg-europa-park-191655): ficha individual reaberta, EUR603/mês, EUR298/semana, EUR49/noite, limpeza EUR20, caução EUR300, duração anunciada de 2 noites a 6 meses. Cozinha, internet, contas, preço para casal, periodicidade e acesso não demonstrados. Mensagens genéricas de formulário não comprovam regra específica ou indisponibilidade. Mesma identidade FIN14, não novo imóvel nem cotação.
- [La Vignette, operador](https://www.lavignette.net/-propos3): cinco apartamentos anunciados, fibra, estação a cerca de 1km, cozinha opcional. [France-Voyage 130682](https://www.france-voyage.com/locations-vacances/location-benfeld-130682.htm), captura antiga, anuncia longa estadia desde 10 noites a EUR55/63 por noite ou 385/441 por semana conforme temporada; caução 300, taxa 0,80 por pessoa/noite. Não aplicar cumulatividade dos descontos, temporada ou tributo a 2027 sem confirmação. Alias provável do anúncio Airbnb 1168756831103256778; não contar cinco unidades. Link público de calendário do operador inacessível na abertura, nenhum total datado.
- [Ravissante Suite 261007261](https://www.grandried.alsace/detail/86/1857/261007261/location-de-vacances-de-vincent-kalt-entre-strasbourg-et-colmar-ravissante-suite-benfeld/): ficha confirma dois quartos, 60m², cozinha, Wi-Fi, banheiro privativo, EUR300–420/semana conforme estação, limpeza EUR30 e tributo extra. Calendário publicado encerra em 31/12/2026; não usar tarifa para outono 2027. Alias Airbnb 649721428950564223 já documentado na FIN14. Zero novas cotações e nenhuma nova identidade contabilizada.

## Matriz inicial de impactos (contratos a preservar)
| Domínio | Consumidores / contrato | Decisão nesta fase |
|---|---|---|
| Catálogo e capacidades | base_research_expanded_model, base_scenario_model, REC04, BASE04B research_catalog | Escopo explícito de pesquisa; padrão intacto. Não alterar flags oficiais. |
| Moradia | DATA26A, housing_finance_model, housing_quote_observations_2027.json, seasonal tariffs, FIN08/FIN14 | Reutilizar validação e produtor; separar displays, grupo mensal, tarifa sazonal, cotação, caução e caixa; não escrever dados não qualificados. |
| Passeios, tarifas e transporte | REC06/REC11, outing_financial_projection, rail_fare_observations_2027.json, atrações/rotas | Validar sentido, modo, passe, datas, custos para casal, última milha e transporte de acesso. Nenhuma tarifa imputada. |
| Custos cotidianos e transferências | official_budget_model, unified_budget, base_scenario_impact | Usar componentes existentes; custo de acesso incremental por passeio necessário; Itália intacta. |
| Projeções e revisão | financial_comparison_model, financial_review_handoff, cotação/ledger | Mesmo cenário, FX, datas, destinos e cobertura; não criar total paralelo nem adotar incompletos. |
| Habilitação e persistência | TripPlan.BASES, VALID_BASES, SUPPORTED_ROUTE_BASES, seleção, armazenamento e replays | Nenhuma modificação antes de gate e autorização individual; confirmar compatibilidade e regressão independente. |
| UX | Explorar/Comparar bases, Planejamento, Visitas, Cotações, Orçamento | Manter consulta existente; desenhar integração financeira somente após evidências úteis; sem novo painel de orçamento paralelo. |

## Próxima implementação
1. Aprofundar moradia de Benfeld primeiro, com operadores locais, Booking/Abritel/Airbnb públicos e locação temporária realmente admissível; ampliar Brumath/Rouffach e preservar Barr/Châtenois. Identificar unidades, preços integrais, encargos, dois postos, estação e supermercado. Almejar 10–15 unidades compatíveis onde viável, sem selecionar apenas preços baixos. Não repetir consultas bloqueadas.
2. Pesquisar cesta cotidiana e custos de acesso/retorno para a mesma seleção de passeios, com passes regionais sem dupla contagem e transferências. Confirmar Paris habitual, em ambos sentidos, sob política de conectividade; não transformar amostras em garantias.
3. Somente depois formar comparações financeiras homogêneas pelo ledger existente. Se nenhuma candidata tiver evidência suficiente, documentar insuficiência e não habilitar. Replays FIN13/FIN08 completos, regressões, QA e review formal pendentes.
