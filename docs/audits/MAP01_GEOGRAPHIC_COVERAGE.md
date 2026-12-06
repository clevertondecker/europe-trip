# MAP01 — Unificação da cobertura geográfica (06/12/2026)

Problema: o mapa geral combina trip.json, itinerary_options_2027.json e attractions_2027.json, deixando destinos válidos de descoberta e planejamento sem ponto. O catálogo histórico tem 26 identidades. A união documental do catálogo global aponta 69 identidades, com 43 pontos adicionais: 38 reaproveitados e cinco pesquisados. A CI verifica a cobertura do catálogo real, não uma quantidade congelada.

## Implementação
- Projeção somente do mapa; não alterar TripPlan, wishlist, catálogo ferroviário, preços ou elegibilidade.
- Preservar os 26 pontos históricos, seus IDs, classificação e geometria.
- Usar as fontes existentes exploration, TRIP01, DATA23, BASE03A/B antes do pequeno complemento MAP01.
- Novos pontos somente para IDs de descoberta explícitos e país coincidente; nenhuma inferência por nome ou geocoding em runtime.
- Novas cidades-base cadastradas aparecem como em pesquisa, sem implicar recomendação.
- Fontes de coordenadas aproximadas são acessíveis; Pompeia é o sítio arqueológico, não estação/entrada.
- Avisos residuais informam os nomes dos destinos sem ponto.
- Testes de cobertura integral, ausência de duplicatas, preservação histórica, filtro de etapa, fonte, e falha segura.
- Validação de navegador e CI pendentes; sem alteração de persistência.

## Fontes novas
GeoNames: Ravello 3169562, Pompeii 3170336, Saumur 2975758, Saint-Malo 2978640 (Ille-et-Vilaine), Dinan 3021356 (Côtes-d'Armor). Dinan homônimo em Crozon foi descartado. Consulte o registro JSON para links e escopo.

## Correções do review
- Papéis independentes, com classificação histórica preservada como cor; cadastro oficial de bases determina o filtro e contador, inclusive para Colmar/Freiburg. Candidatas italianas de hospedagem não entram no total europeu.
- Mapa contextual usa o mesmo catálogo e as mesmas coordenadas do geral, inclusive com dados live quando fornecidos pelo app; recorte e papéis do contexto continuam independentes.
- URLs GeoNames individuais de Saint-Malo e Dinan conferidas. Coordenada (0,0) rejeitada.
- Teste AppTest do mapa real e teste de paridade das coordenadas dos dois mapas. CI e validação no navegador pendentes.
