# FIN15B — consolidação de evidência datada e sensibilidade (rodada 26)
2026-12-15. Fonte: catálogos DATA26A e ITA03 do HEAD 3a22d1f9071b90eabcc3ff99067a354b2bac0ffa, comparação incremental com e1dc955. Sem novas consultas SerpApi, nenhum contato/reserva ou gasto. FX de planejamento R$6,30/€. Não são estimativas finais de mercado nem adoção; min/mediana/max descritivos de amostra curada do Booking. A matriz refere-se ao preço + encargos agregados publicados, não todos os custos contratuais comprovados. Todas as cauções desconhecidas, não zero; não há checkout verificado, internet operacional ou ergonomia confirmada. Não adicionar tributo sobre encargos agregados por inferência. Não usar como substituição automática de orçamento. Os resultados são calculados diretamente das observações canônicas (n por identidade e janela, não por cartão). Todas são do mesmo canal; dependência entre operadores não descartada. 
## França — 25 janelas comparáveis
| Base | Noites | n | Menor EUR | Mediana EUR | Maior EUR | Menor BRL | Mediana BRL | Maior BRL | LOO máximo | Δ mediana desde lote 23 | <= teto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|colmar|29|4|2192.16|2301.08|2636.91|13810.61|14496.80|16612.53|1.0%|1.0%|0|
|colmar|34|6|2566.85|2695.09|3232.43|16171.16|16979.04|20364.31|0.6%|0.6%|0|
|colmar|39|6|3002.97|3092.12|3712.46|18918.71|19480.32|23388.50|0.3%|0.3%|0|
|colmar|44|6|3398.88|3487.42|4129.18|21412.94|21970.75|26013.83|0.0%|0.0%|0|
|colmar|49|5|3776.48|3858.00|4545.91|23791.82|24305.40|28639.23|0.8%|0.0%|0|
|selestat|29|3|1488.44|1638.62|2409.75|9377.17|10323.31|15181.43|23.5%|0.0%|0|
|selestat|34|6|1733.66|3178.64|3677.10|10922.06|20025.43|23165.73|10.3%|66.1%|0|
|selestat|39|6|1978.87|3649.53|4212.60|12466.88|22992.04|26539.38|10.2%|66.7%|0|
|selestat|44|6|2234.43|4105.98|4703.47|14076.91|25867.67|29631.86|11.1%|66.5%|0|
|selestat|49|6|2472.95|4502.18|5194.35|15579.59|28363.70|32724.41|11.2%|64.2%|0|
|mulhouse|29|3|1132.69|1428.10|1587.55|7135.95|8997.03|10001.56|10.3%|0.0%|1|
|mulhouse|34|3|1330.70|1674.33|1881.53|8383.41|10548.28|11853.64|10.3%|0.0%|1|
|mulhouse|39|3|1528.72|1908.06|2181.29|9630.94|12020.78|13742.13|9.9%|0.0%|1|
|mulhouse|44|3|1726.73|2220.43|2466.05|10878.40|13988.71|15536.12|11.1%|0.0%|1|
|mulhouse|49|3|1924.75|2532.81|2734.69|12125.93|15956.70|17228.55|12.0%|0.0%|1|
|metz|29|3|1364.16|1924.44|2121.49|8594.21|12123.97|13365.39|14.6%|0.0%|0|
|metz|34|3|1599.36|2256.24|2482.94|10075.97|14214.31|15642.52|14.6%|0.0%|0|
|metz|39|3|1834.56|2588.04|2844.41|11557.73|16304.65|17919.78|14.6%|0.0%|0|
|metz|44|3|2069.76|2919.84|3205.87|13039.49|18394.99|20196.98|14.6%|0.0%|0|
|metz|49|3|2304.96|3251.64|3567.33|14521.25|20485.33|22474.18|14.6%|0.0%|0|
|strasbourg|29|3|2230.25|2275.97|2286.56|14050.58|14338.61|14405.33|1.0%|0.0%|0|
|strasbourg|34|3|2603.50|2656.61|2664.93|16402.05|16736.64|16789.06|1.0%|0.0%|0|
|strasbourg|39|3|2976.75|3026.65|3053.89|18753.52|19067.90|19239.51|0.8%|0.0%|0|
|strasbourg|44|3|3350.00|3393.12|3442.85|21105.00|21376.66|21689.96|0.7%|0.0%|0|
|strasbourg|49|3|3723.25|3759.59|3831.81|23456.48|23685.42|24140.40|1.0%|0.0%|0|

LOO = maior variação absoluta relativa da mediana ao remover uma identidade. Δ desde lote 23 usa mesma janela, mesmas propriedades antigas mais as novas (três→até seis). Teto EUR1400/30 noites apenas comparativo, não critério de elegibilidade. Medianas podem ter meio centavo; apresentação arredondada a centavos, FX aplicado ao valor não arredondado. Sélestat 29 noites LOO >15%; crescimento de mediana entre lotes acima de 10% em várias janelas, não estabilidade comercial. Colmar tem relativa estabilidade local mas preços seletivos altos; ausência de alternativas baratas nesta amostra não equivale a ausência no mercado. Mulhouse possui uma identidade abaixo do teto nas cinco janelas; Metz ligeiramente acima. Não declarar cinco imóveis como gate suficiente. Nenhuma das 21 identidades constitui cotação integral qualificada.
### Componentes por imóvel (hospedagem + encargos publicados, EUR)
- colmar 29n: colmar:booking-7307049 1902.00+290.16=2192.16; colmar:booking-10438761 2171.62+107.30=2278.92; colmar:booking-3060386 2158.00+165.24=2323.24; colmar:booking-13868175 2303.84+333.07=2636.91.
- colmar 34n: colmar:booking-7307049 2226.41+340.44=2566.85; colmar:booking-1418103 2410.25+233.43=2643.68; colmar:booking-10438761 2552.64+125.80=2678.44; colmar:booking-3060386 2518.00+193.73=2711.73; colmar:booking-13868175 2693.29+390.49=3083.78; colmar:booking-15378575 3066.00+166.43=3232.43.
- colmar 39n: colmar:booking-7307049 2604.00+398.97=3002.97; colmar:booking-1418103 2753.53+267.75=3021.28; colmar:booking-10438761 2939.71+144.30=3084.01; colmar:booking-3060386 2878.00+222.22=3100.22; colmar:booking-13868175 3082.75+447.92=3530.67; colmar:booking-15378575 3521.00+191.46=3712.46.
- colmar 44n: colmar:booking-1418103 3096.80+302.08=3398.88; colmar:booking-7307049 2970.95+455.85=3426.80; colmar:booking-10438761 3323.33+162.80=3486.13; colmar:booking-3060386 3238.00+250.71=3488.71; colmar:booking-13868175 3472.20+505.34=3977.54; colmar:booking-15378575 3916.00+213.18=4129.18.
- colmar 49n: colmar:booking-1418103 3440.07+336.41=3776.48; colmar:booking-7307049 3290.05+505.31=3795.36; colmar:booking-10438761 3676.70+181.30=3858.00; colmar:booking-3060386 3598.00+279.20=3877.20; colmar:booking-15378575 4311.00+234.91=4545.91.
- selestat 29n: selestat:booking-15250321 1295.40+193.04=1488.44; selestat:booking-14003515 1424.09+214.53=1638.62; selestat:booking-8897313 2086.36+323.39=2409.75.
- selestat 34n: selestat:booking-15250321 1507.71+225.95=1733.66; selestat:booking-14003515 1662.73+251.52=1914.25; selestat:booking-8897313 2469.64+382.79=2852.43; selestat:booking-7902587 3325.00+179.85=3504.85; selestat:booking-13299358 3060.00+474.30=3534.30; selestat:booking-12407754 3183.64+493.46=3677.10.
- selestat 39n: selestat:booking-15250321 1720.02+258.85=1978.87; selestat:booking-14003515 1901.36+288.51=2189.87; selestat:booking-8897313 2837.45+439.81=3277.26; selestat:booking-7902587 3815.00+206.80=4021.80; selestat:booking-13299358 3510.00+544.05=4054.05; selestat:booking-12407754 3647.27+565.33=4212.60.
- selestat 44n: selestat:booking-15250321 1941.28+293.15=2234.43; selestat:booking-14003515 2140.00+325.50=2465.50; selestat:booking-8897313 3162.00+490.11=3652.11; selestat:booking-7902587 4325.00+234.85=4559.85; selestat:booking-13299358 3960.00+613.80=4573.80; selestat:booking-12407754 4072.27+631.20=4703.47.
- selestat 49n: selestat:booking-15250321 2147.79+325.16=2472.95; selestat:booking-14003515 2378.64+362.49=2741.13; selestat:booking-8897313 3462.59+536.70=3999.29; selestat:booking-7902587 4747.00+258.06=5005.06; selestat:booking-13299358 4410.00+683.55=5093.55; selestat:booking-12407754 4497.27+697.08=5194.35.
- mulhouse 29n: mulhouse:booking-11053089 990.11+142.58=1132.69; mulhouse:booking-13772345 1236.45+191.65=1428.10; mulhouse:booking-15796163 1380.54+207.01=1587.55.
- mulhouse 34n: mulhouse:booking-11053089 1163.20+167.50=1330.70; mulhouse:booking-13772345 1449.64+224.69=1674.33; mulhouse:booking-15796163 1635.07+246.46=1881.53.
- mulhouse 39n: mulhouse:booking-11053089 1336.29+192.43=1528.72; mulhouse:booking-13772345 1652.00+256.06=1908.06; mulhouse:booking-15796163 1894.60+286.69=2181.29.
- mulhouse 44n: mulhouse:booking-11053089 1509.38+217.35=1726.73; mulhouse:booking-13772345 1922.45+297.98=2220.43; mulhouse:booking-15796163 2141.15+324.90=2466.05.
- mulhouse 49n: mulhouse:booking-11053089 1682.47+242.28=1924.75; mulhouse:booking-13772345 2192.91+339.90=2532.81; mulhouse:booking-15796163 2373.74+360.95=2734.69.
- metz 29n: metz:booking-7724482 1181.09+183.07=1364.16; metz:booking-12931385 1666.18+258.26=1924.44; metz:booking-12136227 1840.14+281.35=2121.49.
- metz 34n: metz:booking-7724482 1384.73+214.63=1599.36; metz:booking-12931385 1953.45+302.79=2256.24; metz:booking-12136227 2153.09+329.85=2482.94.
- metz 39n: metz:booking-7724482 1588.36+246.20=1834.56; metz:booking-12931385 2240.73+347.31=2588.04; metz:booking-12136227 2466.05+378.36=2844.41.
- metz 44n: metz:booking-7724482 1792.00+277.76=2069.76; metz:booking-12931385 2528.00+391.84=2919.84; metz:booking-12136227 2779.00+426.87=3205.87.
- metz 49n: metz:booking-7724482 1995.64+309.32=2304.96; metz:booking-12931385 2815.27+436.37=3251.64; metz:booking-12136227 3091.95+475.38=3567.33.
- strasbourg 29n: strasbourg:booking-2977100 2166.45+63.80=2230.25; strasbourg:booking-11393889 1992.00+283.97=2275.97; strasbourg:booking-11014895 2207.04+79.52=2286.56.
- strasbourg 34n: strasbourg:booking-2977100 2528.70+74.80=2603.50; strasbourg:booking-11014895 2563.87+92.74=2656.61; strasbourg:booking-11393889 2332.00+332.93=2664.93.
- strasbourg 39n: strasbourg:booking-2977100 2890.95+85.80=2976.75; strasbourg:booking-11014895 2920.70+105.95=3026.65; strasbourg:booking-11393889 2672.00+381.89=3053.89.
- strasbourg 44n: strasbourg:booking-2977100 3253.20+96.80=3350.00; strasbourg:booking-11014895 3274.08+119.04=3393.12; strasbourg:booking-11393889 3012.00+430.85=3442.85.
- strasbourg 49n: strasbourg:booking-2977100 3615.45+107.80=3723.25; strasbourg:booking-11014895 3627.46+132.13=3759.59; strasbourg:booking-11393889 3352.00+479.81=3831.81.

## Itália — contextos de 5/8/1 noites
| Cidade/categoria | n | Banheiro anunciado | Menor EUR | Mediana EUR | Maior EUR |
|---|---:|---:|---:|---:|---:|
|maiori/B&B|3|1|769.20|841.60|1171.16|
|maiori/guesthouse|2|1|1112.00|1137.22|1162.43|
|maiori/hotel|3|2|1089.51|1488.00|1573.84|
|naples/B&B|3|1|96.48|102.80|125.75|
|naples/guesthouse|2|1|101.00|104.21|107.41|
|rome/B&B|4|2|842.87|869.40|1326.53|
|rome/guesthouse|4|4|735.98|1047.94|1372.57|

21 identidades, categorias não fundidas. Banheiro anunciado não comprova conforto, café, ar-condicionado, cancelamento, acessibilidade ou encargos integrais. Pensione Reale mantém uma identidade com tarifas sazonais e total contextual distintos. Não somar mínimos de categorias incompatíveis como orçamento de lua de mel; nenhum total integral final confirmado. Minori/Amalfi continuam no catálogo sazonal, sem amostra equivalente datada. 
## Decisão
O conjunto de evidências observadas ampliou substancialmente a transparência da comparação, mas não demonstra a suficiência comercial exigida para mudar a faixa de planejamento oficial. As cinco candidatas menores permanecem exclusivamente no escopo BASE04B, com seis identidades e preço mensal/semana contextual; nenhum total competitivo de 49 noites comprovado. Saldo de API último observado 200/250, não consultado novamente. Revisão técnica: corrigido formatador obrigatório EUR na tela ITA03 (3a22d1f); ampliar gatilhos de QA para alterações na UI e no catálogo italiano/francês. CI e inspeção de capturas do HEAD atualizado pendentes. B3/B4 comercial não atendido; não mergear como entrega integral sem decisão explícita do mantenedor. 
