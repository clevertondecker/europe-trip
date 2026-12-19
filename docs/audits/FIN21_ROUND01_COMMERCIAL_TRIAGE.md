# FIN21 — Lote 01: triagem e primeira observação de checkout integral

Data de consulta: 19/12/2026. Janela única 23/09–11/11/2027, 49 noites, dois adultos. Baseline main `7609ac3e157704f169a9f09a835875382666e2b2`, JSON de hospedagem blob `341640e0a94d0ea830a69904f76a6612b475ff3d`, tarifário blob `0536161950864df97cebf90dc1c35536f20d6343`. Sem contato enviado, conta, gasto, reserva ou alteração de plano.

## 1. Reproduzir baseline

Leitura integral dos JSONs na main, filtros por IDs da FIN19, datas exatas, 2 viajantes, EUR e unit. M editorial = sem evidence_issues e não redirected, não implica validade de duração. T = linhas de tariffs. C, M e T são tipos distintos, não amostras independentes. Q = registros estruturados no catálogo; remoto = mensais com ambos os campos de verificação verdadeiros.

| Base | C | M | M editorial | T | Total parcial | Mensal parcial | Q | Remoto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| colmar | 23 | 4 | 1 | 1 | 5 | 0 | 0 | 0 |
| selestat | 29 | 2 | 0 | 1 | 6 | 0 | 0 | 0 |
| strasbourg | 15 | 13 | 9 | 0 | 3 | 0 | 0 | 0 |
| mulhouse | 18 | 7 | 4 | 0 | 3 | 2 | 0 | 0 |
| metz | 19 | 8 | 4 | 0 | 3 | 1 | 0 | 0 |
| saverne | 12 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| saint_louis | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| benfeld | 2 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| brumath | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| rouffach | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| barr | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| chatenois | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| haguenau | 7 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| thionville | 1 | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| belfort | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Total | 133 | 41 | 20 | 3 | 20 | 8 | 0 | 0 |

Catálogo global 139 candidatos, 80 mensais. Baseline coincide com FIN19. Nada de logística reexecutado neste lote.

## 2. Fila inicial: 33 referências em 15 bases

Seleção editorial, não ranking, não nova coleta de 33 imóveis, não 33 identidades independentes provadas. M: IDs de registros mensais `m:<listing_id>`; demais chaves são IDs de candidatos. Não contar aliases/plataformas ou múltiplas portas do mesmo operador como amostras independentes. Priorizar consultas que acrescentem evidência material. Para filas com apenas uma referência, recorrer à fila FIN17 e aos leads condicionais FIN19; não inventar segundo imóvel.

| Base | Referências priorizadas | Motivo e próxima ação |
|---|---|---|
| colmar | [Alsalori Gite](https://www.gites-professionnels.com/hebergement/alsalori-gite/) (`colmar:alsalori`); [Les Magnolias — duplex](https://legitedunucleaire.com/detail-logement?id=946) (`colmar:gite-nucleaire-946`); [Le Reubell – 2 CH. Centre](https://www.airbnb.fr/rooms/1001363367657658028) (`colmar:airbnb-1001363367657658028`) | Direto: desconto/49 noites, tributo e limpeza, confirmar dois postos; Reubell com dois postos publicados, preço pendente. |
| selestat | [Aux Portes de Brisach](https://www.booking.com/hotel/fr/aux-portes-de-brisach.html) (`selestat:booking-15250321`); [Appartement moderne et climatisé](https://www.airbnb.fr/rooms/1657968089986699402) (`selestat:airbnb-1657968089986699402`); [Gîte du Pâtissier – Momo](https://www.routedesvins.alsace/sit/222004744-gite-du-patissier-momo/) (`selestat:patisser-momo`) | Reabrir via canal legítimo; primeiro display parcial €2472,95; segundo só preço 29 noites; Momo solicitar desconto. |
| strasbourg | [2 pièces haut de gamme hypercentre](https://www.morningcroissant.fr/appartement/2-pieces-haut-de-gamme-hypercentre-19210) (`m:19210`); [Charmant appartement ensoleillé](https://www.morningcroissant.fr/appartement/charmant-appartement-ensoleille-41303) (`m:41303`); [2P meublé, Strasbourg éco-quartier](https://www.morningcroissant.fr/appartement/2p-meuble-strasbourg-eco-quartier-40332) (`m:40332`) | Anúncios mensais €999/1190/1195 com utilidades indicadas; confirmar taxas de plataforma, datas, casal e postos; não extrapolar. |
| mulhouse | [Evasion Mulhousienne](https://www.booking.com/hotel/fr/evasion-mulhousienne.html) (`mulhouse:booking-11053089`); [Magnifique T3 Bas-Rebberg avec jardin](https://www.airbnb.fr/rooms/1394881597897993509) (`mulhouse:airbnb-1394881597897993509`); [Maison Barfusser — Suite Moka](https://www.maison-barfusser.com/suite-moka.html) (`mulhouse:barfusser-moka`) | Priorizar displays €1924,75 total parcial e €984,13 mensal; Moka dois postos e longa duração sob consulta; Sylve apenas alternativa do mesmo operador. |
| metz | [Edgarez-vous](https://www.gites-professionnels.com/hebergement/edgarez-vous-a-metz/) (`metz:edgarez-vous`); [T2 proche gare](https://www.morningcroissant.fr/appartement/proche-gare-t2-45m2-parking-38959) (`m:38959`); [La Roseraie proche Centre/Gare](https://www.morningcroissant.fr/appartement/la-roseraie-proche-centre-gare-33632) (`m:33632`) | Edgarez €800/mês indicativo; T2 €990 e La Roseraie €900 anunciados, confirmar exclusividade, taxas e vigência. |
| saverne | [CasaSavernoise — variantes no mesmo anúncio](https://www.airbnb.fr/rooms/45723050) (`saverne:airbnb-45723050`); [Les Rives du Château 1 — Centre historique](https://rives-chateau-saverne.com/fr/4791095/appartement-centre-historique---les-rives-du-chateau-1) (`saverne:rives-chateau-1`); [Cœur de Ville](https://coeurdeville-saverne.fr/) (`saverne:coeur-de-ville`) | CasaSavernoise variantes sem independência; Rives #1 checkout acima do teto, cotação longa sob consulta; Cœur de Ville preço e segundo posto pendentes. |
| saint_louis | [Adagio Access Saint-Louis Bâle](https://all.accor.com/hotel/8412/index.fr.shtml) (`saint_louis:adagio-access-bale`) | Solicitar apto com quarto separado e média duração; Studio S101 e leads residenciais FIN19 não elegíveis sem esclarecer layout/contrato/ocupação. |
| benfeld | [Le Rohan](https://www.airbnb.fr/rooms/1168756831103256778) (`benfeld:airbnb-1168756831103256778`); [Entre Strasbourg et Colmar ravissante suite](https://www.grandried.alsace/detail/86/1857/261007261/location-de-vacances-de-vincent-kalt-entre-strasbourg-et-colmar-ravissante-suite-benfeld/) (`benfeld:grandried-261007261`) | Le Rohan €1138,67 display mensal; Grand Ried alias 649721428950564223 e área 60/90 m² conflitante; ambos sem integral. |
| brumath | [Alsace-Petite Maison de caractère](https://www.airbnb.fr/rooms/1497236) (`brumath:airbnb-1497236`); [Duplex cosy et chaleureux climatisé](https://www.airbnb.fr/rooms/1041154687272081904) (`brumath:airbnb-1041154687272081904`) | Displays mensais €1424,83/1468,30 acima da referência apenas indicativa; investigar desconto, manter fila FIN17. |
| rouffach | [Au Pied des Cigognes](https://www.ot-rouffach.com/Fr/Loger/Gites-Meubles/Meuble-pied-cigognes-Nathalie-CAFFIER-f253001921.html) (`rouffach:gites-fr-44605`) | Canal direto institucional, conflito 32/33 m² e termos antigos; segunda opção via fila Gîtes de France Alsace, não contar imóvel ainda. |
| barr | [Vignes & Ville](https://www.airbnb.fr/rooms/31109467) (`barr:airbnb-31109467`) | Display mensal €1240,74 sem integral. Segunda opção via fila FIN17/operador multi-base, sem presumir independência. |
| chatenois | [Chez Joséphine](https://www.airbnb.fr/rooms/50663897) (`chatenois:airbnb-50663897`) | Display mensal €1144,98 sem integral. Segunda opção via fila FIN17, sem presumir independência. |
| haguenau | [Gîte Chez Xavier — maison au bord de la Moder](https://www.explore-grandest.com/offres/hebergements/locations-vacances/gite-2-pieces-dans-une-maison-au-bord-de-la-moder-a-haguenau/) (`m:chez-xavier-moder`); [Appartement avec espace de travail](https://www.airbnb.fr/rooms/14157486) (`haguenau:airbnb-14157486`); [Appart'AZUR](https://www.visithaguenau.alsace/fr/gites-et-meubles-de-tourisme/meuble-appart-azur/216004979) (`haguenau:appart-azur`) | Chez Xavier versões conflitantes; display textual €1228; Appart'AZUR desconto a negociar; não fundir condições. |
| thionville | [Le Petit Nid](https://www.c2limmo.fr/index.php/location-meublee-cattenom-thionville-luxembourg/nos-logements/le-petit-nid-2/) (`thionville:c2l-petit-nid`); [Le Clemenceau](https://www.flatio.com/rent/apartment/101417-thionville) (`m:101417`) | Le Petit Nid €1200/mês indicativo; Clémenceau condições a reconfirmar, preço casal e caução não resolvidos. |
| belfort | [Les Écureuils](https://www.clevacances.com/fr/hebergement/29450-les-ecureuils) (`m:29450`); [Le refuge du Cèdre](https://www.massif-des-vosges.fr/sit/le-refuge-du-cedre/) (`belfort:refuge-cedre`) | Les Écureuils indexado; Cèdre escopo incompleto, confirmar casal/quarto, condições e desconto. Résidence du Parc/FL IMMO sob condições FIN19. |

## 3. Primeira evidência de checkout: Saverne

- Identidade existente `saverne:rives-chateau-1`, operador Les Rives du Château, unidade 575193 no Lodgify. [Ficha individual](https://rives-chateau-saverne.com/fr/4791095/appartement-centre-historique---les-rives-du-chateau-1) e [consulta datada](https://checkout.lodgify.com/fr/rives-chateau-saverne/575193/reservation?currency=EUR&arrival=2027-09-23&departure=2027-11-11&adults=2). Consulta interativa em navegador público em 19/12: selecionadas entrada, saída, 2 adultos, EUR; checkout avançou automaticamente para a tela de suplementos sem transmissão de dados pessoais nem submissão de reserva. A página exibiu soma discriminada (não mero índice).
- Resumo: alojamento €5.933,00 (49 noites; diária apresentada arredondada €121,08, usar total do motor), taxa turística €117,60, subtotal alojamento com tributo €6.050,60, limpeza €40,00, **total exibido €6.090,60**, impostos incluídos. Nenhum suplemento opcional selecionado; pet €392 opcional não se aplica. Não somar tributo/limpeza novamente. Caução pré-autorizada €300 no dia anterior à chegada, liberada 4 dias após saída segundo ficha; separar do custo. Pagamento anunciado 100% na reserva; cancelamento reembolso 100% até 30 dias, 50% até 14 dias, zero após. Sem contratação. Prazo de validade da cotação não exibido.
- Equivalente: €6.090,60 × 30 / 49 = €3.728,94/30 noites, 2,66 vezes o teto indicativo. Acima do interesse no checkout público; preço negociado desconhecido. Patamar não é custo da cidade nem exclusão de Saverne.
- Ficha direta anuncia 90 m², dois quartos, cozinha, banheiro, lavadora/secadora, dois escritórios, fibra Orange, estação a 5 minutos a pé segundo operador. Evidência documental de equipamentos (não teste de upload/ergonomia), segundo quarto sem janela. A ficha recomenda contato especial para estadias longas; verificar utilidades e inexistência de adicionais na proposta de longa duração. Motor aceitou intervalo e ocupação para exibir preço, não garantia de disponibilidade futura.
- G2: checkout precificado integralmente quanto aos itens exibidos; validade/condições de utilidades e modalidade longa específica pendentes. G3: infraestrutura anunciada, operacionalidade e ergonomia não comprovadas. **Zero alternativas G2+G3 qualificadas.** Não escrever campos de cotação no candidato nem inserir no catálogo produtivo neste lote (validação de escopo e consequências do produtor pendentes). Preservar como evidência pública de checkout neste relatório; sem adoção automática. Verificar cotação antes de qualquer uso.

## 4. Tentativas públicas na janela exata

| Alternativa | Resultado desta rodada |
|---|---|
| [Evasion Mulhousienne](https://www.booking.com/hotel/fr/evasion-mulhousienne.html?checkin=2027-09-23&checkout=2027-11-11&group_adults=2&group_children=0&no_rooms=1) | Pesquisa web mostra exigência JavaScript/verificação; não obtida nova cotação. |
| [Bas-Rebberg](https://www.airbnb.fr/rooms/1394881597897993509?check_in=2027-09-23&check_out=2027-11-11&adults=2) | URL datada inacessível pela pesquisa web. |
| [Aux Portes de Brisach](https://www.booking.com/hotel/fr/aux-portes-de-brisach.html?checkin=2027-09-23&checkout=2027-11-11&group_adults=2&group_children=0&no_rooms=1) | URL datada inacessível pela pesquisa web. |
| [Le Rohan](https://www.airbnb.fr/rooms/1168756831103256778?check_in=2027-09-23&check_out=2027-11-11&adults=2) | URL datada inacessível pela pesquisa web. |
| [Vignes & Ville](https://www.airbnb.fr/rooms/31109467?check_in=2027-09-23&check_out=2027-11-11&adults=2) | URL datada inacessível pela pesquisa web. |
| [Chez Joséphine](https://www.airbnb.fr/rooms/50663897?check_in=2027-09-23&check_out=2027-11-11&adults=2) | URL datada inacessível pela pesquisa web. |
| Rives #1 | Checkout detalhado conforme seção 3. |

Não confundir falha da ferramenta com ausência de imóvel ou indisponibilidade do calendário. Não repetir fetch idêntico; priorizar canais diretos e interação pública legítima.

### Rechecagens documentais e proposta direta

- [Suite Moka](https://www.maison-barfusser.com/suite-moka.html), L11–27: dois quartos com estação de trabalho em cada, internet alta velocidade anunciada e lavadora; canal pede consulta de disponibilidade. Sem cotação exata; Sylve inacessível no fetch. Agrupar pedido ao mesmo operador (não somar como independentes).
- [Edgarez-vous](https://www.gites-professionnels.com/hebergement/edgarez-vous-a-metz/), L25–37: 42 m², quarto para dois com camas individuais, cozinha, lavadora e Wi-Fi anunciados, €800/mês indicativo com encargos, €1,21/adulto/dia de tributo, €400 caução. Confirmar cobrança de 49 noites, camas, trabalho simultâneo e vigência; **não extrapolar**.
- [Alsalori](https://www.gites-professionnels.com/hebergement/alsalori-gite/), L22–29: F2 34 m², quarto, lavadora, Wi-Fi, €40/noite e desconto anunciado de 20% mensal; não extrapolar para 49 noites nem tratar adicionais ausentes como zero.
- [Au Pied des Cigognes](https://www.ot-rouffach.com/Fr/Loger/Gites-Meubles/Meuble-pied-cigognes-Nathalie-CAFFIER-f253001921.html) abriu ficha institucional; preserve limites/termos FIN19, sem nova cotação.
- [Appart'AZUR](https://www.visithaguenau.alsace/fr/gites-et-meubles-de-tourisme/meuble-appart-azur/216004979) L59–71: 30 m², um quarto e dois hóspedes; preço integral não obtido.
- Le Petit Nid: URL anterior não acessível pela pesquisa web; manter fila condicional, sem declaração de inexistência.

## 5. Resultado e próxima etapa

G0: baseline reproduzida e fila inicial 15/15, identidades/aliases ainda para revisão pormenorizada das alternativas. G1: primeiro lote de 7 tentativas datadas; 1 checkout com decomposição, 6 sem cotação; rechecagens documentais adicionais acima. G2/G3: 0 opções plenamente aptas/qualificadas. Delta de evidência de checkout: +1 em relatório, não +1 cotação estruturada. Dados produtivos e ledger intocados; nenhum preço adotado. Próximo lote: priorizar checkout público de canais com potencial de preço em Mulhouse, Metz e Strasbourg, alternativas menores via operador; obter proposta direta somente após autorização específica. Não enviar contatos neste estágio. Reutilizar FIN17 template e fila sem duplicar. Não encerrar PR ainda.
