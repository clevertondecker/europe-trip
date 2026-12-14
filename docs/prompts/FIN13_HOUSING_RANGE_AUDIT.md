# FIN13 — auditoria de moradia e limites de evidência

Estado: implementação em draft #470; aceite final depende de replays executados, CI e revisão. Base de referência: 0422eefe7adc481ee13720c7e4b8563fda3720fb. Pesquisa em 13/12/2026. Casal, 15 dias Itália e 29/34/39/44/49 noites na França. Nenhuma contratação ou disponibilidade futura presumida.

## Inventário e pesquisa

Catálogo francês: 56 → 63 candidatos; 75 observações mensais, 25 indicadores de mercado, 3 tarifas sazonais e 9 alternativas preservados; 0 cotações integrais estruturadas. Contagens brutas, não número de imóveis comparáveis. Catálogo italiano: 31 propriedades preservadas; FIN13 ainda não demonstrou necessidade de alteração italiana nem completou nova pesquisa naquele catálogo.

| Base | Novos registros | Evidência e decisão |
|---|---:|---|
| Colmar | 4 | Alsalori: EUR40/noite, 10% semanal e 20% mensal anunciados; Sweet Home: desde EUR80/noite, descontos e encargos condicionais. Airbnb 52953248: EUR1870/mês; 47127014: EUR1409/mês, variante duplex EUR2814/mês, mesma identidade principal. Consulta Airbnb 23/09–11/11/2027, casal. Sem total integral nem decomposição suficiente; não multiplicar mensal, não repetir desconto, não contar variante como imóvel independente. |
| Metz | 2 | Edgarez-vous: EUR300/semana, 500/2, 650/3, 800/mês, contas anunciadas incluídas; Petit Clément EUR350/semana, limpeza EUR15, tributo anunciado 5,5%. Vigência, duração contínua e demais condições pendentes. |
| Mulhouse | 1 | Jadore: vitrine desde EUR889/mês, seis unidades não equivalem a seis amostras de preço. |
| Sélestat | 0 | Reutilizar sazonal e substituições documentais; não confundir único anúncio sazonal com mediana de mercado. |
| Strasbourg | 0 | Reutilizar ofertas mensais qualificadas; Flatio com mínimo 90 dias incompatível. |

URLs, data, condições e pendências individualizadas em data/housing_quote_observations_2027.json. Pesquisa interativa Airbnb: estúdio 49490841 excluído por ausência de quarto separado; outros resultados fora da cidade não atribuídos a Colmar. MorningCroissant: mínimo de três meses incompatível para as janelas, anúncios Barfusser com possíveis aliases e condições de eletricidade/limpeza divergentes não promovidos. Nenhum dos sete novos candidatos altera automaticamente o ledger ou constitui amostra integral. Não há comprovação de dez a quinze imóveis comparáveis por finalista. Lacunas são explícitas, não preenchidas com números inventados.

## Mudanças produtivas

- housing_finance_model.planning_housing_band: amostra com menos de cinco usa extremos observados, preservando centro; substituições pequenas usam maior custo documental plausível, não quartil interpolado. Proxies de encargos mantidos; estresse de substituição não somado integralmente ao custo do imóvel original.
- paid_month_housing_reference: fallback condicional para 28–30 noites, saída até três dias antes de completar o mês, mínimo comercial documentado de um mês. Reutiliza regras FIN02, alias REC06, grupos comparáveis e período pago. Não altera a data de saída, não oferece adoção de contrato curto, não extrapola meses extras. Precedência: cotação integral, referência ordinária, observação mensal parcial já existente e somente então fallback.
- stay_financial_projection: reutiliza o mesmo cálculo de componentes e resumo de planejamento; caução separada, fontes e período pago explícitos. Nenhum novo ledger, mudança visual, alteração de preferência privada ou ordenação deliberada.

## Baseline histórico e verificação

FIN11C registrou Colmar 29 noites R$9.882,35 (parcial), 34/39/44/49 noites R$22.296,27 / 22.513,18 / 22.730,02 / 22.946,93. Metz/Mulhouse 29 noites recorreram a histórico genérico. Não interpretar diferença 29→34 como marginal do mesmo imóvel: cobertura e modalidade diferentes. Estes são registros históricos, não novo replay do SHA base.

tests/test_fin13_housing_range.py: regressão de extremos, precedência e mês pago; matriz 5 bases × 5 durações, 30 dias de férias, EUR6,30/CHF7,10, fixture FIN08, logs FIN13_RANGE_REPLAY com grupos, amostras, componentes, reserva e caixa. Teste compara resumo e ledger canônico e garante ausência de mutação. tests/test_data27_housing_candidates.py protege não adoção e contagem. Consumidores indiretos de stay_financial_projection e planning_housing_band herdam a mudança; confirmar paridade em testes de integração e QA, não inferir validação por mera compilação.

## Gates ainda em aberto na redação

Extrair os logs do replay efetivamente executado, comparar com baseline de mesmos parâmetros e registrar faixas por duração e deltas; verificar regressões, QA e benchmark pertinentes, incluindo impacto de carregar novamente catálogos no fallback. Rodar controle de férias 20 se material. Não declarar representatividade suficiente onde amostra é pequena. Não há cotação de 2027 garantida. Não há merge autorizado.

## Complemento do inventário — 68 candidatos no HEAD 8fe9b8a

A branch recebeu mais cinco registros preliminares após o primeiro snapshot: Sélestat Roots EUR560/semana baixa estação (EUR1000 alta, período não comprovado), Strasbourg Martine's Ôm EUR350–910/semana sem período exato, Mulhouse Innov-Home 1310 EUR310/390/410 por semana profissional (domingo–sexta, preço do casal não identificado), Innov-Home 5473 sem tarifa renderizada, Strasbourg MorningCroissant 33933 EUR1500/mês com contradição entre bail mobilité, duração e caução. A contagem acumulada é 56→68 (12 candidatos novos: Colmar 4, Metz 2, Mulhouse 3, Sélestat 1, Strasbourg 2), ainda sem promoção a cotação ou amostra integral. Teste de catálogo atualizado para o conjunto FIN13 completo. Este complemento substitui as contagens do primeiro snapshot, preservado acima como histórico. CI e revisão final permanecem pendentes.
