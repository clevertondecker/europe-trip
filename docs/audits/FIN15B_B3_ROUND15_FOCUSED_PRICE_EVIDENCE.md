# FIN15B B3 — rodada 15: finalistas, filtro de preço e total em Mulhouse

2026-12-15. Lote limitado às cinco pesquisas restantes do teto de 20 adicionais, sem TinyFish, sem pagamento, contato, login em fornecedor ou reserva. 23 tentativas de busca acumuladas no projeto (3+20); uma falha de preflight de conta sem executar busca. Saldo observado no último account.json: 228/250 disponíveis, 22 usados na conta, plano gratuito. O uso de conta variou entre execuções e não coincide necessariamente com tentativas do projeto; não atribuir diferença a cache sem evidência.

## Airbnb — quatro buscas focais
Commit e6f4774; run https://github.com/clevertondecker/europe-trip/actions/runs/49618510911 success, artifact 16917367726 baixado e inspecionado. SHA256 e9a773858ca149e7630cf63217cad3f05269eda8cb04837b886a52d467952411. Entrada 23/09/2027, dois adultos, EUR, entire_home, bedrooms=1, caixas geográficas das duas finalistas. Saídas 27/10 (34 noites) e 11/11 (49); max_price 1586 e 2286 respectivamente, tentativa de limitar custo integral ao equivalente EUR1400/30 noites. Documentação https://serpapi.com/airbnb-search-api descreve max_price como preço da viagem e bedrooms como mínimo. No retorno, todos os qualificadores são par mois, inclusive alguns displays acima do próprio max_price; portanto não interpretar filtro como limite integral comprovado. A página pública https://www.airbnb.com/help/article/125 explica que o checkout discrimina o total e que podem existir taxas externas. Não inferir total multiplicando mensalidade.

| Região/janela | n | Mín mensal | Mediana mensal | Máx mensal | <=1400 |
|---|---:|---:|---:|---:|---:|
| Colmar 34 |18|1006|1506|1671|7|
| Colmar 49 |18|1035|1711.5|2402|3|
| Sélestat 34 |15|1161|1439|1589|5|
| Sélestat 49 |18|1145|1595|2304|3|

69 observações, 17 novos IDs, 46 novas combinações ID/checkout frente aos quatro ZIPs Airbnb válidos anteriores. Acumulado 285 displays geograficamente válidos, 207 IDs, 256 combinações ID/checkout; IDs podem representar grupos/aliases e não unidades independentes. Caixa geográfica inclui entorno. Não misturar médias e totais.

### Identidades e qualificação
- Colmar 1032003410287242046 EUR1275.84/34 noites: https://www.airbnb.fr/rooms/1032003410287242046, linhas 78–87, 112–139. Unidade inteira 30m², cozinha e banheiro, internet de alta velocidade anunciada, nota 4.64/137. Quarto separado e ergonomia para dois não demonstrados. Não promover.
- Colmar 1289978811896476895 EUR1442.91/34: https://www.airbnb.fr/rooms/1289978811896476895, linhas 78–87, 112–146. Dois quartos (segundo com sofá-cama), cozinha, banheiro, Wi-Fi, lavadora e longa estadia anunciados, nota 4.81/77. Preço acima do limite; internet operacional e ergonomia pendentes.
- Colmar 1157885199452819315 EUR1006/34: https://www.airbnb.fr/rooms/1157885199452819315, linhas 108–121. Studio e bail mobilité obrigatório; excluir do grupo turístico adequado.
- Colmar 694866283422656521 EUR1035/49: https://www.airbnb.fr/rooms/694866283422656521, linhas 121–124. Studio, não quarto separado.
- Colmar 16494474 EUR1154/34: https://www.airbnb.fr/rooms/16494474, linha 111. Studio 28m², não referência central.
- Wintzenheim 1230422577891333744 EUR1168/34: https://www.airbnb.fr/rooms/1230422577891333744, linhas 77–83, 114–146. Cozinha explicitamente indisponível; excluir e não atribuir a Colmar.
- 15646160 EUR1053/49: grupo Sebastien/Christelle, preço variável entre unidades; alias provável do grupo 15643822, página individual inacessível. Não somar como novo imóvel independente.
- Sélestat 1827424879451521107 EUR1242.37/34: página individual inacessível; não confirmar layout ou internet. Não confundir com 1827560963506758257.
- 50654044 EUR1339/34: https://www.airbnb.fr/rooms/50654044 é Châtenois, não Sélestat.
- Sélestat 1332636860226123839 Gîte des capucins EUR1414.29/34 e EUR1405 arredondado/49: https://www.airbnb.fr/rooms/1332636860226123839, linhas 66–107, 122–132 (snapshot antigo). 50m², sala, quarto separado, cozinha, banheiro, Wi-Fi; limpeza pelo hóspede ou forfait EUR20–50. Não afirmar se taxa incide no display. Nota 5.0/3 no snapshot. Alias provável de candidato municipal capucins; não duplicar. Acima do teto nas duas janelas.
- Sélestat 30304438 EUR1572.35/34 e EUR1519.12/49: https://www.airbnb.fr/rooms/30304438, linhas 68–107, apartamento inteiro, cozinha, lavadora, nota 4.28/81. Acima do teto.
- Sélestat 1387640217594482277 EUR1584/34: https://www.airbnb.fr/rooms/1387640217594482277, linhas 97–115 (snapshot antigo), studio; possível alias Le Petit Nid Booking, não duplicar.
- 53225009 não tem Wi-Fi, conforme rodada 14; nenhum dos três displays de 49 noites <=1400 é candidato adequado comprovado dentro de Sélestat (outros dois em Châtenois e Orschwiller).

Parecer: abaixo de EUR1400 ainda não demonstrada oferta consistente adequada nas duas finalistas. Não concluir inexistência de oferta. Candidatos acima do limite preservados.

## Booking — uma busca Mulhouse 49 noites
Primeiro run 49618785735 falhou na consulta de conta (URLError), antes de qualquer busca. Uma nova execução https://github.com/clevertondecker/europe-trip/actions/runs/49618923423 success, artifact 16916589281, SHA256 330dfef8938e457c1ffe00e533c18072355c20434d7d5f5b63277ce3df7085af. 25 resultados, zero rejeições geográficas, moeda EUR, 23/09–11/11/2027, 2 adultos, uma unidade, classificação >=8, apartamentos/casas, ordenado por preço. Todos têm extracted_price e extracted_taxes_and_fees. Fonte semântica https://serpapi.com/booking-api. Somar encargos publicados uma vez; não certificar ausência de outros encargos, caução ou disponibilidade. Equivalente de 30 noites = total ×30/49 apenas para comparação, não regra de faturamento.

| Oferta | Preço | Encargos | Total 49 noites | Equiv. 30 noites | Qualificação |
|---|---:|---:|---:|---:|---|
| Evasion Mulhousienne 11053089 |1682.47|242.28|1924.75|1178.42|75m², 2 quartos, sala, cozinha, banheiro e Wi-Fi |
| Esprit France 11978658 |1748.00|249.41|1997.41|1222.90|studio ~15m²; não adequado |
| Spacieux 2 Pièces 13772345 |2192.91|339.90|2532.81|1550.70|53m², 1 quarto, tram anunciado a 100m; acima do teto |

Evasion: https://www.booking.com/hotel/fr/evasion-mulhousienne.fr.html e https://www.gites.fr/gites_evasion-mulhousienne_mulhouse_h7413015.htm corroboram 75m², 2 quartos, 46 Rue de la Hardt; https://www.booking.com/hotel/fr/evasion-mulhousienne.html indexa Wi-Fi gratuito e gare a 1,9km. Página inglesa aberta exige JS; não contornar. Nota no payload 8.5. Não confirmar velocidade, dois postos, acesso porta-a-porta, condições tarifárias ou checkout. Oferta observada para a janela, não preço meramente mensal. EUR1924.75 ×6.30 = BRL12125.93. Limite equivalente 49 noites EUR2286.67. Apenas 2/25 ofertas abaixo, uma studio inadequado; Evasion é evidência concreta e promissora, não amostra suficiente nem reserva.

Mediana todos os 25: EUR2995.08, máximo EUR3962.69. Para as mesmas datas e casal, Colmar Booking menor EUR3468 (30 noites equivalente EUR2123.27), Sélestat EUR2249.49 (EUR1377.24, studio 25m²), Mulhouse EUR1924.75 (EUR1178.42, dois quartos). Não comparar amostras como representativas nem concluir economia líquida sem logística. Filtros de ordenação não idênticos à rodada 13.

Registro de todos os IDs Booking, preço+encargos:
11053089:1682.47+242.28,11978658:1748+249.41,13772345:2192.91+339.9,15223230:2316.36+359.04,15796163:2373.74+360.95,15817202:2485.98+376.8,13471684:2507.73+380.17,16491998:2530.18+392.18,11420731:2539+359.86,11024976:2552.12+360.31,8643429:2559.09+393.56,13575187:2620.59+374.49,12559386:2624.85+403.75,14380380:2639.6+143.25,12571848:2652.5+408.04,8559085:2840.02+403.35,11574789:2899.91+449.49,10414889:2919.08+414.59,9749846:2950.73+594.65,14033066:3118.18+483.32,15835386:3119.3+472.64,13077438:3129.29+169.91,9189967:3143.25+637.19,11257826:3297.05+665.64,12715450:3300.82+469.27.

## CI e gate
Corrigido teste integrado FIN11C (commit 38191be) para conferir 10 observações contextuais, incluindo as três identidades novas da rodada 14, sem enfraquecer guardrails de aplicabilidade, completude ou replay. Run 49618444025 success; run 49618510826 success. Nenhuma mudança de produção nesta rodada. Evasion e demais ofertas Booking seguem contexto porque o contrato de cotação exige verificação de encargos obrigatórios, disponibilidade e condições. Não converter automaticamente em quote. Mantidos plano privado, seleção, orçamento, ranking e reserva. B3 comercial parcial; B4 e revisão do HEAD final pendentes. Nenhuma consulta adicional sem novo limite ou estratégia explícita; teto acordado de 20 adicionais atingido.
