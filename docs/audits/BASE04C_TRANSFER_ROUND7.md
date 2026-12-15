# BASE04C — lote 7: transferências Itália–Alsácia–Brasil (15/12/2026)

[Observações estruturadas](base04c_transfer_round7_2026_12.json). Pesquisa pública, não acesso ao roteiro privado. Comparação preliminar para casal, com perfil sintético de uma mala despachada de 23 kg e um item pessoal por adulto (não é preferência confirmada). Datas-alvo de entrada 23/09/2027 e saída 22/10, 27/10, 01/11, 06/11 e 11/11/2027. Não escolher a última cidade italiana ou o aeroporto sem escopo comum.

## Itália → Alsácia

- [Trenitalia EuroCity](https://www.trenitalia.com/it/eurocity/eurocity-per-la-svizzera.html), L633–647: dez serviços Milano–Basel no conjunto dos sentidos em dias úteis, doze no fim de semana. Não tratar como frequência por sentido. [SBB](https://business.sbb.ch/en/tickets-offers/tickets/tickets-europe/italy.html) publica CHF42 desde Basel a Milano; sentido inverso e público empresarial, não reutilizado como preço Itália→França. Falta cotação Milano→Basel, conexão para a base, margem e bagagem.
- [SNCF Milan–Strasbourg](https://www.sncf-connect.com/train/horaires/milan/strasbourg), captura antiga de 28/11/2026: alternativa observada de 11h07, com 2h03 entre Paris Gare de Lyon e Paris Est. Mudança de estação, não mera troca de plataforma; transporte local e margem com bagagem ainda desconhecidos. Não aplicar horários a 2027.
- [easyJet Roma Fiumicino–Basel](https://www.easyjet.com/en/cheap-flights/rome-fiumicino/basel-mulhouse-freiburg): página comercial dinâmica não retornou preço ou data válidos quando aberta; preço indexado em GBP rejeitado. [Taxas gerais](https://www.easyjet.com/en/terms-and-conditions/fees?sc_customer=122705607), L222–243: pequena bolsa 45×36×20 cm incluída; mala 23 kg desde GBP9,49 online, GBP40 no balcão. Não combinar mínimos nem converter em preço da rota. Cotar assento, bagagem, ida ao aeroporto e saída do terminal no mesmo contexto.

## Acesso ao aeroporto e Brasil

- [EuroAirport](https://www.euroairport.com/transports), L47–64: linha 11 até Saint-Louis Gare, nominalmente 10–15 min e EUR3 por pessoa (já registrada no lote 4, não duplicar). O aeroporto informa conexões ferroviárias para Mulhouse, Colmar, Sélestat e Strasbourg; não extrapolar frequência/serviço para estações candidatas. L117–122: táxi aeroporto→gare Mulhouse EUR60–65 dia / 85–90 noite; Colmar EUR125–135 dia / 170–180 noite, preços aproximados e capacidade de bagagem desconhecida. Não espelhar para aeroporto, nem atribuir a outras cidades.
- [Strasbourg→CDG](https://www.sncf-connect.com/train/trajet/strasbourg/roissy-charles-de-gaulle), L26–44: TGV anunciado desde 1h56; cinco referências de tarifa por adulto/ida/segunda classe: 15/12/2026 EUR74; 18, 19 e 25/12 EUR91; 27/12 EUR169. São mínimos publicados de dezembro, não amostra representativa de outono 2027. Estação terminal 2; confirmar terminal do voo e margem. [SNCF TGV](https://www.sncf-connect.com/tgv-inoui/trajet/milan/paris) informa limite de dimensões de dois volumes e item pessoal; confirmar composição e condições do serviço real.
- Air France publica [CDG→GRU](https://wwws.airfrance.fr/fr-fr/vols-pour-sao-paulo), [BSL→GRU](https://wwws.airfrance.fr/fr-fr/vols-de-mulhouse-bale-a-sao-paulo) e [SXB→GRU](https://wwws.airfrance.fr/fr-fr/vols-de-strasbourg-a-sao-paulo). A existência da página não prova voo direto nem conexão específica. Não admitidas ofertas ida e volta de outros períodos, nem divisão por dois para inferir ida. [Bagagens adicionais](https://wwws.airfrance.fr/information/bagages/bagages-supplementaires-plus-grands-plus-lourds): 23 kg/158 cm para Economy; custo e franquia efetiva dependem da tarifa. Ainda falta preço com bagagens e transferência ao destino brasileiro.

## Cadeias candidatas, não roteiros confirmados

| Base | Hub a investigar para transferência | Pendências |
|---|---|---|
| Benfeld / Brumath / Barr | Strasbourg | Trecho estação–hub, voo/trem e margem |
| Rouffach | Mulhouse | Horários, retorno tarifário e acesso à gare |
| Châtenois | Sélestat | Última milha, bagagem, domingo/retorno noturno |
| Colmar / Sélestat | Strasbourg (CDG) ou eixo Saint-Louis (BSL) | Comparar alternativas na mesma janela |

As cadeias estruturadas não são roteamento, orçamento nem proposta de escolher aeroporto. Para uma comparação válida, usar o mesmo ponto italiano, destino brasileiro, perfil de bagagem, datas, moeda e conexões; se o cenário muda aeroporto, considerar o preço total do voo e transferências e não apenas a distância.

## Integração e gates

Inspecionados `official_budget_model.py`, `unified_budget.py`, `base_scenario_impact.py`, `financial_comparison_model.py` no HEAD 734ef88. O contrato existente de delta de voos é assinado em BRL; não criar outro total nem preencher esse delta com referências parciais. Preservar a atribuição dos traslados italianos e a separação de componentes. Nenhuma alteração produtiva, oficial ou privada; nenhum contato, compra ou TinyFish.

Resultado: sete alternativas de percurso investigadas; cinco novas referências datadas de preço ferroviário e dois intervalos aproximados de táxi (cada um com dia/noite), três referências de regras de bagagem. A navette é rechecagem do lote 4. Zero transferências integrais qualificadas. Comparação financeira de mesmo escopo, replays FIN08/FIN13 e review final seguem pendentes.
