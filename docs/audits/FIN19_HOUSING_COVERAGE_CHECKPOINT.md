# FIN19 — Checkpoint de inventário, rechecagem focalizada e lacunas comerciais

Data: 18/12/2026. Janela comum: 23/09–11/11/2027, 49 noites, dois adultos. Não é disponibilidade, proposta comercial, seleção de base, cotação ou alteração de orçamento.

## Reconciliar o catálogo

Baseline main: `2f1986cbc68fd1ece23c0d0ad94beba923c5ed91`. Inventário desta branch: `e1fd9793b99e7686a399b945ffc7dfef2e848d95`. Comparação direta dos JSONs: catálogo global de candidatos documentais passa de 138 para 139; 80 ofertas mensais permanecem 80; ausência de cotação estruturada permanece (0). Novo ID no catálogo: `benfeld:grandried-261007261`; referência histórica FIN15B/FIN16/FIN17, não novo imóvel físico (ver review 19/12). Rechecagens preservam identidade de Rouffach gites-fr-44605, Haguenau Chez Xavier e Saverne Leboncoin 3315725818; nenhuma promoção de registro. Em Rouffach, caução publicada permanece texto contextual, campo estruturado null. Nenhum preço parcial convertido em total. Escopo logístico continua o do prompt FIN19 (baseline 134/192 bilaterais e 17/192 bilaterais com tarifa indicativa; não reproduzido nesta rodada, não reportar como nova medição).

### Matriz documental das 15 bases

Contagem de registros por base, não imóveis físicos independentes, nem critérios de qualidade comercial cumpridos. M = mensais (entre parênteses, registros que passam apenas o predicado editorial `_qualified_monthly_offer`, não duração/qualificação integral). T = registros de tarifa sazonal estruturada na lista `tariffs`. Totais parciais = `displayed_stay_total` (EUR, ocupação e datas exatas); mensal parcial = `displayed_monthly` (mesmas datas, sem extrapolação). Cotações integrais = registros na lista `quotes`.

| Base | Candidatos | M (editorial) | T | Totais observados parciais, 49 noites | Displays mensais parciais | Cotações integrais |
|---|---:|---:|---:|---|---|---:|
| colmar | 23 | 4 (1) | 1 | 5; €3776.48–4545.91 | — | 0 |
| selestat | 29 | 2 (0) | 1 | 6; €2472.95–5194.35 | — | 0 |
| strasbourg | 15 | 13 (9) | 0 | 3; €3723.25–3831.81 | — | 0 |
| mulhouse | 18 | 7 (4) | 0 | 3; €1924.75–2734.69 | €984.13; €1117.68 | 0 |
| metz | 19 | 8 (4) | 0 | 3; €2304.96–3567.33 | €1243.16 | 0 |
| saverne | 12 | 2 (0) | 0 | — | — | 0 |
| saint_louis | 1 | 1 (0) | 0 | — | — | 0 |
| benfeld | 2 | 0 (0) | 0 | — | €1138.67 | 0 |
| brumath | 2 | 0 (0) | 0 | — | €1424.83; €1468.30 | 0 |
| rouffach | 1 | 0 (0) | 0 | — | — | 0 |
| barr | 1 | 0 (0) | 0 | — | €1240.74 | 0 |
| chatenois | 1 | 0 (0) | 0 | — | €1144.98 | 0 |
| haguenau | 7 | 1 (0) | 1 | — | — | 0 |
| thionville | 1 | 2 (2) | 0 | — | — | 0 |
| belfort | 1 | 1 (0) | 0 | — | — | 0 |
| Total | 133 | 41 (20) | 3 | 20 | 8 | 0 |

Reprodução: ler `data/housing_quote_observations_2027.json` e `data/housing_seasonal_tariffs_2027.json` no SHA de inventário; contar rows por `base_id`; para M editorial, exigir `not evidence_issues and source_status != "redirected"`; para cada observação dentro de candidatos filtrar checkin, checkout, travelers e unit conforme acima; não somar M, T e candidatos como amostras. A coluna T exclui outras alternativas de planejamento não estruturadas como tarifas sazonais. Há também preços textuais, a exemplo de Saverne €1092/1152 (variantes possivelmente da mesma unidade) e Haguenau €1228/mês: não somados aos displays estruturados, não são cotações. Nenhum registro mensal das 15 bases apresenta simultaneamente internet e workspace verificados.

## Lote focalizado 18/12 — bases com pouca evidência

Consultas públicas por imóvel, município e condições de média duração. Sem envio, conta, pagamento ou reserva. Registros abaixo são pistas documentais de pesquisa; fora do catálogo produtivo enquanto não qualificados. Fontes abertas individualmente, exceto SkylineStudio e Leboncoin 3302563995 (indexação apenas). Não utilizar preço de residencial como estadia de casal ou multiplicar mensal pela duração. Nenhuma alternativa fornece integral para a janela.

| Base / fonte | Evidência publicada | Bloqueio / próxima evidência |
|---|---|---|
| Saint-Louis — [Gestion Sud Alsace, LA3757-GSA](https://www.paruvendu.fr/immobilier/location/appartement/1297528073A1KILHAP000) (L121–163, L237–245) | T2 mobiliado de 48 m², quarto, cozinha, banheiro e lavadora/secadora; €520 + €60 de encargos/mês, agência €528, caução €1040. | Contrato residencial e duração não demonstrada; eletricidade individual, internet instalada e dois postos pendentes. [Outro anúncio](https://logementalouer.fr/location/2-pieces-meuble-rez-de-chaussee-b1ad90) descreve a mesma unidade; não contar duas. |
| Saint-Louis — [ORIM T3](https://www.seloger.com/annonce/location/grand-est/haut-rhin-68/saint-louis-68300/267MLALNZ4FI) (L214–235, L301–339) | 59,8 m², dois quartos, cozinha/banheiro; €830/mês com provisão de €180, agência €627,79, caução €650. | Regime residencial, duração, Wi-Fi, lavadora e ergonomia pendentes. |
| Saint-Louis — [T2 48 m²](https://www.seloger.com/annonce/location/grand-est/haut-rhin-68/saint-louis-68300/26J6SJ98TZIV) (L192–214) | €1100/mês, quarto, mesa de refeições e escrivaninha, lavadora/secadora; caução €2000. | Internet e eletricidade a contratar, portanto não atende requisito de internet instalada sem confirmação de alternativa; duração incerta. |
| Saint-Louis — [T2 45 m²](https://www.leboncoin.fr/ad/locations/3327237159) (L44–62, L176–200) | €1000/mês com €75 de provisão, caução €1850, quarto separado, lavadora, cozinha, banheiro; início anunciado em março/2027. | Início anunciado não confirma setembro; contrato de 49 noites, internet, todos os encargos e dois postos não demonstrados. |
| Saint-Louis — [SkylineStudio](https://www.leboncoin.fr/ad/locations/3328719245) (resultado indexado) | €1400/mês anunciado, média duração sugerida. | Página individual inacessível: não admitir, verificar planta, ocupação, taxas e datas em acesso legítimo. [Outro T2 de €875](https://www.leboncoin.fr/ad/locations/3302563995) também não abriu individualmente. |
| Belfort — [FL IMMO LB0280](https://www.seloger.com/annonce/location/bourgogne-franche-comte/territoire-de-belfort-90/belfort-90000/2699S5RCTUD4) (L194–217) | T3 mobiliado de 55 m², dois quartos, cozinha, banheiro, lavadora; €600/mês sem encargos, agência €468, caução €600. | Contrato residencial, utilidades por medidores individuais, Wi-Fi, mesa e duração a confirmar. |
| Belfort — [Résidence du Parc](https://www.residenceduparc90.fr/location-appart-hotels-belfort.html) (L5–24, L120–161) | Apartamentos turísticos com quarto, cozinha, canto de trabalho e Wi-Fi; lavanderia comum. Tarifa casal €110/noite ou €550 por cinco noites, tributação anunciada à parte. | Semana comercial de cinco noites não é sete; não extrapolar a 49 noites. Solicitar tarifa contínua de média duração apenas se competitiva, incidência do tributo e dois postos. Um operador com várias portas não implica amostras independentes. |
| Thionville — [Le Petit Nid, C2L](https://www.c2limmo.fr/index.php/location-meublee-cattenom-thionville-luxembourg/nos-logements/le-petit-nid-2/) (L35–55, L93–139) | Rechecagem da unidade já existente: T2 45 m², casal, cozinha, banheiro, espaço de refeições e Wi-Fi; €1200/mês, enxoval e limpeza final anunciados incluídos. | Não é nova propriedade; pedir integral nas datas, utilidades, tributo, caução, cancelamento, lavagem e dois postos. |
| Thionville — [Résidence Franclair](https://www.alainfacina.fr/) (L24–105, L137–139) | Studios 22–28 m², €800–890/mês, Wi-Fi e lavanderia comum. | Não atende requisito de dormitório separado demonstrado; não classificar como alternativa compatível. |

## Próxima evidência e decisão

Abaixo do teto de €1400/30 noites **integral** nenhuma das 15 bases está demonstrada como comercialmente qualificada; tampouco abaixo da meta €1000/30 noites. O sinal de Mulhouse de €1924,75/49 noites (display parcial, encargos agregados incompletos) é inferior ao teto equivalente de €2286,67, mas não qualifica o custo real. Nos cinco municípios menores FIN16/17, preservar a [fila comercial](FIN17_COMMERCIAL_SUFFICIENCY_AND_QUOTE_QUEUE.md) e não repetir buscas genéricas de baixo rendimento. Prioridades adicionais para consulta não enviada: Chez Xavier (reconciliar versão), Le Petit Nid, Les Écureuils em Belfort, e operadores de Saverne que aceitam 90 dias. Saint-Louis T2/T3 residencial e Belfort LB0280 só após demonstrar contrato temporário compatível com casal e internet instalada. Não promover leads por aluguel baixo. Custo integral, disponibilidade futura e ergonomia continuam gate comercial bloqueado.

Este checkpoint cobre o inventário documental em 15/15, não encerra FIN19: faltam reprodução de logística, verificação de amostras independentes/condições, preço integral e QA do HEAD. Preserva os critérios do prompt e não altera seleção/ledger.

## Review formal — 19/12/2026

HEAD revisado: `3be90deb4d78d23339139787378c518531dc3525`. Main efetiva no review: `4472cc4be660039b75ad10b1681aca311621381a`. Comparação de árvores completas (sem truncamento): 5 caminhos FIN19, 54 caminhos alterados na main desde a baseline inicial, interseção vazia; mudanças funcionais concorrentes limitadas à revisão/orçamento italiano e testes. Planejamento/logística, dados e produtores de moradia não mudaram na main nesse intervalo. A árvore atualizada preserva a main inteira e as alterações FIN19. Contagens bilaterais 134/192 e 17/192 são histórico do prompt, sem nova execução independente do produtor nesta revisão; nenhuma alteração de logística foi realizada.

| Severidade | Achado | Correção / decisão |
|---|---|---|
| P2 — identidade | Ravissante Suite já consta nos lotes [FIN15B 18](FIN15B_B3_ROUND18_SMALL_BASES.md), [FIN16 round01](fin16_round01_opened_housing_2026_12.json) e [FIN17 round03](fin17_round03_medium_stay_operator_channels_2026_12.json). Link direto do turismo para Airbnb 649721428950564223 confirma alias; turismo declara 60 m² e Airbnb 90 m². | Manter uma ficha documental não adotável; explicitar histórico, alias e divergência. Delta é +1 ficha de catálogo, +0 nova identidade física comprovada e +0 novas cotações. |
| P2 — fonte | Ambos os links da ficha Gîtes.fr de Au Pied des Cigognes agora redirecionam a catálogo genérico (consulta 19/12), portanto não reconfirmam caução, sinal, duração ou adicionais. | Trocar link primário para o [turismo institucional individual](https://www.ot-rouffach.com/Fr/Loger/Gites-Meubles/Meuble-pied-cigognes-Nathalie-CAFFIER-f253001921.html), preservar ID e URLs históricos no texto, separar 32/33 m², faixas semanais e limpeza/roupa divergentes; campos de cotação continuam null. |
| P3 — regressão QA | Ajuste anterior verificava cancelamento da prévia, mas substituía o cancelamento inicial da confirmação simples. | Verificar ambos os cancelamentos, a prévia Antes/Depois, ausência de overflow e confirmação efetiva em ambos os checkouts. |
| P2 — integração | Main avançou 87 commits desde a baseline inicialmente usada. | Atualizar branch sem sobreposição de caminhos e reexecutar CI com a revisão italiana integrada. |

Reprodução independente dos JSONs e matriz: 132 → 133 candidatos no recorte (138 → 139 no catálogo global), exclusivamente Benfeld; 41 mensais no recorte (80 global), 20 mensais no gate documental editorial, 3 tarifas sazonais, 20 totais parciais EUR e 8 displays mensais EUR na janela exata; nenhuma observação de outra moeda nessa janela. Mercado e cotações inalterados, 0 cotações, 0 ofertas mensais no recorte com internet e workspace simultaneamente verificados. Os registros comerciais de Haguenau e Saverne diferem da baseline apenas em notas e continuam inelegíveis pelo predicado editorial, com divergências/prazo/ocupação pendentes. Nenhum valor de adoção criado. Testes reforçados para identidade, alias, campos nulos, não qualificação e consumo não adotável da pesquisa expandida.

Rechecagem pública dos registros alterados: Grand Ried L55–164 e [Airbnb](https://www.airbnb.fr/rooms/649721428950564223) L78–130 sustentam identidade, comodidades e conflito de área; turismo Rouffach L117–207 e L217–226 sustenta faixa semanal e fonte individual, não termos do antigo Gîtes.fr. [ParuVendu Haguenau](https://www.paruvendu.fr/location-vacances/ville/haguenau-67500/1281954195A1KHOFVI000) L154–179 corrobora EUR820, 76 m² e dois quartos nessa versão; [Vivaweek](https://www.vivaweek.com/fr/appartement-haguenau-bas-rhin/283813) L41–88 e L129–143 versão antiga EUR650/55 m², um quarto, sem disponibilidade; não combinar os termos. [Saverne republicação](https://www.leboncoin.fr/ad/locations/3329750313) L33–51 e L138–162 corrobora studio EUR530, 29 m² e caução EUR1000; continua inadequado pela ausência de quarto separado e internet por conta do inquilino. Reabertas amostras focalizadas Saint-Louis (ParuVendu, SeLoger, Leboncoin), Belfort (SeLoger, Résidence du Parc) e Thionville (C2L via https://www.c2limmo.fr/index.php/le-petit-nid-2/ e Franclair); mantidas como pistas não qualificadas. Sem tentativa de contato, reserva ou novo gasto.

CI do HEAD anterior à correção: 5/5 workflows aprovados (50365067078 validação Streamlit, 50365067151 FIN12B, 50365067281 FIN13, 50365067139 comparação, 50365067119 global). Nova validação do HEAD atualizado obrigatória; parecer técnico condicionado à CI e gate comercial continua aberto. Não há aprovação para adoção de preços ou exclusão automática de bases.
