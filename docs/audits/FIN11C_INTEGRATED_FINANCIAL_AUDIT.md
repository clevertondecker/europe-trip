# FIN11C — Auditoria financeira integrada

## Escopo e estado inicial — 13/12/2026
Mantenedor pediu iniciar C antes de A. Main 9166843ce13235b25e5f427262b58374104d2920 inclui FIN11B #460 (35caf19), UX140 e UX141 #462. Revisado delta UX141: alteração em apresentação e texto de ação do dashboard, sem mudança demonstrada no cálculo. FIN11A #459 ainda em draft, HEAD db62916, somente proposta; não incorporada, encerrada ou cancelada. Auditoria do estado atual, não encerramento integral FIN11. Não presumir que A trouxe preços. Não alterar roteiro privado, produtor ou catálogo. 

## Baseline observado
CI FIN11B 49135747717, HEAD 3cccdf5, 2759 testes e QA visual aprovados. Colmar, 15 dias Itália, grupo Interlaken (2 noites) + Lauterbrunnen/Wengen, EUR6,30/CHF7,10. Cenários sintéticos.
| Total | Noites França | Subtotal 20 férias | Recomendação 20 | Subtotal 30 férias | Recomendação 30 | Caução conhecida |
|---:|---:|---:|---:|---:|---:|---:|
|45|29|83.296,74|83.722,74|85.846,84|86.272,84|Desconhecida|
|50|34|100.957,46|106.521,49|103.507,58|109.071,61|11.970,00|
|55|39|102.683,34|108.532,94|105.233,45|111.083,05|11.970,00|
|60|44|104.544,43|111.353,28|107.094,55|113.903,40|11.970,00|
|65|49|106.068,04|115.628,92|108.618,22|118.179,10|11.970,00|

Recomendação antes da caução. 30 férias: caixa com caução conhecida 121.041,61 /123.053,05 /125.873,40 /130.149,10 para 50/55/60/65; 45 desconhecido. Todos 50–65 excedem R$100 mil de recomendação nesse cenário; 45 abaixo de R$90 mil aritmeticamente, mas aluguel histórico parcial R$5.468,50, taxas e caução desconhecidas. Nenhuma duração demonstra viabilidade integral de R$80/90/100 mil. Salto 45→50 vem de mudança de cobertura, não economia real. Diferença 50→65 com 30 férias = R$5.110,64 subtotal, R$9.107,49 recomendação; mesmo imóvel, dois períodos mensais hipotéticos, não cotação. Férias 20 vs 30 mudam consumo, não hospedagem.

## Lacunas
- Moradia: fallback histórico 45 dias; 50–65 aluguel individual de dois períodos arredondados; taxas/contas estimadas. Airbnb 5 cidades, 0 totais integrais qualificados. Não usar preço mensal como total. Caução separada.
- Itália: Roma tabela 2027, Maiori 2026, Nápoles condições parciais; preservar conforto e contingência. 
- Aéreo R$16.920 e seguro/taxas R$2.200 são provisões, sem cotação integral aplicável. 
- Turismo: grupo CHF420 hotel indicativo + CHF95,20 quatro trechos publicados, R$3.657,92 conhecidos; sentidos Colmar↔Interlaken pendentes. Ingressos/última milha conforme seleção. FIN11A não executada. Não inferir economia por agrupamento.
- Residual zero de passeios não comprova cobertura; stress controlado reduz provisão abaixo de custos conhecidos, sem inventar tarifa, para testar aviso vigente.

## Replay instrumental
`python -m unittest tests.test_fin11c_integrated_audit -v`
Dez cenários Colmar 45/50/55/60/65 × 20/30 férias, comparação duração vs produtor direto; cinco bases com cesta comum Obernai/Basel/Interlaken sem grupo, 65 dias/30 férias. Coortes diferentes, não comparar diretamente. Logs FIN11C_REPLAY incluem ledger, origens, envelope, subtotais por grupo/destino, pendências, FX, caixa e headroom aritmético 80/90/100 mil. Não classificar cidades por subtotal parcial. FIN11C_ZERO_RESIDUAL demonstra risco residual. Testes existentes FIN10B já cobrem paridade simulação/atual e estratégias; FIN09D cobre precedência e reserva; rodar CI integral e QA UX140/141 pertinentes. Resultados do HEAD inicial observados abaixo; validação do HEAD corrigido ainda pendente. Sem merge automático; conclusão integral depende de FIN11A ou dispensa explícita e lacunas materiais documentadas.

## Resultados observados — HEAD 8ff72d8

[CI 49137204540](https://github.com/clevertondecker/europe-trip/actions/runs/49137204540) e [QA 49137204525](https://github.com/clevertondecker/europe-trip/actions/runs/49137204525) concluídos com sucesso. Os 15 registros FIN11C_REPLAY e o FIN11C_ZERO_RESIDUAL foram extraídos do job 151153613944. Valores abaixo em BRL, não são replays do HEAD corrigido. As dez durações reproduzem os subtotais e recomendações FIN11B da tabela anterior, sem delta observado nesses campos; FIN11A continua ausente.

### Cesta comum: 65 dias, 30 férias, 15 Itália

| Base | Ledger | Econômico | Provável | Recomendação antes da caução | Caução conhecida | Caixa conhecido | Trechos com preço / 6 | Passeios precificados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sélestat | 103457,34 | 90585,63 | 95073,06 | 108834,66 | 1890,00 | 110724,66 | 0/6 | 0,00 |
| Colmar | 104960,30 | 87055,08 | 96122,42 | 116558,25 | 11970,00 | 128528,25 | 2/6 | 453,60 |
| Metz | 99467,20 | 82834,33 | 91082,92 | 112338,75 | 6300,00 | 118638,75 | 0/6 | 0,00 |
| Strasbourg | 104733,06 | 85652,64 | 95907,78 | 116722,68 | 7497,00 | 124219,68 | 3/6 | 441,00 |
| Mulhouse | 109449,39 | 91408,47 | 100964,31 | 118230,92 | 3150,00 | 121380,92 | 2/6 | 100,80 |

A cesta contém Obernai, Basel e Interlaken, sem grupo; apenas a atração Basel Münster selecionada, ingresso documentado com preço zero. As outras duas cidades ainda têm atividades a definir. O denominador seis conta somente ida e retorno interurbanos para três destinos, não ingressos, hotel ou última milha. Nenhuma cobertura integral; zero nos passeios não significa viagem gratuita. Não ordenar cidades pelo total parcial nem atribuir diferença de recomendação exclusivamente à moradia. Nenhuma recomendação desta coorte fica abaixo de R$100 mil. Moradia (aluguel + taxas + contas contabilizadas): Sélestat 21981,96; Colmar 22946,93; Metz 17811,99; Strasbourg 21985,74; Mulhouse 26553,24. São valores de planejamento, não cotações completas equivalentes. Ausência de linha de contas por não aplicabilidade não é confirmação de preço integral.

### Duração — Colmar com grupo Alpes, 30 férias

| Dias | Econômico | Provável | Recomendação | Caixa com caução conhecida |
|---:|---:|---:|---:|---:|
|45|70837,59|74545,89|86272,84|Desconhecido|
|50|83238,39|92206,63|109071,61|121041,61|
|55|84789,19|93932,50|111083,05|123053,05|
|60|86475,34|95793,60|113903,40|125873,40|
|65|87823,93|97317,27|118179,10|130149,10|

A redução de 65 para 50 dias reduz a recomendação em R$9.107,49 nesta hipótese; 45 dias tem fallback de aluguel não comparável. O provável não inclui todas as despesas desconhecidas. Não confundir duração total com dias na França. Para preservar conforto italiano, investigar primeiro hospedagem francesa e seleção/agrupamento de passeios internacionais, sem presumir economia nos trechos sem preço. O replay com grupo tem R$4.111,52 em passeios contabilizados (R$453,60 Basel e R$3.657,92 grupo Alpes); ida/retorno Colmar–Interlaken permanecem pendentes. Stress controlado: provisão R$2.055,76, despesas conhecidas R$4.111,52, complemento zero e aviso de lacunas preservado. Não há cobertura integral implícita.

### Correções do review estático

- Cesta comparável: validar cinco bases, destinos e IDs de atrações; registrar cada direção e ingresso, distinguir ausência de preço, não aplicabilidade e gratuidade documentada; manter atividades não selecionadas e complementos sem quantidade à parte.
- Paridade: comparar linhas e detalhes do produtor direto e da comparação de duração, reforçar teste existente de Simulações por valor de cada rubrica e escopo de passeios; rótulos de apresentação podem divergir.
- Evidência: registrar linhas e referências existentes completas, preservando quantidade, unidade, fonte e validade quando presentes. Não inventar metadados ausentes.
- Remover obrigação genérica de complete=False do bridge; conservar no teste específico de lacunas. Hoje o produtor retorna False por contrato.

Validação dos ajustes e consolidação com FIN11A continuam pendentes. Não aprovar merge apenas pelo sucesso do HEAD anterior.


## Ampliação aprovada pelo mantenedor — elegibilidade para planejamento

Não exigir dois escritórios: uma mesa/bancada confortável para duas pessoas simultaneamente é suficiente; duas estações independentes são opcionais. Espaço/ergonomia e velocidade não confirmados são pendências de contratação, não veto automático ao preço. Inadequação comprovada, estúdio sem quarto separado, unidade compartilhada ou falta de banheiro/cozinha privativos exigidos excluem a referência. Manter validação de datas, identidade, moeda, casal e decomposição reconciliada.

Reutilizar DATA26A candidates com observações de preço mensal datadas, sem promover a quotes, disponibilidade ou condições confirmadas. FIN02 e referências mais fortes conservam precedência; somente na ausência de referência mais forte e sem empate de candidatos, o produtor de estadia pode considerar um único preço mensal exibido para janela exata de até um período mensal (máximo 30 noites), como proxy parcial, não total da estadia. Taxas exibidas já incluídas; outras taxas/contas e caução continuam desconhecidas. Preço BRL não reconvertido. Sem multiplicação ou prorrata para períodos maiores sem regra demonstrada. Sem nova faixa arbitrária; envelope sinaliza a limitação.

Observações reutilizadas: Colmar 29 noites R$9.882,35; Sélestat 29 noites R$9.810,26; Strasbourg 29 noites R$13.072,17. Colmar 34 noites R$10.360,03 permanece contextual; outros valores rejeitados na FIN11B continuam rejeitados. Para Colmar 29 noites, a alteração esperada isolada da rubrica histórica R$5.468,50 é +R$4.413,85 antes de eventuais efeitos de conciliação; confirmar nos replays. Não comparar orçamento total de 29/34 noites como custo marginal do mesmo imóvel. Nenhuma mudança de preço confirmada para 34–49 noites, nem para Itália. Próxima validação: CI integral, replays comparáveis antes/depois e revisão formal; FIN11A ainda pendente.


## Revisão complementar dos critérios — baseline observado cf366bc (13/12/2026)

CI [49140223833](https://github.com/clevertondecker/europe-trip/actions/runs/49140223833), quatro shards concluídos com sucesso (696 + 698 + 725 + 652 = 2771 testes executados); [QA 49140223838](https://github.com/clevertondecker/europe-trip/actions/runs/49140223838) success. Replays FIN11C_REPLAY e FIN11C_HOUSING_DELTA observados no shard 3 (job 151163299450, 725 testes). Não são resultados de commits posteriores.

### Inventário antes de nova pesquisa
| Base | Candidatos DATA26A | Ofertas mensais | Observações datadas preliminares | Cotações integrais | Tarifas sazonais | Alternativas FIN08 |
|---|---:|---:|---:|---:|---:|---:|
| Colmar |8|4|2|0|1|2|
| Sélestat |13|2|1|0|1|2|
| Strasbourg |6|12|1|0|0|2|
| Metz |7|4|0|0|0|2|
| Mulhouse |5|7|0|0|0|1|
Contagens de registros, não de imóveis exclusivos; categorias podem se sobrepor. Nenhuma cidade/janela tem duas observações datadas compatíveis. FIN08 já considera tarifas sazonais e alternativas documentais; não promover histórico/estúdios/condições conflitantes. Requisito de trabalho remoto é adequação para duas pessoas, inclusive mesa compartilhada; dois escritórios, Ethernet, lavadora, metragem, varanda, isolamento e estação são diferenciais, não gates. Internet anunciada não verificada/unknown é pendência; indisponibilidade comprovada de internet ou espaço inadequado exclui. Confirmar disponibilidade, ergonomia, condições, integral, taxas e caução antes de contratar.

### Pesquisa focal complementar (não vinculante)
- Sessão pública Airbnb 4e16b142-d3db-4aef-98cb-5ffaab7734b0, imóvel 969487796081367564, casal, 23/09–27/10/2027: popover reproduz BRL 20.055,72 −9.927,75 −313,96 +546,02 = 10.360,03, literalmente "Total mensal". Sem limpeza/serviço discriminados, diária ou parcelas. Reconfirma observação existente, não nova amostra nem total integral. Tentativa 49 noites retornou 11/11–30/12, janela errada; descartar inclusive a alegação de indisponibilidade. Abertura direta das URLs de 34 e 49 noites não retornou página utilizável na busca web. Nenhuma reserva, contato ou login.
- Airbnb https://www.airbnb.com/help/article/245 confirma primeiro pagamento e parcelas mensais nas estadias >=28 noites; https://www.airbnb.com/help/article/125 distingue taxas de serviço e outros componentes; https://www.airbnb.com/help/article/2858 descreve pagamentos recorrentes. Nenhuma fonte prova pró-rata do valor exibido nem total para o imóvel/datas. Não aplicar descontos novamente.
- PAP Metz https://www.papvacances.fr/annonce/location-appartement-metz-57000-r209408212 reproduz EUR790/semana e contradição EUR120/125 por noite, caução EUR500, tributo EUR2/adulto/noite; já FIN08, não promover. Colmar Haut Schwendi https://www.gitescolmar.com/fran%C3%A7ais/g%C3%AEte-haut-schwendi-1/ reproduz EUR600/semana, EUR95/noite setembro–novembro, sem ano/estadia longa confirmados: alias do FIN08, não contar de novo. https://www.papvacances.fr/annonce/location-appartement-mundolsheim-r206600145 fica fora de Strasbourg; descrição EUR350/semana e EUR800/mês conflita com tabela EUR400/semana e limpeza EUR40/45, não admitir na base. Metz https://locamoi.fr/listings/triplex-meuble-au-coeur-de-metz-c3f447 declara EUR795/mês para longa duração e ideal para uma pessoa, contas à parte; não equivalente a casal. Colmar https://www.leboncoin.fr/ad/locations/3319112908 disponibilidade anunciada apenas janeiro–março/abril 2027; fora da janela. Abritel https://www.abritel.fr/tgp/lodging/theme/longstay/6644/colmar?equalTargetTab=tab-1 exibe vitrine de 28 noites, sem janela e escopo comprovados. Busca complementar não produziu nova observação admissível; preservar contexto, não ampliar buscas idênticas. Sélestat, Strasbourg e Mulhouse conservam fontes FIN08/FIN11B; nenhum novo total longo verificável obtido.
- Sem condições comerciais para 34/49 noites, manter preço mensal como contextual. Tarifas de 34–49 noites já selecionadas pelo produtor anterior continuam hipóteses e não ofertas integrais; especialmente Colmar dois períodos mensais arredondados. Não afirmar economia real entre 29 e 34 noites. Sem novo catálogo ou nova faixa sintética.

### Replays observados — Colmar com Alpes, mesmas entradas
Casal, 15 Itália, 4 dias instalação dentro das férias, EUR6,30/CHF7,10, check-in 23/09/2027. Valores BRL, caução fora da despesa.
| Total dias | Noites França | Aluguel anterior | Aluguel novo | Taxas | Contas | Crédito de taxas | Moradia bruta nova |
|---:|---:|---:|---:|---:|---:|---:|---:|
|45|29|5468,50|9363,18|519,17|?|−519,17|9882,35 parcial|
|50|34|14868,00|14868,00|6799,59|628,68|−792,54|22296,27|
|55|39|14868,00|14868,00|6916,14|729,04|−909,09|22513,18|
|60|44|14868,00|14868,00|7032,69|829,33|−1000,00|22730,02|
|65|49|14868,00|14868,00|7149,24|929,69|−1000,00|22946,93|
45 dias: mudança líquida do ledger +3894,68; recomendação +4413,85 (crédito histórico protegido no cenário conservador). Não é aumento de preço de mercado; substitui histórico. Outras durações não mudaram. Contas, demais encargos e caução de 45 continuam desconhecidos. Passeios do grupo Alpes e demais despesas pendentes preservados, inclusive ida/volta Colmar–Interlaken; seguro, voos, alimentação etc permanecem conforme auditoria anterior.
| Dias | Férias | Subtotal | Provável | Conservador | Recomendação antes da caução | Caução | Caixa conhecido |
|---:|---:|---:|---:|---:|---:|---:|---:|
|45|30|89741,52|78440,57|82000,24|90686,69|?|?|
|50|30|103507,58|92206,63|100385,16|109071,61|11970,00|121041,61|
|55|30|105233,45|93932,50|102396,60|111083,05|11970,00|123053,05|
|60|30|107094,55|95793,60|105216,95|113903,40|11970,00|125873,40|
|65|30|108618,22|97317,27|109492,65|118179,10|11970,00|130149,10|
|45|20|87191,42|75890,47|79450,14|88136,59|?|?|
|50|20|100957,46|89656,51|97835,04|106521,49|11970,00|118491,49|
|55|20|102683,34|91382,39|99846,49|108532,94|11970,00|120502,94|
|60|20|104544,43|93243,48|102666,83|111353,28|11970,00|123323,28|
|65|20|106068,04|94767,09|106942,47|115628,92|11970,00|127598,92|
65→50: recomendação −9107,49 com mesmas hipóteses mensais (não economia contratual confirmada); 65→45: −27492,41 no modelo, mas muda a evidência e a cobertura; não tratar como economia real. 50→45: −18384,92 recomendação, diferença dominada por escopos/hipóteses de moradia. A alteração de 30 para 20 férias muda consumo, não moradia. 45 dias principal supera R$90 mil na recomendação, ainda incompleta; nenhuma caução estimada por ausência de fonte.

### Cinco bases, 29 noites, 30 férias, cesta comum sem grupo
| Base | Aluguel anterior | Aluguel atual | Delta subtotal | Recomendação anterior | Recomendação atual | Caução |
|---|---:|---:|---:|---:|---:|---:|
| Sélestat |11875,50|11875,50|0|91990,88|91990,88|1890,00|
| Colmar |5468,50|9363,18|3894,68|83485,32|87899,17|?|
| Metz |5468,50|5468,50|0|83541,07|83541,07|?|
| Strasbourg |5468,50|12370,05|6901,55|83981,13|91584,80|?|
| Mulhouse |5468,50|5468,50|0|84325,58|84325,58|?|
Sélestat mantém tarifa sazonal FIN08 (precedência mais forte); Colmar e Strasbourg usam preços parciais; Metz/Mulhouse continuam históricos. Strasbourg imposto 702,12 separado e conciliado, recomendação +7603,67. CI confirmou delta isolado, paridade dos valores e envelope com Simulações e não adoção da observação em Cotações. Não ranquear a cesta parcial. Cesta comum 65 dias permanece a tabela do HEAD inicial, com mesmos resultados observados. Não houve alteração do roteiro privado.

### Ajuste de múltiplas observações
Reutilizar seleção mediana FIN08 (mesmos contribuintes centrais) para grupo estritamente comparável de preços mensais exibidos, mesma base/janela/casal, plataforma e moeda nativa, mesma unidade e decomposição de escopo; deduplicar identidade conhecida, conflito do mesmo imóvel bloqueia combinação. Não agrupar plataformas/identidades não demonstradas ou moedas diferentes. Mediana do bruto seleciona os componentes de aluguel e impostos emparelhados (dois centrais ponderados se par); cada parcela em BRL arredondada no ledger canônico, diferença de centavos em média ponderada não é mudança de preço. Faixa observada min–max apenas para duas ou mais observações únicas, não faixa integral/conservadora: demais encargos não quantificados, não alimentar banda FIN09D artificialmente. Uma observação mantém estado parcial e sem dispersão. Nenhuma amostra real hoje aciona a nova mediana; testes sintéticos cobrem cenários. Precedência integral/FIN08, manual/adotado, 29/30/34 noites, BRL/EUR/CHF e caução nula/zero testados. Sem alteração de FIN11A, FIN10C ou UX142. CI do novo HEAD ainda precisa ser confirmada; sem merge automático.

### Complemento de fontes com condições de longa permanência
- Metz — Edgarez-vous, https://www.gites-professionnels.com/hebergement/edgarez-vous-a-metz/ (L25–35): unidade de 42 m², entrada exclusiva, quarto para dois, cozinha, banheiro, Wi-Fi e lavadora; EUR300/semana, EUR500/duas semanas, EUR650/três semanas, EUR800/mês, contas anunciadas incluídas, caução EUR400 e tributo EUR1,21/pessoa/dia. A página apresenta preços indicativos sem ano nem regra de período superior ao mês; site do operador https://edgarez-vous.blogspot.com/ confirma imóvel e estadia longa, mas subpágina tarifária não abriu. Conservar como evidência contextual, não aplicar tarifa histórica ao outono de 2027 nem inferir 34/49 noites. Preço de um mês equivale a R$5.040 antes de tributo, sem representar cotação ou garantia.
- Strasbourg — Gîte Cathédrale Waldner de Freundstein, https://www.visitstrasbourg.fr/fiche-sit/F223009036_au-gite-de-l-ancien-hotel-waldner-de-freundstein-strasbourg/ (L216–226): EUR53/noite para >=30 noites, limpeza EUR83, enxoval EUR36, estacionamento facultativo EUR19/noite. A ficha do mesmo imóvel https://www.clevacances.com/fr/hebergement/6191-au-gite-cathedrale-waldner-de-freundstein (L184–215, L235–269, L674–678) confirma 40 m², quarto, cozinha, banheiro, Wi-Fi, mesa de jantar e posto anunciado, caução EUR450, tributo EUR1,86/pessoa/noite, mas declara preços 2026 e EUR1615/mês (aprox. EUR54/noite). Duas páginas são uma identidade; não contar duas amostras. Sob condição explícita de que tarifa EUR53 se mantivesse em 2027 e fosse aplicada a todas as noites, aluguel 34/49 noites = EUR1802/2597 (R$11.352,60/16.361,10), excluindo tributo/limpeza/enxoval; não inserir no ledger ou declarar faixa de mercado enquanto vigência e regra contraditória não resolvidas. URLs datadas 23/09–27/10 e 23/09–11/11 não abriram.
- Mulhouse — L'Heure Bleue https://heurebleue-alsace.fr/heure-bleue/ (L137–173) anuncia EUR2600/mês, mas imóvel premium 150 m², semana de referência para 7 pessoas, não comparável ao padrão mínimo do casal e sem ano/regra de cobrança. Booking Au Petit Colombage https://www.booking.com/hotel/fr/au-petit-colombage.fr.html anuncia unidade de 50 m², quarto/cozinha/banheiro privativos, mas página da janela 49 noites devolveu bloqueio JavaScript; preço de vitrine não tem duração comprovada. Não tratar como inexistência de oferta.
- Essas duas referências de longa permanência (Metz/Strasbourg) são pistas úteis, preservadas nesta auditoria; não há evidência suficiente para uma substituição automática datada. Não repetir buscas sem mudança de fonte ou método. No fallback, manter a referência mensal contextual com datas/limitação na justificativa se a cobrança integral ou agrupamento compatível não estiver demonstrado.
