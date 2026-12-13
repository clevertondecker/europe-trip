# FIN11B — Auditoria das grandes despesas

## Etapa A.1 — diagnóstico inicial, 13/12/2026
Base funcional f1d48e8; proposta revisada fdb3cdf. Somente fixtures públicas; nenhuma consulta ou modificação de roteiro privado, nenhuma alteração de preço/produtor neste commit.

### Baseline já observado (CI FIN10B, run 49127903853, HEAD fa29132)
Colmar, 15 dias Itália, 20 dias de férias totais, grupo temporário Interlaken duas noites, EUR6,30/CHF7,10.
| Total | França/noites | Subtotal | Recomendação antes da caução | Caução |
|---:|---:|---:|---:|---:|
|45|30/29|83.296,74|83.722,74|Desconhecida|
|50|35/34|100.957,46|106.521,49|11.970,00|
|65|50/49|106.068,04|115.628,92|11.970,00|
Delta 45→50 = R$17.660,72; 50→65 = R$5.110,58. Não comparar como economia de mercado antes de explicar as rubricas. Recomendação não inclui automaticamente caução.

### Evidência estática encontrada (ainda não é decomposição observada)
- Janela começa 23/09/2027 (fixture 08/09 +15 dias); 29 noites terminam 22/10, 34 em 27/10, 39 em 01/11, 44 em 06/11, 49 em 11/11. `monthly_reference_terms` usa mínimo por mês de calendário; 29 noites não atingem 23/10, 34 atingem. `planning_housing_groups` arredonda cobrança mensal por períodos iniciados como hipótese conservadora, não regra contratual. A janela de 34 e 49 noites pode usar 2 meses inteiros; não extrapolar preço de 29 noites de um anúncio com mínimo de 1 mês.
- `seasonal_housing_context` só admite uma única faixa publicada para toda a janela. PAP Colmar 208701124 (data/housing_seasonal_tariffs_2027.json, consulta 12/12, https://www.papvacances.fr/annonce/location-gite-colmar-68000-r208701124) muda em 25/09: €700/semana, €100/noite, mínimo 7 antes; €490/semana, €80/noite, mínimo 3 depois. Todas as janelas sintéticas atravessam a mudança; duas noites na primeira faixa não provam aceitação de uma estadia contínua tarifada em duas faixas. Não relaxar seletor nem combinar as faixas sem confirmar condições.
- DATA26A Colmar (data/housing_quote_observations_2027.json): 45779 Alsace Chic €1080 anunciado +€100/mês curta duração REC06, mínimo 1 mês, água/internet incluídas, energia/aquecimento excluídos, caução €1900, um posto descrito, segundo não confirmado. 45245 €800, mínimo 1 mês, contas anunciadas incluídas, caução desconhecida; layout e termos variam entre versões, dois postos não comprovados. 34077 studio/unidade-tipo e 21368 unidade-tipo/internet desconhecida não são equivalentes qualificados. Conferir registros projetados e aliases; não inferir vencedor apenas do preço bruto.
- `_housing`: prioriza cotação estruturada exata; sem ela usa referência de planejamento sazonal/agrupada; mensal individual exige mês exato; ausência/empate pode retornar unknown, `researched_stay_estimate` permite fallback histórico francês. Hipótese a confirmar: mudança do fallback para aluguel de dois períodos + encargos em 50 dias, não aumento proporcional do mesmo imóvel. Verificar razão real, inclusive possíveis filtros/desempates.
- Snapshot data/trip.json: passagens casal 16.620/16.920; seguro e taxas 1.950/2.200 (60k/70k históricos). Referências secundárias de seguros 90 dias e SafetyWing 28 dias não comprovam cotação completa para 45–65 dias. Nenhuma substituição nesta etapa.

### Replay instrumental
`python -m unittest tests.test_fin11b_duration_audit -v`
Mesmo grupo e cesta FIN10B; 45/50/55/60/65 para 20 férias (baseline) e 30 férias (principal, instalação incluída). FIN11B_LEDGER registra rubricas, origem, cobertura, períodos, subtotal, recomendação antes da caução, caução e caixa com caução conhecida. FIN11B_DELTA reconcilia diferença centavo a centavo (None só usado como ausência de parcela no delta; desconhecidos listados). FIN11B_HOUSING registra termos e grupos reais, seleção, proveniência, fallback, faixa sazonal, taxas e utilidades. Não congela preços; invariantes de reconciliação e ausência de mutação. Usar resultados CI para confirmar diagnóstico, antes de pesquisar/corrigir. **Resultados do novo teste pendentes; a inspeção estática não confirma a decomposição.**

Próximo gate: registrar logs observados e explicar 45→50, identificar se há bug ou lacuna de dados. Depois pesquisa focal, priorizando Colmar 29/34 noites, sem repetir toda a FIN08; Itália, voos e seguro ainda não pesquisados nesta rodada.

## Etapa A.1 — diagnóstico confirmado pela CI
HEAD e4563ff, Validate Streamlit app 49130050179 (todos os quatro shards e validate passaram), Visual QA 49130050077 success. Logs do shard 2, job 151130913041, FIN11B_LEDGER/DELTA/HOUSING; dez replays públicos executados sem mutação. Nenhuma alteração de cálculo entre o baseline FIN10B e esta execução.

| Total | Férias | Subtotal canônico | Recomendação antes da caução | Caução | Caixa com caução conhecida |
|---:|---:|---:|---:|---:|---:|
|45|20|83.296,74|83.722,74|Desconhecida|Desconhecido|
|50|20|100.957,46|106.521,49|11.970,00|118.491,49|
|55|20|102.683,34|108.532,94|11.970,00|120.502,94|
|60|20|104.544,43|111.353,28|11.970,00|123.323,28|
|65|20|106.068,04|115.628,92|11.970,00|127.598,92|
|45|30|85.846,84|86.272,84|Desconhecida|Desconhecido|
|50|30|103.507,58|109.071,61|11.970,00|121.041,61|
|55|30|105.233,45|111.083,05|11.970,00|123.053,05|
|60|30|107.094,55|113.903,40|11.970,00|125.873,40|
|65|30|108.618,22|118.179,10|11.970,00|130.149,10|

20 férias, delta 45→50: aluguel +9.399,50; encargos +6.799,59 (anteriormente desconhecidos); utilidades +628,68 (antes desconhecidas); crédito de taxas −792,54; refeições externas +1.219,54; supermercado +405,95. Soma R$17.660,72. Parcela habitacional líquida R$16.035,23 (90,8%); não é aumento de mercado do mesmo imóvel. 30 férias: delta R$17.660,74. Para 45 dias: todos mínimos mensais incompatíveis, tarifa PAP cruza faixas, sem grupo/seleção; fallback histórico R$5.468,50, encargos/contas e caução desconhecidos. Para 50–65 dias: único grupo elegível Alsace Chic 45779, REC06 €1.180/mês, 2 períodos arredondados, aluguel R$14.868; taxa/utilidades/depósito são escopos distintos. 45245 e demais registros não passaram a qualificação mensal, apesar de alguns mínimos satisfeitos. Não foi empate. Encargos 50/55/60/65: 6799,59/6916,14/7032,69/7149,24; contas 628,68/729,04/829,33/929,69. Não há prova de cobrança efetiva de 2 meses pelo fornecedor; trata-se de premissa conservadora do produtor. A causa é descontinuidade de cobertura somada a uma hipótese de cobrança, não bug aritmético demonstrado. Nenhuma interpolação ou relaxamento de elegibilidade autorizado. Necessário obter referências de estadias completas comparáveis; não declarar viabilidade de 45 dias a partir do fallback. Cenário 30 férias tem 15 dias de consumo francês em férias incluindo 4 de instalação, 11 livres; no de 20, 5 incluindo instalação, 1 livre. Preservar essa diferença.

## Etapa B — pesquisa focal de moradia (13/12/2026)
Lote documental detalhado no review 6320736834; preserva FIN08. PAP 208701124 reconferido, datas/limites incompatíveis com agregação não demonstrada; Alsace Chic com mínimo de um mês, cobrança proporcional não confirmada. 45245 tem conflito de layout aberto vs quarto separado e fica fora de equivalência. Colmar Sweet Home (https://www.gites-professionnels.com/hebergement/colmar-sweet-home/) T3 desde €80/noite, descontos anunciados semanal 15%/mensal 50%, sem validade/total; Alsalori (https://www.gites-professionnels.com/hebergement/alsalori-gite/) T2 €40/noite indicativo, descontos 10%/20%; não extrapolar. Les Quatre Saisons (https://www.tourisme-colmar.com/fr/toutes-les-fiches/F235014626_les-quatre-saisons-de-bernard-moser-colmar) €710–890/semana, sem condições aplicáveis à janela. Sélestat, Metz, Strasbourg, Mulhouse: alternativas FIN08 preservadas, sem promoção de fontes incompletas.

### Airbnb — observações públicas com datas
Navegador interativo, sem login, reserva, pagamento ou contato; casal, check-in 23/09/2027, checkout 22/10 (29 noites) e 27/10 (34 noites), BRL exibido, sem reconversão. Primeira rodada registrada no review 6320782426. Segunda rodada verificou popover:
| Cidade / unidade | Noites | Preço médio mensal | Desconto longo | Desconto Airbnb | Impostos | Total mensal exibido |
|---|---:|---:|---:|---:|---:|---:|
|Colmar 969487796081367564|29|19.102,20|−9.439,50|−299,52|519,17|9.882,35|
|Colmar 969487796081367564|34|20.055,72|−9.927,75|−313,96|546,02|10.360,03|
|Strasbourg 8650525|29|25.531,60|−12.765,80|−395,75|702,12|13.072,17|

Fontes: https://www.airbnb.com.br/rooms/969487796081367564?adults=2&check_in=2027-09-23&check_out=2027-10-22 ; https://www.airbnb.com.br/rooms/969487796081367564?adults=2&check_in=2027-09-23&check_out=2027-10-27 ; https://www.airbnb.com.br/rooms/8650525?adults=2&check_in=2027-09-23&check_out=2027-10-22 .
Rótulo literal "Total mensal … por mês". Soma dos itens reconcilia com total mensal, não prova preço integral do contrato. Impostos discriminados; limpeza/serviço não discriminados, depósito desconhecido. Ajuda oficial https://www.airbnb.com.br/help/article/245 e https://www.airbnb.com.br/help/article/3409: primeiro mês antecipado e restante em parcelas para estadias longas; calendário de pagamentos na página de confirmação. 29 noites compatíveis com uma cobrança mensal, mas não declarar total completo/encargos verificados sem confirmação específica; 34 noites saldo desconhecido, não multiplicar automaticamente por 34/30 nem por 2. Nenhuma reserva efetuada. Colmar 50m², cama king, 1 quarto, 1,5 banheiros, cozinha, Wi-Fi/Ethernet, lavadora, mesa de jantar, dois postos não confirmados. Strasbourg duplex, cama queen, quarto separado, banheiro, cozinha, Wi-Fi, um espaço de trabalho exclusivo, avaliação relata trabalho remoto; não comprova dois postos. Primeira rodada Dav&Co beliche/sofá-cama, valores mensais 8942/9377; anúncio multiunidade 15643822 desde 6329/6623 não comparável por identidade/layout. Não confundir preço mensal com total nem preço desde com unidade específica.
Limite da segunda sessão: não chegou a Sélestat/Mulhouse/Metz nem a 34 noites em Strasbourg; não significa falta de imóveis. Evidência contextual datada, não cotação integral qualificada no DATA26A. **0 alterações de preço no ledger nesta etapa.** Próxima coleta focal: esclarecer total e encargos para 29/34 noites, buscar pares e completar cidades não consultadas; reduzir escopo por sessão. Não repetir grandes buscas sem nova abordagem. Itália/voos/seguro ainda pendentes. Review e CI final do PR ainda necessários.

### Airbnb — extensão às cinco bases e tentativa de total de checkout
13/12/2026, sessão pública sem login, reserva, pagamento ou contato. Dois adultos, 23/09/2027 → 22/10/2027 (29 noites). Review 6320853658 registra consulta a Sélestat/Mulhouse/Metz.
| Cidade / unidade | Mensal BRL | Original BRL | Qualificação |
|---|---:|---:|---|
| Sélestat 26680951 | 9811 | 13281 | Inteiro, quarto separado, cama casal, cozinha, banheiro, Wi-Fi, mesa de jantar; dois postos não confirmados, sem lavadora. |
| Mulhouse 995003973873499043 | 7397 | 9865 | Ficha de 1 quarto contradiz descrição estúdio; excluir até esclarecer. |
| Metz 2232250 | 6711 | 17105 | Ficha de 1 quarto contradiz descrição estúdio; anuncia espaço de trabalho, cama e dois postos não confirmados; excluir até esclarecer. |
Fontes: https://www.airbnb.com.br/rooms/26680951 ; https://www.airbnb.com.br/rooms/995003973873499043 ; https://www.airbnb.com.br/rooms/2232250 . Não houve decomposição/total integral na sessão. Anúncio 1759648462235023114 excluído por multiunidade. Cobertura geográfica 5/5, não amostra estatística; não ranquear cidades por preço de produtos diferentes.

Sessão seguinte f1e48810-f52c-4092-9934-246730ab6d32 tentou consultar etapa não vinculante de revisão dos mesmos imóveis em Colmar e Sélestat. Não houve login nem confirmação de reserva. **Rejeitar como evidência automática qualquer valor cuja janela, moeda, identidade, base de cobrança ou soma não se confirmem.** Resultado textual do agente:
- Colmar 969487796081367564, 34 noites: alegado total R$2104,03, parcelas R$1164,61 +939,42, datas agosto/setembro **2023**, incompatíveis com 2027; rótulo R$361/noite também não reconcilia com esse total; descrição de dois quartos diverge da ficha anterior (um quarto). Descartar integralmente essa observação e qualquer extrapolação para 49 noites. Manter apenas os valores mensais contextuais da sessão anterior.
- Sélestat 26680951, 29 noites: 12964,20 −3166,65 −303,74 +316,45 = **9810,26** BRL. Aritmética reconcilia e arredondamento é compatível com mensal 9811 da busca anterior. Apesar de o agente denominar "total", não comprovou independentemente inclusão de limpeza/serviço, caução ou base integral em vez de mensal. Candidato contextual mais forte, não cotação DATA26A completa.
- Sélestat, 34 noites: agente informa 15246,70 −3166,65 −346,69 +120,72 +155,40 = 12009,48; alegado total 11881,86 difere em −127,62; parcelas 5462,35 +4940,71 = 10403,06, diferença para alegado total 1478,80. Impostos e escopo não reconciliados. Não admitir nem corrigir por conta própria.
- Sélestat, 49 noites: 22516,30 −3166,65 −464,77 +120,72 +234,71 = 19240,31; alegado total 18984,89 difere em −255,42; parcelas 11429,17 +5195,15 = 16624,32, diferença para alegado total 2360,57. Impostos e escopo não reconciliados. Não admitir nem inferir curva de preço.
URLs com janela: https://www.airbnb.com.br/rooms/26680951?adults=2&check_in=2027-09-23&check_out=2027-10-22 ; https://www.airbnb.com.br/rooms/26680951?adults=2&check_in=2027-09-23&check_out=2027-10-27 ; https://www.airbnb.com.br/rooms/26680951?adults=2&check_in=2027-09-23&check_out=2027-11-11 .
Conclusão: **nenhuma cotação completa qualificada para integração automática**. Não repetir sessões longas da mesma abordagem nem alterar critérios de DATA26A. Nova tentativa somente se conseguir registrar captura fiel da página, datas visíveis na mesma tela, unidade/moeda, total integral e soma dos encargos/parcelas; senão preservar Airbnb como evidência contextual, documentar limitação e avançar demais categorias materiais FIN11B. Não alterar ledger, fallback, escolha manual, reserva, caução ou roteiro privado nesta rodada. Não confundir limitações de extração com inexistência de oferta.
