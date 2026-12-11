# FIN07B — Auditoria A: inventário e prioridades
Base consultada: main após FIN07A (merge 53d8e05). Consulta dos arquivos públicos versionados em 2026-12-11. Contagens estáticas do JSON, não execução dos validadores nem cobertura efetiva do roteiro; conjuntos podem se sobrepor, não somar como observações independentes.

## Inventário reproduzível
| Arquivo em data/ (blob abreviado) | Inventário bruto | Limite |
|---|---|---|
| italy_housing_references_2027.json (b6bbab3) | 28 propriedades, 40 ofertas, 11 com início/fim, 4 status published_2027_season; 9 referências alimentação, 3 transfer, 4 transporte local | 0 disponibilidade confirmada; 11 sazonal sem ano, 13 genéricas sem ano, 4 históricas setembro, 4 antigas, 4 candidatas |
| italy_honeymoon_research_2027.json (79ab7e7) | 23 preços: 18 publicados 2026, 1 desde 2026, 1 tarifa publicada 2027, 3 horários publicados 2027 | 0 valid_for_2027=true; horário não é cotação; 11 unknown_costs |
| italy_transfer_risks_2027.json (cdcaa92) | 12 trechos, 5 amostras monetárias casal | 0 actual_2027_total_couple_eur conhecido |
| housing_quote_observations_2027.json (1caa767) | 0 quotes, 24 candidatos, 25 indicadores, 71 ofertas mensais em 34 bases | 0 available_on_dates=true, 0 mandatory_fees_complete=true, 0 internet_verified=true |
| base_city_research_expanded_2026_11.json (9c5a8bd) | 30 cidades, 22 atualizações | candidatos e indicadores não são cotação |
| rec06_base_research_2026_11.json (6acc5dc) | 418 registros de rota, 11 moradia, 4 urbano | observar escopo; tempo não comprova tarifa |
| rail_fare_observations_2027.json (b3ce654) | 0 quotes, 8 amostras de horário | não há cotação completa DATA26B |
| data26b1_fare_references_2026_11.json (0bc229c) | 45 references, 5 return_references, 27 additional_directional_references, 14 produtos, 41 lacunas, 18 verificações alternativas | todos 77 directional kind=advertised_from, direction=oneway, valid_for_2027=false; 56 observed_calendar, 14 corroborated_price, 5 divergent_price, 2 não reproduzidos |
| five_base_comparison_evidence_2026_11.json (ad2cf96) | 27 rotas, 5 grupos de moradia | legado; não agregar indiscriminadamente |
| base_city_rail_evidence_expanded_2026_11.json (8ef2743) | 11 segmentos, 2 passes | legado; não espelhar ida |
| base_destination_routes_2027.json (021b113) | 72 rotas (4 bases × 18 destinos) | validar fare_type e condições |
| outing_cost_evidence_2027.json (38eaf5d) | 73 itens, 9 planning_references | 70 unknown; 3 official_published; 18 itens por categoria local, alimentação, hotel e retorno + 1 ingresso; não representa todo catálogo ferroviário |
| city_market_observations_2026.json (ea911db) | 4 cidades, 5 referências urbanas | mercado e elegibilidade não confirmam contratação |
| grocery_weekend_evidence_2026_11.json (c5de532) | 27 produtos, 6 restaurantes fim de semana, 5 rotina, 16 despesas recorrentes, 1 passe | cesta e refeições não sobrepor |
| city_research_round2_2026.json (5d68795) | 30 referências dining, 16 coworking, 5 alternativas | revisar agregados, não assumir necessidade de coworking |
| trip.json (20ca1df) | 2 cenários, 7 referências gerais (todas seguro), 3 com preço | nenhuma cotação específica do casal; SafetyWing por pessoa/28 dias USD, duas referências secundárias 90 dias BRL; não extrapolar |

## Reaproveitamento e contratos
- Itália: italy_financial_projection.py usa italy_housing_model e italy_honeymoon_model (stay_reference, ticket_sample). Reutilizar preços, distinguir disponibilidade de publicação, taxa por noite/limite e unidade. Dados de transfer são contexto até escopo atribuído.
- Temporada: stay_financial_projection.py usa housing_finance_options/hypothesis, DATA26A, REC06, city_market e REC08. Cobrança mensal por calendário não equivale a rateio diário; separar utilidades, taxas e caução. Os 71 anúncios não são 71 cotações.
- Passeios: REC08 project_itinerary_intercity carrega rail_evidence_unified, DATA26B e B1; outing_financial_projection usa resolve_fares a montante e outing_cost_evidence. Validar por sentido/dia e agrupamento; produtos regionais são alternativas, não somas.
- Gerais: route_budget_model/official_budget_model/unified_budget mantêm referência histórica de aéreo e outros. Investigar fontes por data e escopo antes de promover referência; nenhuma conversão USD automática sem contrato explícito.
- Nenhuma mudança de ranking logístico, adoção, motor ou dados nesta etapa.

## Fila de pesquisa, por materialidade
P0 Itália: Roma (10 propriedades), Maiori (3), Minori (5), Nápoles (1), Salerno (1), Amalfi (5), Positano (3 como opção); buscar tarifa de casal setembro com datas e encargos, transfer FCO/saída NAP atribuível, trem Roma–Salerno/Nápoles e costa; atrações selecionáveis sem preço, alimentação completa. Aproveitar preços de entradas já documentados. Não inventar reserva nem disponibilidade.
P0 Moradia: Metz 3, Mulhouse 6, Sélestat 2, Saverne 2 ofertas mensais. Sélestat e Saverne têm mínimos/máximos desconhecidos nos quatro anúncios; três têm ocupação incerta. Saverne T2 tem versões conflitantes. Primeiro verificar esses anúncios e condições de 55–65 noites; buscar alternativas apenas quando necessário. Não escolher €490/€530 como custo garantido. Depois ampliar às bases elegíveis com lacunas.
P0 Aéreo/seguro: buscar janela ida/volta e trecho Itália–base com bagagem, total casal e condições; seguro por duração/idade elegível, repatriação e exclusões, sem usar preços de 28/90 dias como cotação exata.
P1 Passeios: priorizar destinos selecionáveis e bases de interesse; procurar tarifa regular nos dois sentidos, última milha e pernoites quando aplicáveis; não repetir 77 preços desde existentes.
P1 Rotina: completar cesta, refeições, utilidades/consumo não cobertos; compras iniciais e lavanderia somente por necessidade e frequência explícitas.

## Gate A
Inventário estático registrado. Revisão de elegibilidade em execução real, baseline de cobertura por roteiro e CI ainda pendentes. Não declarar A concluída nem substituir preços até validar adaptadores e fixture. Próxima ação: teste reprodutível de baseline e pesquisa por lacuna, preservando nulos e fontes. Nenhuma coleta externa realizada neste incremento.

## Primeira rodada de pesquisa — 11/12/2026
- Roma: Quodlibet publica tabela indicativa 2027 de EUR 175 e 255 por quarto/noite em períodos diferentes, com café. Preservada no catálogo como contexto, sem seleção automática. Nápoles: Marina Mergellina publica EUR 54–74 conforme duração e café; temporada não informada. Hotel Europa Minori: EUR 80 em setembro corroborado; divergência entre taxa anunciada pelo hotel e referência municipal permanece pendente.
- Atrações: Museu do Papel de Amalfi EUR 4,50/adulto, ingresso padrão; Castel Sant'Angelo EUR 18 para interior opcional; Villa Romana Minori EUR 6 anunciado, mas fechamento temporário continua informado. Apenas ingresso padrão selecionado pode entrar automaticamente.
- Mobilidade: Fiumicino–Roma zona tarifária EUR 55/veículo; COSTIERASITA EUR 10/pessoa/24h. Alternativas, não acumular com serviços concorrentes. Fontes, unidades, condições e ressalvas nos catálogos canônicos alterados.
- Reconferências de moradia: Sélestat PAP r466201682 EUR 790/mês, EUR 1.300 caução; Saverne T2 3240749474 continua pausado e divergente; Saverne studio 3315725818 EUR 530/mês, EUR 1.000 caução. Nenhum contrato para o período confirmado.
- TER oficial publica EUR 5,60 com Carte Fluo nos dois sentidos Sélestat–Strasbourg e EUR 5,80 nos dois sentidos Saverne–Strasbourg. Não registrar como tarifa normal; o contrato DATA26B1 ainda não aceita tarifa condicional desse tipo. Fontes: https://www.ter.sncf.com/grand-est/trajet-selestat-strasbourg e https://www.ter.sncf.com/grand-est/trajet-saverne-strasbourg, páginas inversas equivalentes.
- Aéreo: easyJet anuncia Nápoles–Basel em setembro 2027 a partir de GBP 26,71, sem bagagem ou dia específico; fonte https://www.easyjet.com/en/cheap-flights/Naples/Basel-Mulhouse-Freiburg. Não é cotação do casal. Ofertas TAP/Lufthansa para outros meses e seguros curtos não são compatíveis com o roteiro. Sem atualização automática dessas despesas.
- Testes novos de qualificação e cobertura pública reutilizam as fixtures FIN07A. Checkout local indisponível por DNS; execução CI necessária. Nenhum gate encerrado.

## Complemento de passeios e limites
- Colmar: Alsa+ individual 24h EUR 4,60/pessoa (EUR 9,20/casal) ou grupo fim de semana/feriado EUR 7,20, até meia-noite. Mulhouse: Soléa 24h EUR 4,60/pessoa (EUR 9,20/casal). Três alternativas adicionadas a planning_references em outing_cost_evidence_2027.json, com condições e fonte; não assumir uso nem acumular passes. Fontes: https://www.trace-colmar.fr/acheter/titres-de-transport/billets-et-abonnements/ e https://www.solea.info/titres-tarifs/ticket-24h.
- Retornos TER verificados separadamente nas páginas https://www.ter.sncf.com/grand-est/trajet-strasbourg-selestat e https://www.ter.sncf.com/grand-est/trajet-strasbourg-saverne. Carte Fluo exige condições de elegibilidade e arredondamento; não inferir tarifa integral exata por multiplicação. Fonte: https://www.ter.sncf.com/grand-est/tarifs-cartes/cartes-reduction/carte-fluo. Não há nova cotação integral de ida e volta.
- Incremento: 2 novas propriedades, 4 ofertas de hospedagem italiana, 3 entradas de atrações qualificadas (1 padrão e 2 condicionais), 1 passe italiano, 2 referências de transfer, 3 anúncios mensais reconferidos, 3 alternativas urbanas de passeios. Nenhuma disponibilidade garantida ou cotação completa do casal adicionada.
- Gates pendentes: executar testes de qualificação, confirmar cobertura efetiva e reconciliação, revisar tarifas regulares, moradia integral, aéreo/seguro e alimentação. PR permanece draft; não interpretar a rodada como encerramento da FIN07B.

## Rodada B2 — orçamento de lua de mel confortável
Orientação do usuário: conforto superior à temporada de dois meses; perfis e quantidades separados. Reaproveitados os três perfis alimentares ITA03/FIN03B. Sem modificação da cesta francesa, câmbio, metas ou decisões adotadas.

### Cesta equilibrada revisada (casal/dia)
| Componente | Antes EUR | Novo EUR | Composição editorial |
|---|---:|---:|---|
| Café da manhã | 16 | 20 | Dois menus italianos de 10, Bar del Cinque; só dias não cobertos pelo hotel |
| Almoço | 36 | 39 | Duas massas de 16, água de 3, dois serviços de 2, Da Massi |
| Jantar | 55 | 78 | Entrada compartilhada de 13, dois peixes de 22, duas sobremesas de 7, água de 3, dois serviços de 2, Da Massi |
| Cafés/bebidas fora das refeições | 16 | 14 | Dois cappuccinos e dois refrigerantes de 3,50, Da Massi |
| Total antes de cafés incluídos | 123 | 151 | Não é cotação nem média de todas as cidades |

Fontes consultadas 11/12/2026: https://www.bardelcinque.it/ (menu café, linhas 31–60); https://ristorantedamassi.com/menu/ (entradas, massas, peixe, sobremesa, água e serviço); https://ristoranteconsolini.it/menu/ (pratos de 14–30 e sobremesa de 7, exemplos de restaurante com terraço); https://santalucia.b-orders.top/m/fVwdYVL23u (Garum, acessado pelo menu do site https://www.restaurantgarumamalficoast.com/; exemplo entrada 22 + dois atuns 26 + duas sobremesas 10 = 94, antes de bebidas/serviço). Menu degustação Garum 50/pessoa já existente, alternativa ao jantar. Não adicionar refeição completa duas vezes. Cesta equilibrada é uma hipótese documental para Roma, extrapolada editorialmente para dias de férias, não média representativa da costa. O jantar Garum demonstra possibilidade de gasto maior; perfil confortável permanece hipótese a revisar com mais menus.

### Hospedagem
Reconferidos https://quodlibetroma.com/rome-bed-breakfast-rates-html/our-rates/ (tarifa indicativa 2027 EUR 255/noite em 09/09–03/11, café incluído, taxa municipal excluída), https://www.edencusmano.it/tariffe/ (EUR 110/noite em alta temporada 01/05–15/09 sem ano, café incluído, localização Portuense), https://www.pensionerealemaiori.it/en/services.html (setembro 2026 EUR 180 dupla / 190 vista mar, café, ar-condicionado e janelas acústicas, mínimo fim de semana). Não classificar apenas por preço; comparar localização, serviços, condições e sazonalidade. Como ilustração não adotada, quatro noites em Quodlibet + cinco em Pensione Reale vista mar = EUR 1.970 apenas de quartos; combina tabela indicativa 2027 e histórico 2026, não cotação e não soma ao subtotal automático. A projeção mantém a referência pontual anterior quando disponível, agora explicitamente parcial se houver alternativa indicativa, com alerta de adequação ao conforto. A representação de alternativas de hospedagem no cenário central, por perfil, ainda precisa ser concluída. Não escolher preço caro nem barato automaticamente por si só.

### Verificação
Novos testes de cesta, dedução de café, escala 10/12/15 dias e provenance. Exemplo fixture 10 dias, 4 cafés incluídos, EUR 1.430 × 6,30 = BRL 9.009 (antes BRL 7.345,80); diferença BRL 1.663,20 exclusivamente na alimentação. Valores aritméticos esperados, não resultado de CI. HEAD anterior 71ffd1c: benchmark e visual QA passaram, Validate cancelada com novos commits; gate atual ainda não aprovado.

## Rodada B3 — bebidas e margem prudencial exclusiva da Itália
Orientação adicional do usuário: planejar para comer e beber bem; explicitar preço pesquisado/hipótese e valor destinado à segurança. Nova consulta em 11/12/2026: https://ristorantedamassi.com/vini/ (taça EUR 6,50; Chianti Classico EUR 26; Montepulciano EUR 29; Chianti Riserva EUR 39; página atual, versões anteriores podem divergir); https://ristorantedamassi.com/menu/ (cardápio e bebidas, serviço EUR 2/pessoa). O perfil equilibrado passa de EUR 151 para EUR 180/casal/dia, pois inclui EUR 29 de verba opcional de bebidas no jantar. O perfil confortável de EUR 184 passa a EUR 223/dia, com EUR 39 de verba opcional. Não é indicação de consumo nem média de mercado; refeições/quantidades são hipóteses ilustrativas, preços são referências publicadas. A cesta da temporada permanece intacta.

Margem inicial: 20% editorial, não estatística, somente sobre parcelas quantificadas da estimativa automática italiana (excluída outra provisão); arredondada em BRL uma única vez, com linha própria italy_contingency no ledger. Normalização mantém os oito escopos originais e admite percentual inteiro 0–100; nenhum preço unitário é alterado. O cálculo total e a composição reconciliam base + margem. A cobertura não muda, nulos permanecem nulos e valores históricos/manuais/adotados não recebem acréscimo automático. Reserva geral e caução não entram na base; não alterar persistência. Resumo de orçamento mostra base fundamentada e margem explicitamente. A margem não representa garantia de suficiência nem substitui pesquisa de itens ausentes.

Exemplo aritmético, exclusivamente alimentação, 4 cafés incluídos e EUR/BRL 6,30: 10 dias BRL 10.836 + margem proporcional BRL 2.167,20 = BRL 13.003,20; 12 dias BRL 13.104 + BRL 2.620,80 = BRL 15.724,80; 15 dias BRL 16.506 + BRL 3.301,20 = BRL 19.807,20. A margem real do aplicativo é calculada uma vez sobre todas as parcelas elegíveis, não por categoria. Não somar esses exemplos novamente.

Testes acrescentados para margem única, cobertura preservada, reserva geral inalterada, total e agrupamento reconciliados, percentual inválido e ausência de mutação; atualização das expectativas alimentares. CI anterior: benchmark e QA visual aprovados no HEAD a1f6f59, Validate ainda não concluída no momento da revisão. Novo HEAD requer validação integral. Hospedagem representativa por perfil, lacunas de transporte e restantes etapas B–E permanecem pendentes; manter draft.
