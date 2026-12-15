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
