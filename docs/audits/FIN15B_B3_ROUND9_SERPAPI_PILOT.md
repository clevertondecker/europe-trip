# FIN15B B3 — rodada 9: piloto SerpApi

2026-12-15. Secret do mantenedor utilizado apenas no runner; sem chave em código/logs/artefato. 2 requisições iniciais, sem plano pago ou TinyFish. Run https://github.com/clevertondecker/europe-trip/actions/runs/49612291989, artifact 16913932696 (ZIP efetivamente baixado e inspecionado). Consulta 23/09–11/11/2027, 49 noites, 2 adultos, entire_home, EUR, airbnb.fr.

## Colmar

18 resultados, todos na região; 15 com título Colmar, três periféricos (não agregar). Todos price_qualifier = par mois; price_breakdown inclui valor médio mensal, desconto, economias e impostos quando discriminados, e total por mês. Não é total contratual de 49 noites, não inferir multiplicador ou taxa ausente.

| ID | Município exibido | Mensal arredondado EUR |
|---|---|---:|
| 1184862201291906150 | Colmar | 1262 |
| 969487796081367564 | Colmar | 1672 |
| 15643822 | Colmar | 1053 |
| 49490841 | Colmar | 808 |
| 1631203201792857044 | Wintzenheim | 794 |
| 48866429 | Turckheim | 1137 |
| 52953248 | Colmar | 1870 |
| 11675106 | Sigolsheim | 1100 |
| 38429085 | Colmar | 1936 |
| 1115013209240299957 | Colmar | 3986 |
| 897191311536957815 | Colmar | 3249 |
| 40251654 | Colmar | 1479 |
| 47127014 | Colmar | 1442 |
| 1483835908002572903 | Colmar | 1928 |
| 11968097 | Colmar | 1773 |
| 1515381514369855292 | Colmar | 1830 |
| 764115178774651149 | Colmar | 2402 |
| 759327145262047729 | Colmar | 1740 |

IDs 1184862201291906150 (bail mobilité, não promover), 969487796081367564 (alias já catalogado), 15643822 (grupo, preço pode variar; referência Le Deuxio F1 30m²). ID 49490841 Studio VUE RARE, 4.89/161, preço detalhado 807,21 EUR/mês incluindo impostos 51,39 EUR; falta qualificar unidade, contrato, conforto/trabalho. IDs agrupados não equivalem a unidades independentes. Páginas individuais https://www.airbnb.fr/rooms/{listing_id}. Dados não promovidos ao ledger.

## Sélestat

18 resultados fora da região-alvo (Tailândia, Camboja, México, etc.; um em Illkirch-Graffenstaden). Rejeição integral apesar de API retornar sucesso. Não utilizar valores nem misturar geografia. Commit 5edf24a dispara 1 consulta adicional com map_bounds 48.30,7.50,48.22,7.37, validação obrigatória das coordenadas e sem repetir Colmar. Caixa geográfica inclui arredores, não delimita município; título e localização ainda precisam ser verificados. Resultado dessa segunda execução pendente neste registro.

## Gate

Validação técnica de acesso positiva; não confundir o campo mensal com total da estadia. Nenhuma nova cotação integral, nenhuma alteração no catálogo canônico ou orçamento. Antes de ampliar, comprovar a adequação geográfica, uso permitido do fornecedor, deduplicação e critérios de conforto. Manter escopo gratuito e limitar consultas explicitamente. 

## Resultado da correção e política de consumo

Run https://github.com/clevertondecker/europe-trip/actions/runs/49612457795 success, artefato 16915195922 baixado e inspecionado. 18 resultados dentro da caixa geográfica; zero rejeições por coordenadas, mas município individual ainda não confirmado. Exemplos: Chez Joséphine EUR1145, Appartement Atelier EUR1324, Superbe appartement avec grande terrasse EUR1356, Gîte des capucins Sélestat EUR1405, Sylo Sélestadien ID 1759648462235023114 EUR1465, Charmant Cottage Châtenois EUR1484. Todos displays mensais. Não equiparar automaticamente Sylo ao ID agregado 1473736547450045959 da rodada 8. Preservar separação geográfica e identidade.

Consumo observado: três requisições HTTP no piloto (duas iniciais + uma correção), uma com resultado geográfico inútil. Saldo real da conta não verificado; limite nominal informado de 250/mês. Diretriz explícita do mantenedor: usar acesso com parcimônia. Não repetir consultas já válidas; reutilizar artefatos e qualificar imóveis em páginas públicas; começar por apenas uma página por cidade/janela prioritária; evitar paginação, janelas adicionais e retries indiscriminados. Proposta de teto inicial adicional 20 requisições, contabilizando tentativas e erros, e reservar a maior parte da franquia para depois de avaliar ganho informacional. Não disparar novas consultas nesta rodada documental. Nenhuma alteração no ledger.
