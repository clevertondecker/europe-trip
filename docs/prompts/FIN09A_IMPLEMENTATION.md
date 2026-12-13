# FIN09A — Alimentação realista: férias, lua de mel e Work Anywhere

Atue como Staff Software Engineer, especialista em Python, planejamento financeiro de viagens, qualidade de dados e UX pragmática.

## Objetivo e contexto

Implemente o primeiro incremento da FIN09 no Europe Trip, partindo da main que já contém a FIN08 (merge ec07eeb ou posterior). O casal viajará em setembro de 2027, com 15 dias de lua de mel confortável na Itália, 30–50 dias na França, cerca de 15 dias de férias francesas e o restante em Work Anywhere. A meta de R$80 mil é comparativa, não um limite para a pesquisa.

O objetivo é estimar quanto custa comer e beber bem de forma realista, distinguindo períodos e evitando tanto o excesso de refeições especiais quanto a subestimação do consumo. Não implemente FIN09B (turismo completo), C (duração) ou D (reserva global) neste incremento.

## 1. Auditoria antes de alterar

- Inspecione stay_financial_projection.py (_food, stay_financial_scope, researched_stay_estimate), city_market.py e o catálogo FIN06C1 de cesta e cardápios; italy_financial_projection.py e data/italy_housing_references_2027.json (food_profiles, food_profile_components); finance_lifestyle.py (FRENCH_BUDGET); unified_budget.py, budget_composition_model.py, route_budget_model.py e financial_dashboard_model.py.
- Trace o fluxo do produtor ao ledger e às telas de Orçamento, Simulações, Planejamento, Cotações e Comparar bases quando aplicável. Verifique origem, cobertura, unidade, FX, escopo e precedência de valores manuais/adotados.
- Confirme as referências atuais: França, duas refeições fora por semana, principalmente pratos principais; Itália, econômico EUR78/dia e equilibrado EUR180/dia por casal, incluindo jantar de EUR107. Calcule o baseline no código, incluindo café da manhã coberto, antes de alterar.
- Verifique como outing_financial_projection.py e os suplementos existentes contabilizam alimentação e como datas atribuídas e visitas não datadas influenciam o orçamento. Documente o que já está coberto e o que ficará para FIN09B.

## 2. Pesquisa de mercado

Pesquise preços publicados recentes e rastreáveis, não estimativas produzidas para caber na meta. Priorize cardápios diretos, supermercados com preços e unidades, operadores locais e experiências recentes de viajantes apenas como corroboração.

França: priorize Sélestat, Colmar, Metz, Strasbourg, Mulhouse e bases menores já cadastradas (Haguenau e Saverne se útil). Busque alternativas de supermercado, padaria/café, almoço simples, jantar tradicional, bebidas, sobremesas e lanches. Itália: Roma, Maiori/Minori/Costa Amalfitana, Salerno e Nápoles conforme roteiro existente, com referências de pizzaria/trattoria, refeições simples e jantares especiais. Não extrapole um restaurante caro para todas as refeições nem preços de uma região barata para toda a costa.

Registre URL, data da consulta e vigência/publicação quando disponíveis, local, moeda, unidade (pessoa/casal, item/kg/refeição), composição, serviço/coperto, bebidas, café da manhã, promoções/condições e limitações. Diferencie preços observados em 2026, publicados para 2027 e premissas editoriais. Não invente dados nem exija disponibilidade de preços exatos de 2027. Procure diversidade suficiente para sustentar valores centrais e dispersão; não use quantidade fixa de anúncios como meta. Reutilize os catálogos existentes, deduplique e documente fontes rejeitadas quando relevante.

## 3. França — férias versus Work Anywhere

Reutilize vacation_days, italy_days, setup_days e total_days. Derive os dias franceses de férias e trabalho com a semântica real do plano. Para o cenário público, 30 dias de férias consecutivas = 15 Itália + 15 França; instalação faz parte desses 15 dias franceses (ou é explicitamente discriminada dentro deles), não adicione férias fictícias. Os dias remotos são dias corridos e incluem fins de semana, não dias úteis trabalhados.

Utilize frequências agregadas, por exemplo refeições domésticas, almoços fora, jantares simples/especiais, café/lanches/bebidas; estabeleça frequências plausíveis e explícitas para férias e rotina remota. Não presuma almoço e jantar fora todos os dias de férias nem somente dois pratos principais semanais para todos os perfis. Supermercado deve cobrir consumo doméstico proporcional, itens básicos e higiene, sem acumular compra inicial com consumo repetido. Refeições externas devem incluir complementos realistas e reduzir a parcela doméstica substituída, não eliminar supermercado inteiro. Evite duplicar café ou bebida já incluídos em refeições.

Reutilize as rubricas groceries e dining. Valorize o consumo do casal, com um valor central monetário por rubrica. Se não houver cardápio local comparável, use proxy regional identificado com justificativa e confiança reduzida, quando compatível; não trate ausência de evidência como consumo zero nem faça o fallback histórico parecer cotação. Preserve alimentação manual/adotada. Não aplique preços franceses a bases estrangeiras sem evidência apropriada.

## 4. Itália — lua de mel confortável sem luxo

Revise os perfis econômico, equilibrado e confortável, mantendo a identidade das variantes existentes. Para o equilibrado, use uma composição representativa de cafés, almoços simples e jantares alternando opções tradicionais e especiais, incluindo vinho/bebidas de forma plausível. Explique a frequência dos jantares especiais e derive o valor por casal a partir dos cardápios. Não fixe antecipadamente uma diária intermediária nem reduza preços para atingir R$80 mil. Preserve o confortável como padrão superior sem luxo excessivo.

Desconte apenas cafés da manhã efetivamente incluídos pela hospedagem; verifique dias/noites e não desconte duas vezes. Inclua coperto/serviço quando aplicável. Preserve a seleção e os custos de hospedagem FIN08, atrações, transportes e margens existentes. Se necessário, altere a composição dos perfis no catálogo existente e o produtor italiano, sem criar um motor paralelo.

## 5. Integração e fronteira com FIN09B

Defina explicitamente a responsabilidade da alimentação de rotina versus passeios. Reserve uma base de consumo para todos os dias, inclusive visitas ainda não datadas, e não some a mesma refeição quando já existir suplemento de passeio. Quando houver despesa de alimentação fora da rotina já atribuída, concilie a parcela substituída no mecanismo existente, sem remover alimentação de um dia inteiro indiscriminadamente. Preserve visitas não datadas e sinalize o diferencial ainda pendente (especialmente países mais caros e pernoites). Deixe a estimativa incremental completa de passeios, tarifas ferroviárias e transporte urbano no destino para FIN09B. Não reabra a matriz logística.

Preserve amount_brl, ledger canônico, valores individuais, escolhas manuais, hipóteses adotadas, persistência e contratos dos consumidores. Se férias/instalação precisarem participar do escopo/cache de estimativa, faça a menor alteração compatível, testando validação de escopo e compatibilidade de registros antigos; não amplie o modelo do plano. Meta financeira só entra depois do cálculo. Faixas de alimentação podem ser apresentadas como informação complementar e fontes de incerteza, nunca como nova despesa. Não crie aba, configuração por dia, catálogo redundante ou novo ledger.

## 6. Testes e replay

- Teste frequências, férias/Work Anywhere, limites, unidade casal/pessoa, cafés incluídos, ausência de fonte, preço regional proxy, higiene, FX, alimentação durante visitas datadas e não datadas, ausência de dupla contagem, manual/adotado, e revalidação do escopo quando férias ou duração mudam.
- Teste que o mesmo plano com mais dias de férias (sem mudar outras variáveis) reflete o maior consumo turístico quando a premissa de consumo assim determina. Verifique coerência dos perfis italianos e que diminuir duração remota não diminui os 15 dias de férias nem cancela visitas selecionadas.
- Execute replay público a partir do cenário FIN08: 15 dias Itália (5 Roma, 8 Maiori, 1 Nápoles = 14 noites), 50 dias França, 30 férias totais, EUR6,30/CHF7,10; mesma base e destinos para comparar antes/depois. Repita nas cinco finalistas quando possível. Mostre valores por rubrica, por dia/período do casal e impacto no total canônico, distinguindo parcelas ausentes.
- Avalie 40, 35 e 30 dias na França em teste do produtor de consumo ou fixture isolada, preservando 15 dias de férias francesas e reduzindo apenas o remoto. Não force planos inválidos pelo contrato atual de 65–75 dias: a flexibilização integrada é FIN09C. Identifique claramente o que foi simulação isolada versus replay completo.
- Use as referências independentes do usuário (15 dias Itália R$9–15 mil de alimentação; 30 dias França R$3–4 mil supermercado e R$6–9 mil restaurantes/cafés, EUR6,30) apenas para plausibilidade; explique desvios com evidências e hipóteses, não hardcode essas faixas.
- Rode testes unitários, integração, paridade de Orçamento/Simulações/Planejamento/Cotações e regressões visuais relevantes. Revise diffs, corrija falhas, registre o HEAD e resultados da CI. Não afirme validação de testes não executados.

## 7. Entregáveis e critério de encerramento

Documente auditoria, fontes e vigência, frequências, valores por pessoa/casal, premissas e limitações, tabela de alimentação antes/depois para os períodos, efeito no orçamento canônico e sensibilidade cambial. Indique claramente pendências que pertencem à FIN09B/C/D, inclusive reserva conservadora global.

O sucesso é fornecer uma estimativa de alimentação útil e justificável, não quantidade de cardápios ou precisão em centavos. Mantenha o PR em draft durante implementação e revisão; não altere o roteiro privado nem faça merge automático. Comece pela auditoria, pesquise, implemente no branch, teste, revise e corrija; não abra PRs adicionais sem necessidade concreta.
