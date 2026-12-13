# FIN09B — Inventário inicial e primeiro incremento
Base FIN09C 8acc0bc, CI 49063665854. Baseline real Sélestat 45/50/65: BRL 88974.90 / 94870.97 / 103457.34, caução 630.00, três destinos (Basileia, Interlaken, Obernai), excursões conhecidas zero com lacunas, não gratuidade. Replays ainda a reexecutar no branch.

## Evidência existente
- outing_cost_evidence_2027.json: 73 itens e 12 referências unitárias. Seleção FIN07A já usa ingressos oficiais de atrações selecionadas quando catálogo não tem preço, gratuidade documentada (Luxemburgo) e direção independente; não somar novamente.
- data26b1_fare_references_2026_11.json: 45 referências originais, 5 de retorno, 27 adicionais, 14 produtos regionais. Nenhuma observação direcional de Sélestat nesse arquivo. Produtos regionais têm elegibilidade/data/cobertura próprias, não adotados automaticamente.
- rail_fare_observations_2027.json: zero cotações, oito amostras de horários. DATA/GTFS/Transitous não são evidência de preço.
- Baseline Sélestat: Obernai e Interlaken atividades a definir; Basileia ingresso geral gratuito conhecido quando selecionado; passe urbano CHF9,90/adulto/dia apenas uma zona, necessidade/cobertura não demonstrada. Bernerhof: três faixas sazonais do mesmo quarto; nenhum pernoite atribuído na fixture.
- Agrupamentos UX48 não têm sequência confirmada de trechos nem localização individual de hotel em grupos múltiplos. Preservar pendência e não somar bate-voltas. Visita datada contígua não confirma hotel; não cobrar.

## Consultas focais 13/12/2026
SNCF Connect: https://www.sncf-connect.com/train/trajet/selestat/obernai ; https://www.sncf-connect.com/train/trajet/obernai/selestat ; https://www.sncf-connect.com/train/trajet/selestat/bale ; https://www.sncf-connect.com/train/trajet/bale/selestat . Páginas consultadas não expuseram preço direcional numérico aproveitável; horários e promoção genérica não equivalem a tarifa. Manter lacunas; procurar tarifas ordinárias/publicações do operador em incremento posterior.
https://bernerhof-interlaken.ch/en/standard-twin-double-rooms/ : tabela do quarto twin/double, CHF240–310 maio–setembro, CHF180–240 outubro, CHF160–200 novembro a 23/12. Café, serviço, taxas e IVA incluídos; exceção feriados/eventos; não garante 2027. Confirma as faixas existentes, sem editar catálogo. Regra editorial proposta: ponto médio da faixa do mesmo quarto, uma vez por noite explicitamente atribuída em grupo datado de destino único e mesma base, quando faixa sazonal única cobre noites. Não usar para grupo sem data, multi-destino ou mera sequência de atribuições. Ex.: uma noite outubro CHF210, BRL1491 a CHF7,10. Hipótese, não cotação. Não deduzir aluguel da base nem café da FIN09A sem regime alimentar comparável. Sem pesquisa ou mudança de reserva global.

## Próximos incrementos
Tarifas direcionais prioritárias e cobertura de última milha, quantidade/rota demonstrada; delta alimentar por ocasião com baseline comparável; grupos com percurso efetivo (se contrato não representa, manter pendente); testes de paridade e replays FIN09A/C. A cobertura e aprovação da CI ainda não confirmadas.
