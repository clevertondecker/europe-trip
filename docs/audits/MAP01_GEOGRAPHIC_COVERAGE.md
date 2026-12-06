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
GeoNames: Ravello 3169562, Pompeii 3170336, Saumur 2975758, Saint-Malo (Ille-et-Vilaine) na busca Breizh, Dinan (Côtes-d'Armor) na busca an Arvor. Dinan homônimo em Crozon foi descartado. Consulte o registro JSON para links e escopo.
