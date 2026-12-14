# FIN14 — Pesquisa incremental: lote inicial de Colmar e entorno

Consulta 13/12/2026; baseline FIN13 5bb9202. Janela pública 23/09–11/11/2027, 49 noites, 2 adultos. Sem alteração do roteiro privado. Fonte Airbnb consultada em navegador interativo público com filtro de imóvel inteiro; execução https://agent.tinyfish.ai/runs/c695c630-c77b-4d72-84fa-036a83a196af. Datas e EUR confirmados nas páginas. Todos os valores abaixo são displays mensais, não totais da estadia. Nenhum valor de limpeza, serviço, tributo ou caução foi discriminado; não inventar decomposição ou extrapolar 49 noites.

| Município real | ID Airbnb e fonte | Mensal exibido EUR | Mensal anterior exibido EUR | Unidade e acesso | Estado |
|---|---|---:|---:|---|---|
| Turckheim | [48866429](https://www.airbnb.fr/rooms/48866429?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 1124 | 2223 | Gîte Coup de Cœur, apt inteiro, 1 quarto, banheiro, cozinha, Wi-Fi, espaço de trabalho; estação SNCF a menos de 500m segundo anunciante | preço contextual; encargos/estadia integral/ergonomia/retorno pendentes |
| Turckheim | [1239499295629986362](https://www.airbnb.fr/rooms/1239499295629986362?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 2640 | 3181 | Le Trente, casa inteira 1 quarto, banheiro, cozinha, Wi-Fi e lavadora; distância à estação não informada | contextual; coanfitrião em comum com primeiro imóvel, não afirmar independência de operador |
| Wintzenheim | [1631203201792857044](https://www.airbnb.fr/rooms/1631203201792857044?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 988 | 1330 | unidade apartamento 1 quarto anunciada junto de estúdio; identidade/preço individual pendentes; limpeza extra opcional, Wi-Fi, cozinha, banheiro, lavadora | não qualificado; não contar estúdio EUR794 nem contar duas unidades a partir do mesmo ID |
| Niedermorschwihr | [48048927](https://www.airbnb.fr/rooms/48048927?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 1813 | 2978 | apart-hotel inteiro 1 quarto separado, cozinha, banheiro, Wi-Fi, lavadora; estação/acesso não informados | contextual; modalidade separada, mobilidade não demonstrada |

Zimmerbach [1499234926902642705](https://www.airbnb.fr/rooms/1499234926902642705) retornou página removida, excluído da amostra. Ingersheim/Logelbach não encontrados nesta busca, não implica ausência de oferta. Quatro IDs distintos; zero cotações integrais novas, zero amostras centrais qualificadas. Comparação contextual com FIN13 Colmar 52953248 EUR1870/mês (mesma janela/mesmo label): Turckheim 48866429 EUR746/mês menor (~40% no display), não economia integral nem equivalência de conforto/encargos. Preço mais alto de Le Trente mostra que periferia não é automaticamente mais barata.

## Triagem logística (fontes oficiais, sem garantir 2027)
| Base | Região | Evidência | Pendente |
|---|---|---|---|
| Colmar | Turckheim / Logelbach / Ingersheim | [Fluo P15 Colmar–Metzeral](https://services.fluo.grandest.fr/fr/schedules/line/42528), [estação Turckheim](https://www.ter.sncf.com/grand-est/se-deplacer/gares/Turckheim-87182352), [SNCF ida](https://www.sncf-connect.com/train/horaires/turckheim/colmar) e [volta](https://www.sncf-connect.com/train/horaires/colmar/turckheim). O horário amostrado Fluo mostra Colmar Saint-Joseph 07:56 → Logelbach 07:59 → Turckheim 08:04; não é tempo porta a porta nem garantia de serviço domingo. | bilhete/abono, acesso estação principal, horários habituais em ambas direções sábado/domingo e retorno, acesso a Paris |
| Sélestat | Scherwiller / Ebersheim | [SNCF Colmar–Molsheim via Sélestat/Scherwiller](https://www.sncf-connect.com/train/horaires/colmar/molsheim), [SNCF Sélestat–Erstein via Ebersheim](https://www.sncf-connect.com/train/horaires/selestat/erstein) | imóveis e valores Airbnb, frequências e custo local |
| Strasbourg | Schiltigheim/Bischheim/Hoenheim/Lingolsheim | [Município de Schiltigheim, linha B](https://www.ville-schiltigheim.fr/vie-quotidienne/circulation-et-stationnement/bus-tram-train/), [rede CTS Ostwald](https://www.ville-ostwald.fr/services-infos-pratiques/au-quotidien/transports-deplacements-zone-bleue/offres-de-transport-cts) | imóveis, transferência até gare centrale, volta noturna e custo |
| Metz | Woippy/Metz-Nord/Ars-sur-Moselle | [lista SNCF TER](https://www.ter.sncf.com/grand-est/se-deplacer/gares/liste-des-gares), [Woippy–Metz](https://www.sncf-connect.com/train/horaires/woippy/metz), [Metz–Woippy](https://www.sncf-connect.com/train/horaires/metz/woippy) | imóveis, tarifas/passagens, fim de semana |
| Mulhouse | Lutterbach/Dornach | [rede Soléa, linha 3](https://www.solea.info/se-deplacer/nos-moyens-de-transport), [Lutterbach Gare](https://www.solea.info/fiche-arret/LUTTERBACH%20GARE/LUTTE) | imóveis e acesso real, tarifa e horário ida/volta |

Não transferir horários de estação central ao município adjacente. Pesquisa direta de transporte a Paris ainda pendente: [Turckheim–Paris SNCF](https://www.sncf-connect.com/train/horaires/turckheim/paris) apresenta itinerários, mas limite de 3h e acessos precisam verificação própria. As fontes SNCF/Fluo dinâmicas podem mudar; não inferir operação futura.

## Triagem complementar em bairros municipais
- Strasbourg Neudorf [MC47119](https://www.morningcroissant.fr/appartement/strasbourg-neudorf-beau-2-pieces-47119), consulta L27–151: EUR1150/mês (1034+116), 49m², casal, quarto separado, cozinha/banheiro, 2 minutos a pé do tram segundo anunciante. Descrição prefere 3–10 meses, tabela 1 mês a ilimitado; água fria incluída na descrição mas água excluída na tabela, fibra anunciada. Não qualificar até conciliar duração e encargos.
- Strasbourg Jardin des Deux Rives [MC47808](https://www.morningcroissant.fr/appartement/t2-jardin-des-deux-rives-47808), L27–137: EUR999/mês, 46m², capacidade 1 e mínimo 6 meses, excluído.
- Metz Devant-les-Ponts [MC31091](https://www.morningcroissant.fr/appartement/proche-centre-de-ville-de-metz-31091), L54–184: EUR575/mês por quarto, capacidade 1, mínimo 6 meses, excluído.
- Metz Queuleu [MC45718](https://www.morningcroissant.fr/appartement/l-atelier-a-metz-classe-4-45718) e [MC45719](https://www.morningcroissant.fr/appartement/le-vintage-a-metz-classe-4-45719): duas unidades no mesmo edifício, contratos de eletricidade/gás/internet à parte; L33–55, L74–122. Não tratar acesso à fibra como internet incluída. Condições de curta duração a verificar.

## Integração
Neste lote não há evidência suficiente para alterar o catálogo produtivo: validador mensal exige município correspondente, e observação Airbnb estruturada exige decomposição reconciliada. Preservar essas proteções; não cadastrar Turckheim como Colmar. O relatório é evidência de pesquisa, não um catálogo alternativo usado para cálculo. Faltam amostras efetivamente qualificadas nas bases e avaliação explícita de como apresentar opções periféricas sem reutilizar incorretamente a logística da base. O próximo lote deve pesquisar outras zonas no Airbnb e fontes com preço integral/termos de longa permanência, e avaliar a integração de locais periféricos como alternativas distintas. CI/replay/review final pendentes.

## Lote Sélestat / entorno — consulta 13/12/2026
Execução Airbnb pública https://agent.tinyfish.ai/runs/5a56af78-1322-4b58-95d8-8705b62bd4ca; 23/09–22/10/2027, 29 noites, casal, EUR. Pesquisa direcionada, não amostra aleatória do mercado.

| Município | ID e fonte | Preço exibido | Decomposição / estado |
|---|---|---:|---|
| Sélestat | [1657968089986699402](https://www.airbnb.fr/rooms/1657968089986699402?adults=2&check_in=2027-09-23&check_out=2027-10-22) | EUR 1500/mês; 1499,62 no detalhamento das 29 noites | 2508,00 − 1040,85 desconto mensal − 45,48 desconto plataforma + 77,95 tributo; 2 quartos, banheiro, cozinha, Wi-Fi, espaço de trabalho, ar-condicionado, lavadora/secadora; distância à gare não anunciada. Observação preliminar estruturada no catálogo existente, sem alegar encargos obrigatórios completos. |
| Châtenois | [50968714](https://www.airbnb.fr/rooms/50968714?adults=2&check_in=2027-09-23&check_out=2027-10-22) | EUR 1340/mês; 1339,30 no detalhamento das 29 noites | 2378,00 − 1070,10 − 40,54 + 71,94 tributo; F2 inteiro, 1 quarto, cozinha, banheiro, Wi-Fi, espaço de trabalho, lavadora e terraço. Limpeza/serviço não discriminados, distância à parada não anunciada. Contextual, município externo. |
| Châtenois | [1210969757859236319](https://www.airbnb.fr/rooms/1210969757859236319?adults=2&check_in=2027-09-23&check_out=2027-10-22) | EUR 1440/mês | Cottage inteiro, 2 quartos, cozinha, banheiro, Wi-Fi, lavadora; sem decomposição ou acesso à parada documentado. Contextual. |
| Scherwiller | [1547159966296327884](https://www.airbnb.fr/rooms/1547159966296327884?adults=2&check_in=2027-09-23&check_out=2027-10-22) | EUR 2694/mês | 2 quartos/1 banheiro anunciados, cozinha e Wi-Fi; preço em resultado de busca, lavadora não confirmada individualmente; sem decomposição. Contextual. |

Não houve resultado compatível em Ebersheim neste recorte. Não descartar Scherwiller por preço alto isolado, nem exigir um banheiro por quarto (um banheiro privado atende o casal). Correção de uma afirmação incorreta no relatório automatizado: Scherwiller tem estação SNCF, [fonte oficial](https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/scherwiller-87214205). O [horário SNCF Sélestat–Gertwiller](https://www.sncf-connect.com/train/horaires/selestat/gertwiller) mostra exemplo Sélestat 08:21 → Scherwiller 08:25, TER 31711, não tempo porta a porta nem retorno validado.

**Acesso e preço:** [ELSA linhas regulares](https://elsa-mobilites.fr/lignes-elsa/) informa linha A Châtenois–Sélestat–Ebersheim e B Scherwiller–Sélestat–Muttersholtz; seg–sex A 06:08–19:31, intervalo 30 min pico/60 min fora, sábado 06:51–18:49 a cada 60 min; linhas regulares seg–sáb, sem domingo. [Fluo](https://elsa-mobilites.fr/lignes-fluo/) também serve Châtenois; [SNCF Châtenois Gare](https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/chatenois-gare-87640441) lista ônibus Fluo. Retorno domingo/noite e acesso porta a porta exigem pesquisa própria. [ELSA tarifas](https://elsa-mobilites.fr/nos-tarifs/): e-ticket EUR 1,50 por pessoa/1h; mensal normal EUR 28/pessoa por 31 dias (primeira emissão presencial, foto/documento), pass tribu EUR12 por 72h para 2–5 pessoas. Bilhetes avulsos de ida/volta para casal EUR6 por passeio se a linha A atender os dois sentidos; 8 passeios = EUR48. Dois passes mensais = EUR56, somente rede ELSA, não presumir cobertura Fluo. A diferença observada Châtenois vs Sélestat é EUR160,32 para 29 noites; EUR112,32 após oito idas/voltas ELSA como sensibilidade parcial, NÃO economia líquida: encargos e acesso/retorno não verificados. Não aplicar esta conta ao roteiro oficial.

**Integração:** 1 novo candidato estruturado em Sélestat, total de candidatos 68→69. O outro registro da mesma janela em Sélestat (26680951) é BRL; não misturar moedas/escopos nem substituir a referência sazonal canônica. Nenhum registro periférico foi atribuído à base central. Sem alteração de motor financeiro, tarifas centrais ou decisões privadas. 8 IDs pesquisados no entorno/centro somando os dois lotes, 2 preços com detalhamento, 1 incorporado como observação preliminar, zero novas cotações integrais confirmadas. CI e replay a verificar; Strasbourg e demais regiões ainda pendentes.

## Lotes complementares — 13/12/2026
Todas as sete bases tiveram consulta interativa Airbnb nas datas de 2027; amostra exploratória, não censo do mercado. Para 29 noites, 23/09–22/10; para 49, 23/09–11/11. Casal, EUR. Exibição mensal não equivale a preço integral da estadia. Os links individuais abaixo reproduzem as janelas consultadas.

| Região | Município real e anúncio | Noites | EUR mensal exibido | Evidência / decisão |
|---|---|---:|---:|---|
| Strasbourg | [Schiltigheim 41470180](https://www.airbnb.fr/rooms/41470180?adults=2&check_in=2027-09-23&check_out=2027-10-22) | 29 | 1190,01 | 41 m², 1 quarto, cozinha, banheiro, Wi-Fi, ônibus próximo; 2549,40 − 1385,67 − 36,08 + 62,36 tributo; total **por mês**. Externo. |
| Strasbourg | [Bischheim 1735604679102838201](https://www.airbnb.fr/rooms/1735604679102838201?adults=2&check_in=2027-09-23&check_out=2027-10-22) | 29 | 1835,80 | 2 quartos, fibra, lavadora, AC, tram à porta e centro 15 min segundo anfitrião; 2540 − 744 − 55,68 + 95,48 tributo. Externo. |
| Strasbourg | [Schiltigheim 1275259154972762974](https://www.airbnb.fr/rooms/1275259154972762974?adults=2&check_in=2027-09-23&check_out=2027-10-22) | 29 | 1222,88 | 1 quarto, 4º andar sem elevador, cozinha/banheiro/Wi-Fi/lavadora, ônibus; 1682 − 487,78 − 37,02 + 65,68 tributo. Externo. |
| Strasbourg | [1502953340758062347](https://www.airbnb.fr/rooms/1502953340758062347) | 30 (incorreto) | 1446 | Busca deslocou para 22/09; bail mobilité exigido. Excluído da comparação exata. |
| Metz | [Woippy 1262993070682601382](https://www.airbnb.fr/rooms/1262993070682601382?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 49 | 1585 | 1 quarto, cozinha, banheiro, Wi-Fi, lavadora/secadora, AC; ônibus a 3 min segundo anúncio. Sem composição; externo. |
| Metz | [26739567](https://www.airbnb.fr/rooms/26739567?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 49 | 1386 | 54 m², 1 quarto, cozinha/banheiro/Wi-Fi, 2,5 km do centro, ônibus; primeiros 30 dias não reembolsáveis após 24/08; detector de fumaça não disponível segundo ficha. Contextual; não recomendado/adotado. |
| Mulhouse | [Lutterbach 1824906022157350162](https://www.airbnb.fr/rooms/1824906022157350162?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 49 | 1956 | 3 quartos, cozinha/banheiro/Wi-Fi, lavadora/secadora, estação/tram-train a 700 m segundo anfitrião. Externo, tipologia diferente. |
| Mulhouse | [995003973873499043](https://www.airbnb.fr/rooms/995003973873499043?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 49 | 1223 | Estúdio sem quarto separado; excluído. |
| Saverne | [CasaSavernoise 45723050](https://www.airbnb.fr/rooms/45723050?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 49 | 1092 / 1152 | Variantes 43587109/45723050, 1 quarto, cozinha/banheiro/Wi-Fi; 1 identidade de anúncio, não duas amostras independentes. Candidato documental. |
| Haguenau | [14157486](https://www.airbnb.fr/rooms/14157486?adults=2&check_in=2027-09-23&check_out=2027-11-11) | 49 | 1228 | 1 quarto, cozinha/banheiro/Wi-Fi, espaço de trabalho. Gare e composição pendentes. Candidato documental. |

Execuções: [Strasbourg](https://agent.tinyfish.ai/runs/3220a4d0-bbe0-428d-8bfe-020daee9c26f), [Metz/Mulhouse](https://agent.tinyfish.ai/runs/c58dc942-6624-40e3-9a4f-e0d72a157cf6), [Saverne/Haguenau](https://agent.tinyfish.ai/runs/506700ca-1dd7-4b3b-a872-4c782e4607f2). Nenhuma taxa não exibida foi considerada zero. Hoenheim sem retorno no recorte interativo; busca indexada separada abaixo. Não extrapolar 29 para 49 noites.

## Cobertura nominal das zonas previstas: triagem indexada adicional
Links de anúncios nesta tabela são pistas verificadas na busca pública, **sem cotação para a janela**, não novas amostras qualificadas. Não assumir disponibilidade nem preço para 2027. A ausência de resultado não é evidência de ausência de oferta.

| Base | Zona | Evidência complementar / limitação |
|---|---|---|
| Colmar | Saint-Joseph | [34389309](https://www.airbnb.fr/rooms/34389309), inteiro 48 m²; [52833031](https://www.airbnb.fr/rooms/52833031), 2 quartos. |
| Colmar | Logelbach/Wintzenheim, Ingersheim | [1329441335028473904](https://www.airbnb.fr/rooms/1329441335028473904), [48579869](https://www.airbnb.fr/rooms/48579869), [699314748444385789](https://www.airbnb.fr/rooms/699314748444385789). [1454517921330814422](https://www.airbnb.fr/rooms/1454517921330814422) estúdio excluído. |
| Colmar | Turckheim | Lote de 49 noites acima; SNCF P15, retorno e custo exato pendentes. |
| Sélestat | estação, Scherwiller, Châtenois, Ebersheim | Lote de 29 noites acima; [Ebersheim](https://www.airbnb.fr/ebersheim-france/stays) lista ofertas sem preço exato; ELSA sem domingo regular. |
| Strasbourg | Schiltigheim, Bischheim | Lote de 29 noites acima. |
| Strasbourg | Hoenheim | [1208819381253065907](https://www.airbnb.fr/rooms/1208819381253065907), tram à porta; [30224463](https://www.airbnb.fr/rooms/30224463), tram B a 5 min anunciado. |
| Strasbourg | Lingolsheim | [30008560](https://www.airbnb.fr/rooms/30008560), F2, ônibus/tram; [983237899222083870](https://www.airbnb.fr/rooms/983237899222083870), Roethig e 4 min de trem à gare central segundo anúncio. |
| Strasbourg | Illkirch, Ostwald | [22724645](https://www.airbnb.fr/rooms/22724645), tram anunciado a 20 m; [1528914798309612659](https://www.airbnb.fr/rooms/1528914798309612659), T2 e tram anunciado a 2 min. |
| Metz | Metz-Nord/Devant-les-Ponts, Woippy | [43412646](https://www.airbnb.fr/rooms/43412646); [1518716177261944821](https://www.airbnb.fr/rooms/1518716177261944821), gare a 5 min anunciada. Lote Woippy acima. |
| Metz | Montigny-lès-Metz, Ars-sur-Moselle | [1378046612078491685](https://www.airbnb.fr/rooms/1378046612078491685), acesso anunciado à gare; [38974184](https://www.airbnb.fr/rooms/38974184), ônibus L2. [Ars](https://www.airbnb.fr/ars-sur-moselle-france/stays/monthly) devolve também outros municípios; nenhuma oferta exata qualificada. |
| Mulhouse | Dornach, Lutterbach | [1377425949072487655](https://www.airbnb.fr/rooms/1377425949072487655), gare anunciada próxima mas identidade multiunidade; [851113104277641227](https://www.airbnb.fr/rooms/851113104277641227), F2 com ressalvas de avaliações. Lote Lutterbach acima. |
| Mulhouse | Pfastatt, Riedisheim | [835578657723616821](https://www.airbnb.fr/rooms/835578657723616821), [981972936017289517](https://www.airbnb.fr/rooms/981972936017289517); [9821008](https://www.airbnb.fr/rooms/9821008), [727346132376590493](https://www.airbnb.fr/rooms/727346132376590493). |
| Mulhouse | Brunstatt-Didenheim | [1289495555951003982](https://www.airbnb.fr/rooms/1289495555951003982), [1300828919441119865](https://www.airbnb.fr/rooms/1300828919441119865). |
| Saverne | gare, municípios adjacentes | [1397064922226236942](https://www.airbnb.fr/rooms/1397064922226236942), [1455008954397615407](https://www.airbnb.fr/rooms/1455008954397615407); [oferta turística](https://www.tourisme-saverne.fr/ou-dormir/locations-de-vacances/) inclui Monswiller, Steinbourg, Dettwiller. Sem preços exatos periféricos; estações/retorno a confirmar. |
| Haguenau | gare e entorno | [999677367890036704](https://www.airbnb.fr/rooms/999677367890036704), [1468759454747109779](https://www.airbnb.fr/rooms/1468759454747109779), [1466036091851778496](https://www.airbnb.fr/rooms/1466036091851778496). Schweighouse/Bischwiller: estudar acesso na rede oficial; oferta datada periférica não qualificada. |

## Outras fontes e termos
- Haguenau [Le repos des escargots](https://www.visithaguenau.alsace/fr/gites-et-meubles-de-tourisme/le-repos-des-escargots/216010001): 48 m², 1 quarto, limpeza/roupa incluídas, EUR465–950/semana sem calendário preciso; [Duplex City Hag](https://www.visithaguenau.alsace/fr/gites-et-meubles-de-tourisme/duplex-city-hag/216010130) EUR525/semana a partir de baixa temporada, EUR150 fim de semana, configuração/época pendentes. Não projetar setembro/novembro.
- Pfastatt [Villa des Ecrus](https://www.tourisme-mulhouse.com/preparation-du-sejour/ou-dormir/gites-et-locations/meuble-la-villa-des-ecrus-pfastatt-fr-3839495/): desde EUR360/semana, EUR63–80/noite, longa duração possível sem termos precisos; externo. PAP Mundolsheim 206600145 desde EUR400/semana: não transferir preço a Strasbourg. Abritel Orschwiller EUR290/semana fora da janela demonstrada; não projetar para outono.
- SeLoger Mulhouse anúncio 25IJ1BIUHRRI EUR1450/mês (1150+300), 80 m², 2 quartos; valor a definir conforme duração. Leboncoin Metz 3326939978 EUR1100 (950+150 estimados), 52 m² 2 quartos, duração desconhecida. Leboncoin Mulhouse 3323577946 EUR850 na ficha versus EUR870 na descrição; não qualificar. Flatio Metz Chez Pixy 101423 EUR1950 média/30 dias em página antiga indexada, taxa depende das datas; não considerar rechecagem contemporânea. Barfusser: possíveis aliases de anúncios já estudados; não duplicar. Busca Booking sem evidência de total datado reconciliável neste lote. Nenhum desses preços foi convertido em nova referência central qualificada.

## Mobilidade e comparação condicional
- [CTS Strasbourg](https://www.cts-strasbourg.eu/fr/acheter/nos-titres/titres-occasionnels/aller-simple/): e-ticket EUR1,90/1h com correspondência; quatro viagens individuais (casal ida/volta) EUR7,60; 8 saídas EUR60,80. Contato sem cartão/compra no ônibus podem custar mais. Não assumir cobertura TER nem que cada local tenha rota/retorno utilizável. 
- [LE MET](https://www.lemet.fr/titres-occasionnels/): EUR1,90 primeiro bilhete, recarga EUR1,70, 2 viagens EUR3,40; 8 saídas casal usando preço conservador EUR60,80. Woippy EUR1585 vs Metz EUR1386 na mesma janela e unidade mensal, portanto diferença de display EUR199 desfavorável ao entorno antes do transporte; sem inferir total da estadia.
- [Soléa](https://www.solea.info/1-voyage-1-heure-solea): EUR1,60/1h com correspondência e tram-train até Graffenwald nos termos da rede; casal ida/volta EUR6,40, 8 saídas EUR51,20. Lutterbach 3 quartos não é comparável ao estúdio excluído. 
- ELSA: cenário EUR48/8 saídas documentado acima. Turckheim/Colmar: preço ferroviário exato, retorno de fim de semana e conexão a Paris continuam sem verificação para a hospedagem. Saverne/Haguenau: [lista oficial de estações](https://www.ter.sncf.com/grand-est/se-deplacer/gares/liste-des-gares); sem cálculo de custo periférico sem localização e percurso. Todos os cenários de bilhetes são sensibilidade com tarifa atual, não custo futuro comprovado, nem despesa a somar aos passeios já calculados. Paris <=3h, último retorno, supermercado e ergonomia permanecem condições de seleção individual; não presumir equivalência com base central.

## Resultado e revisão de integração
18 IDs-pai observados nos cinco lotes Airbnb nas janelas pesquisadas (19 variantes; um pai repetido em Saverne), incluindo 2 exclusões claras por data/contrato ou estúdio, além da ambiguidade de Wintzenheim. Cinco displays possuem decomposição aritmética; apenas Sélestat 1657968089986699402 é observação estruturada no município central, as quatro outras são externas. A referência central de Sélestat em EUR não é comparável automaticamente com a observação anterior em BRL. O revisor reproduziu a falha de contrato de teste do shard 2 da CI 49196440731: antigo teste supunha amostra de uma moeda e quatro linhas preliminares. Corrigidas asserções para cinco linhas, preservada a rejeição de mistura de moeda; teste separado para cada evidência e reconciliação em BRL da EUR. Nenhuma modificação na lógica de precificação. 

Catálogo: 68 → 73 candidatos (5 FIN14), incluindo Sélestat estruturado, Saverne/Haguenau contextuais e Strasbourg Neudorf com restrições explícitas. Sem novas cotações integrais, sem novas amostras mensais centrais qualificadas, sem alterar referências mensais ou roteiro privado. Municípios externos continuam exclusivamente no relatório (não mapear para IDs centrais), com prova de não inclusão no catálogo. Meta exploratória de 10–15 comparáveis por base **não atingida**. Triagem das sete regiões e zonas explicitamente listadas concluída; cobertura de datas/duração/encargos e percurso porta a porta não concluída, incluindo vizinhanças de Saverne/Haguenau e janela 34/39/44 noites para novas ofertas. Não declarar FIN14 validado até CI do novo HEAD. Replay 25 cenários e QA visual do HEAD anterior passaram; suíte geral falhou nos testes acima. Reexecução necessária. 


## Validação do HEAD 27720b4 e comparação FIN13 → FIN14
Rechecagem 14/12/2026: os cinco workflows do HEAD `27720b40339364b3cdcf81b9fdc09b6a608404b5` concluíram com sucesso: [Streamlit](https://github.com/clevertondecker/europe-trip/actions/runs/49198786368), [replay](https://github.com/clevertondecker/europe-trip/actions/runs/49198786311), [QA global](https://github.com/clevertondecker/europe-trip/actions/runs/49198786416), [QA comparativo](https://github.com/clevertondecker/europe-trip/actions/runs/49198786376), [QA FIN12B](https://github.com/clevertondecker/europe-trip/actions/runs/49198786313).

Comparação dos logs `FIN13_RANGE_REPLAY` do [baseline FIN13](https://github.com/clevertondecker/europe-trip/actions/runs/49192522404) e do replay FIN14 acima: 25 chaves únicas em cada execução (base × dias totais), registros JSON integralmente iguais por chave. Inclui janela, grupos, amostra, faixa, fontes, limitações, ledger, recomendação e caixa com caução conhecida. Fixture pública, 15 dias Itália, casal, EUR/BRL 6,30 e CHF/BRL 7,10; sem acesso ao roteiro privado. Nenhuma alteração monetária ou de cobertura nos 25 cenários. Valores em BRL, dias/noites da etapa francesa; traço significa faixa ausente, não zero.

| Base | Dias/noites França | N central | Econômico | Provável ou parcial | Conservador | Recomendado total |
|---|---:|---:|---:|---:|---:|---:|
| Sélestat | 30/29 | 1 | 12803,68 | 13446,41 | 15019,70 | 92700,13 |
| Sélestat | 35/34 | 1 | 16852,37 | 17697,33 | 18750,38 | 98436,93 |
| Sélestat | 40/39 | 1 | 18160,51 | 19125,54 | 20596,46 | 102289,12 |
| Sélestat | 45/44 | 1 | 19468,70 | 20553,75 | 22786,34 | 106168,27 |
| Sélestat | 50/49 | 1 | 20776,83 | 21981,96 | 24976,22 | 110047,41 |
| Colmar | 30/29 | 1 | — | 9882,35 (parcial) | — | 87899,17 |
| Colmar | 35/34 | 1 | 17036,33 | 22296,27 | 26641,76 | 106575,76 |
| Colmar | 40/39 | 1 | 17078,17 | 22513,18 | 27027,69 | 108878,86 |
| Colmar | 45/44 | 1 | 17120,06 | 22730,02 | 27413,57 | 111291,58 |
| Colmar | 50/49 | 1 | 17161,89 | 22946,93 | 30136,81 | 115613,25 |
| Metz | 30/29 | 2 | 6892,20 | 11415,60 | 17582,36 | 95654,93 |
| Metz | 35/34 | 2 | 12562,20 | 17462,34 | 21816,90 | 101775,15 |
| Metz | 40/39 | 2 | 12562,20 | 17578,89 | 22781,49 | 104625,41 |
| Metz | 45/44 | 2 | 12562,20 | 17695,44 | 25277,87 | 109274,95 |
| Metz | 50/49 | 2 | 12562,20 | 17811,99 | 27774,31 | 113346,19 |
| Strasbourg | 30/29 | 1 | — | 13072,17 (parcial) | — | 91584,80 |
| Strasbourg | 35/34 | 3 | 13809,60 | 21636,09 | 25691,40 | 106113,65 |
| Strasbourg | 40/39 | 3 | 13809,60 | 21752,64 | 25880,40 | 108212,26 |
| Strasbourg | 45/44 | 3 | 13809,60 | 21869,19 | 26069,40 | 110699,63 |
| Strasbourg | 50/49 | 3 | 13809,60 | 21985,74 | 32510,65 | 118733,64 |
| Mulhouse | 30/29 | 1 | 10829,70 | 16660,35 | 21350,70 | 100207,78 |
| Mulhouse | 35/34 | 1 | 20279,70 | 26203,59 | 30951,90 | 111792,31 |
| Mulhouse | 40/39 | 1 | 20279,70 | 26320,14 | 31140,90 | 113964,63 |
| Mulhouse | 45/44 | 1 | 20279,70 | 26436,69 | 31329,90 | 116393,89 |
| Mulhouse | 50/49 | 1 | 20279,70 | 26553,24 | 31518,90 | 118230,92 |

**Gate financeiro de não regressão atendido; gate de ampliação efetiva de evidências não atendido.** A igualdade dos replays confirma preservação do orçamento, não maior confiabilidade estatística. Prioridade seguinte: preços individuais completos de imóveis distintos nos municípios centrais, em especial Colmar e Strasbourg (29 noites parciais), Sélestat e Mulhouse (amostras únicas). Buscar contratos/encargos explícitos e verificar as cinco durações; em paralelo, qualificar as alternativas periféricas já identificadas, sem misturar municípios, moedas ou unidades. Se a coleta pública não alcançar a meta de representatividade, documentar o limite por base e pedir decisão sobre aceitação de escopo reduzido. Manter PR em draft e não fazer merge. Este registro documental não altera os testes; novo HEAD deve ser verificado separadamente.
