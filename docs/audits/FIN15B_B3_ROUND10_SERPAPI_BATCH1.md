# FIN15B B3 — rodada 10: lote econômico SerpApi
2026-12-15. Run [49613046867](https://github.com/clevertondecker/europe-trip/actions/runs/49613046867), artifact 16914292761, ZIP efetivamente inspecionado. Commit 78e3161. Cinco requisições, sem paginação/retry; 18 resultados por caso, zero rejeições por coordenadas. A caixa geográfica não prova município. Todos qualificadores par mois; não são totais da estadia. Datas 23/09/2027–22/10 ou 11/11/2027, dois adultos, EUR, entire_home. Sem TinyFish, plano pago, contato, reserva ou alterações privadas.

## Sumário acumulado dos sete casos válidos (inclui rodada 9)
| Região | Noites | n cartões | Mínimo | Mediana | Máximo | <=1300 |
|---|---:|---:|---:|---:|---:|---:|
| Colmar e arredores | 49 | 18 | 794 | 1706 | 3986 | 6 |
| Sélestat e arredores | 49 | 18 | 1145 | 1546 | 2749 | 1 |
| Colmar e arredores | 29 | 18 | 845 | 1746 | 2764 | 3 |
| Metz e arredores | 49 | 18 | 1072 | 1613 | 2598 | 6 |
| Mulhouse e arredores | 49 | 18 | 544 | 1307.5 | 2216 | 9 |
| Strasbourg e arredores | 49 | 18 | 789 | 1362 | 2328 | 8 |
| Sélestat e arredores | 29 | 18 | 1109 | 1548 | 3068 | 2 |

126 observações e 108 IDs distintos; ID pode representar grupo, não unidade. Amostra ordenada pelo provedor, não probabilística nem faixa recomendada; preços arredondados do campo extracted_price. Não misturar periferia com cidade. Dados não comprovam totais ou disponibilidade contratual.

## Registros do lote: ID:EUR/mês
Metz 49: 26598538:1072, 807303697166267579:1102, 1196792714143869345:1108, 824448161929145876:1222, 1502860858121610119:1223, 525006636075432558:1244, 30787431:1387, 37560429:1586, 1498574594158130408:1586, 1312988705998569562:1640, 1628895098430923973:1669, 1789632306733675962:1823, 988337937751970218:1841, 43305291:1851, 52588622:1945, 1801660736665018687:2150, 49722731:2249, 1271647552291480605:2598.

Mulhouse 49: 51389383:544, 1394881597897993509:985, 46834455:1021, 553307542485989317:1061, 1106402255981840577:1118, 1555634925088761047:1119, 610022304691844452:1186, 995003973873499043:1223, 1823263704579261539:1263, 1229068058641514585:1352, 9821008:1386, 1090399023029039768:1391, 1553611174908071064:1408, 1825664733082471632:1431, 40165363:1445, 1405953362048703406:1464, 1722342948560226112:2128, 1723891728752461535:2216.

Strasbourg 49: 569577404187128843:789, 809369105957010087:913, 1278927584369030859:936, 1385288128216052678:955, 8161511:1016, 44503761:1033, 53373228:1156, 41470180:1234, 1548579753106830575:1302, 22258876:1422, 1502953340758062347:1437, 15766918:1517, 53865084:1542, 19423374:1910, 1225247883818633652:1934, 696363712310969548:2078, 867024:2103, 1558936526105834955:2328.

Colmar 29: 49490841:845, 17611441:845, 15643822:1021, 1406438168090839510:1430, 40251654:1443, 1542901672703662225:1479, 629387816740475648:1553, 969487796081367564:1594, 29044640:1621, 1297197506072846687:1871, 38429085:1924, 21828513:1948, 1172440283031932527:1987, 764115178774651149:2328, 1832627944418100343:2459, 818837298544953254:2671, 522054310712025341:2676, 896319447252873777:2764.

Sélestat 29: 50663897:1109, 27918064:1265, 53225009:1311, 50968714:1340, 1332636860226123839:1342, 1759648462235023114:1421, 1210969757859236319:1440, 1387657279243984527:1511, 1657968089986699402:1513, 26680951:1583, 29091189:1606, 21457197:1627, 1827560963506758257:1831, 1427570662869943931:1870, 1215902949275937290:2123, 1535512688985898898:2296, 1412022054497301123:2390, 1135608755039247167:3068.

## Comparação por ID, 29→49 noites
Colmar: 6 IDs pareados, mediana da variação mensal +2.81%; studio 49490841 845→808 (-4.38%), grupo 15643822 1021→1053, 40251654 1443→1479, 969487796081367564 1594→1672, 38429085 1924→1936, 764115178774651149 2328→2402. Caixas de pesquisa diferentes entre janelas, comparação apenas mesmos IDs.
Sélestat: 12 IDs pareados, mediana +3.32%; todos aumentaram. 50663897 1109→1145, 27918064 1265→1324, 53225009 1311→1356, 50968714 1340→1468, 1332636860226123839 1342→1405, 1759648462235023114 1421→1465, 1210969757859236319 1440→1484, 1657968089986699402 1513→1554, 26680951 1583→1636, 29091189 1606→1659, 1215902949275937290 2123→2196, 1412022054497301123 2390→2464.
Não presumir maior desconto mensal ao estender estadia. Datas/estação mudam, grupo pode mudar unidade; não causalidade.

## Qualificação gratuita
URLs individuais https://www.airbnb.fr/rooms/{ID}, consulta web independente de novas requisições SerpApi:
- 51389383 Mulhouse EUR544: 18m², sofá-cama e cama mezzanine, kitchenette, Wi-Fi limitado a 40GB/semana. Rejeitar como referência central para dois trabalhadores.
- 1394881597897993509 Mulhouse EUR985: inteiro, 2 quartos, 1 banheiro, espaço de trabalho anunciado; candidato prioritário, não validar dois postos, velocidade ou total ainda.
- 49490841 Colmar EUR808: studio inteiro para casal, kitchenette, 15 minutos a pé da gare segundo anfitrião; quinto andar com escada final, sem dois postos confirmados.
- 15643822 página individual exibe Le Primo 30m², corrige referência anterior a Le Deuxio; cartão é grupo, preço não atribuível inequivocamente à unidade.
- 569577404187128843 Strasbourg EUR789: studio inteiro, capacidade dois, próximo do tram segundo anfitriã; não validar adequação laboral ainda.
- 809369105957010087 Strasbourg EUR913: título indica bail mobilité; não promover sem elegibilidade.
- 50663897 Chez Joséphine EUR1145/1109 é Châtenois, não Sélestat.
- 27918064 Atelier EUR1324/1265 é Orschwiller, não Sélestat.
- 53225009 Sélestat EUR1356/1311: inteiro para dois, 1 quarto, terraço 47m², centro histórico a 10 min a pé segundo anúncio, sem dois postos confirmados.
- 1759648462235023114 Sylo página é grupo de dois apartamentos, não atribuir EUR1465/1421 ao duplex ou contar duas unidades.
- 1631203201792857044 Wintzenheim EUR794: página direta inacessível; grupo, não atribuir preço a unidade nem ao município Colmar.

## Consumo e gate
Total conhecido 8 requisições (3 piloto + 5 lote), 242 de 250 teóricas se nenhuma outra utilização; saldo real não verificado. 15 do teto adicional de 20 ainda não utilizadas. Não agendar ou repetir. Workflow não roda em reruns (run_attempt==1), apenas push que modifica seu próprio arquivo. Evitar alterar arquivo sem intenção de consulta. Próximo passo: qualificar candidatos existentes e cruzar catálogo, preservar dados como contexto até resolver significado do total e permissão do fornecedor; não integrar automaticamente nem rebaixar reserva. Sem alteração do ledger ou promoção. Itália e demais bases novas ainda não cobertas. B3/B4 comerciais continuam parciais.
