# FIN15B B3 — rodada 13: Booking, totais datados e franquia real

2026-12-15. Run [49616423291](https://github.com/clevertondecker/europe-trip/actions/runs/49616423291) success; artifact 16915758939 baixado e inspecionado, SHA256 932fa40be3159dc0df672ec4d2e9b442799854c74b228ae35961e4458c947f34. Workflow d1698ee, cinco buscas sem paginação/retry, 25 resultados por cidade. Account API gratuita (https://serpapi.com/account-api) antes/depois: plano EUR/USD zero, 250/mês, 13→14 de uso real, 237→236 disponíveis; cinco requisições de busca, diferença de apenas um crédito contabilizado, causa não demonstrada. 18 tentativas de busca acumuladas no projeto, restam cinco tentativas do teto adicional de 20 acordado. Nunca inferir que buscas futuras serão gratuitas. Secret não publicado. Sem TinyFish.

## Auditoria dos dados e significado
Documentação https://serpapi.com/booking-api : extracted_price é preço da estadia; extracted_taxes_and_fees é valor de tributos/encargos não incluídos no preço. Somamos uma única vez. Todas 125 ofertas têm ambos os campos numéricos e currency EUR; 125 links correspondem às datas, dois adultos e um quarto/unidade; 25 IDs distintos em cada cidade, coordenadas dentro das caixas escolhidas. Não afirmar que todos encargos futuros estão cobertos nem disponibilidade garantida: preço de busca, condições de cancelamento, pagamento e inclusão de café não demonstradas por este payload. Geografia e independência física ainda exigem verificação; IDs de unidades do mesmo operador podem ser correlacionados.

Releitura dos quatro ZIPs anteriores de Airbnb, excluída busca mundial: 216 displays, 190 IDs distintos, 55 observações com extracted_price <=1400. Os 216 possuem linha Au total par mois; soma exata dos componentes coincide em todos, diferença máxima EUR0.00. 210 discriminam Taxes, seis não. Isso valida aritmética mensal e desconto, mas não duração/base de normalização. Não multiplicar por noites/30 e rotular como cotação integral. Fontes https://serpapi.com/airbnb-search-api e https://www.airbnb.com/help/article/245. Nenhum endpoint individual SerpApi Airbnb comprovado nesta revisão. Não contornar bloqueios.

## França, 49 noites de 23/09 a 11/11/2027
| Cidade | n | Menor total | Mediana total (todos os tipos) | Menor equivalente 30 noites |
|---|---:|---:|---:|---:|
| Colmar |25|3468.00|5867.80|2123.27|
| Sélestat |25|2249.49|5558.90|1377.24|

Equivalente 30 noites = total observado ×30/49, somente para comparação de orçamento; não é modalidade contratual nem preço Airbnb. Teto equivalente 49 noites = EUR2286.67. Colmar 0/25; Sélestat 2/25 (um studio com cama de solteiro anunciada, outro 25m²). Não há imóvel com conforto/ergonomia comprovados dentro do teto nesta amostra Booking. Não descartar Airbnb, cidades ou aluguel temporário por isso.

| Oferta | ID Booking | Preço | Encargos | Total | Equivalente 30 noites | Qualificação preliminar |
|---|---|---:|---:|---:|---:|---:|---|
| L'Ours, Colmar |3696967|3109.18|358.82|3468.00|2123.27|inteiro, 1 quarto, 30m²|
| Colmarappart Rue Des Clefs |1418103|3440.07|336.41|3776.48|2312.13|inteiro, 1 quarto, 46m²|
| La Symphonie Colmar |10438761|3676.70|181.30|3858.00|2362.04|inteiro, 1 quarto, 43m²|
| Au Petit Silo, Sélestat |15242620|1954.32|295.17|2249.49|1377.24|25m², possível alias Le Petit Silo Airbnb; não contar como independente até confirmação|
| Studio au rdc cœur de ville 1 |16750249|1951.39|300.14|2251.53|1378.49|studio 25m², twin_bed, não referência central|
| Aux Portes de Brisach |15250321|2147.79|325.16|2472.95|1514.05|55m², quarto, cozinha e sala; promissor acima do teto|
| Le Petit Nid |17091582|2436.00|132.06|2568.06|1572.28|30m², quarto e cozinha|
| Le Douplex - Centre ville |14003515|2378.64|362.49|2741.13|1678.24|60m², quarto, cozinha e sala; promissor acima do teto|

Páginas individuais corroboradas: https://www.booking.com/hotel/fr/au-silo.fr.html (3 Rue Sylo, 25m²; possível alias https://www.airbnb.fr/rooms/1473736547450045959), https://www.booking.com/hotel/fr/le-petit-nid-wifi-netflix.html (30m²), https://www.booking.com/hotel/fr/le-douplex-centre-ville-wifi-netflix-selestat.fr.html (60m², não confundir com duplex do Sylo por nome genérico). Dois postos simultâneos, internet operacional e condições contratuais não confirmados. Oferta de Aux Portes de Brisach qualificada apenas pelo payload. Sélestat apresenta alternativas mais espaçosas acima do limite; não afirmar preço mínimo necessário no mercado.

## Itália — preços de busca por bloco e categoria
Datas públicas: Roma 08–13/09 (5 noites), Maiori 13–21/09 (8), Nápoles 21–22/09 (1), casal, não modificar roteiro. Preço + encargos publicados.
| Cidade | Categoria | n | Mínimo | Mediana | Máximo |
|---|---|---:|---:|---:|---:|
| Roma | Hotel |8|1163.46|1638.56|3015.00|
| Roma | B&B |5|842.87|882.71|1907.45|
| Roma | Guesthouse |9|675.14|1089.50|2447.62|
| Roma | Apartment |2|772.05|986.14|1200.24|
| Roma | Condo hotel |1|1498.49|1498.49|1498.49|
| Maiori | Hotel |6|1089.51|1846.79|3759.37|
| Maiori | B&B |3|769.20|841.60|1171.16|
| Maiori | Guesthouse |3|770.60|1112.00|1162.43|
| Maiori | Apartment |7|1125.22|1643.87|2782.00|
| Maiori | Condo hotel |3|867.52|1251.25|1735.75|
| Maiori | Vacation home |3|1673.38|3932.16|4338.11|
| Nápoles | Hotel |3|134.13|146.52|391.83|
| Nápoles | B&B |10|87.70|125.31|176.04|
| Nápoles | Guesthouse |8|101.00|139.66|306.43|
| Nápoles | Condo hotel |3|121.88|139.39|238.13|
| Nápoles | Vacation home |1|117.00|117.00|117.00|

Referências focalizadas: Roma Risorgimento 55 (8037574, EUR609.71+126.27=735.98, 9.2, quarto duplo privativo), https://www.booking.com/hotel/it/risorgimento-55.html; Grand Tour B&B (11527973, 722.45+133.64=856.09, 8.8, deluxe king); Relais Virgilio (7794891, 853.59+152.78=1006.37, 9.2, duplo banheiro privativo). Maiori Chiaro di Luna (3610545, 809.60+32=841.60, 9.4); Hotel Baia Verde (391955, 939.40+150.11=1089.51, 9.3, 2 estrelas, banheiro e café anunciados https://www.booking.com/hotel/it/pensione-baia-verde.html); Hotel Pensione Reale (405039, 1309.09+178.91=1488.00, 9.4; alias da referência histórica pensione_reale, não somar identidades; orla e café anunciado https://www.booking.com/hotel/it/pensione-reale.html); Terramare (10602345, 1080+32=1112, vista mar anunciada, 9.6). Nápoles VistaViva B&B (3017535, 77.10+19.38=96.48, quarto duplo banheiro privativo); The Five Rooms Napoli (2940953, 82.80+20=102.80, 9.0, estação central); Napoli City Rooms (2238400, 103.50+22.25=125.75, 9.5, estação central). Café servido no estabelecimento não demonstra inclusão na tarifa coletada; não reduzir alimentação. Não misturar categorias como equivalentes.

## Registro compacto de todas as 125 observações
ID Booking:preço+encargos, EUR, mesmas janelas acima. Nomes, links, localização, quartos e notas no artefato referenciado.
Colmar: 15322091:7009.09+1067.81,4305490:3630.18+554.93,3696967:3109.18+358.82,16542464:5233.18+803.39,1342828:5799.2+68.6,6507579:4850.91+588.89,11075630:5110.27+573.73,5944101:7366.36+804.64,2683305:8865+181.3,13078198:5250+804.45,6927533:11855.28+279.3,8611806:4786.36+745.84,1418103:3440.07+336.41,2310815:4415.63+615.47,1830266:4324.04+785.3,17228452:5803.03+315.87,16875591:6781.31+1041.8,8598105:15416.5+279.2,8011978:15989.73+2133.47,9807637:11168.18+1640.73,10438761:3676.7+181.3,11805112:3446.55+413.16,17454554:4909.73+267.07,17679282:6093.39+331.84,7046091:4636.5+251.98.
Sélestat: 7905679:4830.91+744.59,15074563:3180.87+486.84,7905954:4981.82+758.68,7903639:4823.64+735.26,7905940:4850.91+745.59,12948235:6262.95+970.76,16750249:1951.39+300.14,9288825:6078.64+932.11,12407754:4497.27+697.08,8897404:3808.85+209.49,15250321:2147.79+325.16,15242620:1954.32+295.17,8897313:3462.59+536.7,12846725:6614.77+1009.79,7902587:4747+258.06,10587694:4922.27+664.71,11059000:5933.95+693.29,13299358:4410+683.55,7905881:5151.82+776.68,11224419:5483.79+713.86,14003515:2378.64+362.49,14658804:3315+502.2,12027087:6764.2+1035.28,17091582:2436+132.06,13152514:5345.45+828.55.
Roma: 11586622:1297.46+201.03,799362:1675.35+232.1,11966560:2144.52+303.1,2445802:657.13+141.43,2684189:718.37+124.5,318045:2421.28+338.18,173139:742.05+140.66,14742039:928.57+160.93,1434304:554.83+120.31,249308:1369.28+223.84,6083982:712.05+60,12013419:1217.55+171.75,89850:1142.36+184.17,13731887:1183.89+188.68,11527973:722.45+133.64,3877307:1226.27+60,12667:2686.36+328.64,7794891:853.59+152.78,48039:1185.55+178.86,2229132:1451.25+232.75,8037574:609.71+126.27,1252574:2140.76+307.69,2588331:1877.9+254.12,187212:995.28+168.18,12779276:1028.45+171.79.
Maiori: 289272:1372.58+201.26,86901:739.17+128.35,2572510:988.49+136.73,3414296:1611.87+32,563950:672.82+97.78,5217383:745.2+24,86982:3333.08+426.29,1488183:1561.64+32,455574:1085.28+165.97,277562:1536.72+199.03,2887487:3908.16+24,11975651:2504.55+277.45,573078:1027.48+143.68,10323141:1649.38+24,1850109:1715+24,391955:939.4+150.11,4475628:3893.75+444.36,10602345:1080+32,405039:1309.09+178.91,3610545:809.6+32,383687:1854.2+265.54,5344616:1034.94+127.49,251872:3197.59+411.56,12997662:1230.95+147.1,15996949:2336.73+257.67.
Nápoles: 2940953:82.8+20,15282877:204.86+33.27,16865311:86.94+20.45,4045871:104.12+10.42,6801439:121.95+24.25,1879487:115.8+23.59,2238400:103.5+22.25,11246874:71.55+16.15,15731330:81.82+19.18,1565569:86.96+20.45,9703013:225.81+35.55,11799548:207.5+33.55,16924601:121.33+25.19,2334393:112.46+23.22,3017535:77.1+19.38,11294049:101.97+19.91,13606020:137.14+11,11223017:105+12,1923536:108.39+22.78,14460882:115.17+23.52,286120:102.71+22.16,13143501:266.47+39.96,3551915:111.06+23.07,3221804:342.59+49.24,2993564:148.86+27.18.

## Gate
Novas ofertas datadas são melhores evidências de preço que displays mensais, mas não equivalem a condições de reserva verificadas. Não promover diretamente ao catálogo/ledger: confirmar completude dos encargos, modalidade, atributos e aliases, sobretudo café e compatibilidade de categoria italiana. Não contar 125 como imóveis independentes qualificados. Não mudar orçamento, plano ou ranking. Próxima ação focal: qualificação dos melhores totais e avaliação do uso permitido de dados no modelo; manter o saldo de buscas. B3/B4 não encerrados; CI/review final ainda necessários.
