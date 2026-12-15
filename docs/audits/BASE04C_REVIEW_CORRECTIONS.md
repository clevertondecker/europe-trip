# BASE04C — resposta ao review formal 6351937425

Review ancorado no HEAD 609c42d; correções em escopo de auditoria, sem alterações de produtores financeiros, dados oficiais, planos, capacidades ou persistência. Nenhuma promoção. Sem TinyFish.

| Achado | Correção | Verificação |
|---|---|---|
| P1 produtor incompleto | Inventário chama housing_planning_summary para dez bases e cinco janelas, comparando bases existentes antes/depois. Conserva planning_housing_reference como etapa ordinária distinta. | Teste do proxy Châtenois 50968714, 29 noites, EUR1339,30 incluindo EUR71,94 de tributo; EUR1267,36 líquido de tributo. Caução, contas e demais taxas desconhecidas, sem faixa integral. Sem extrapolação para 34–49 noites. Resultado depende da execução CI. |
| P1 comparação insuficiente | REC08 project_economics e FIN08 compare_rent_transport, mesmas cinco visitas hipotéticas sem datas atribuídas, mesmas janelas e FX, dois lotes respeitando máximo de cinco bases; comparadoras Colmar/Sélestat comuns. | 10 pares candidata × comparadora por janela, 50 pares ao total; artefato mantém componentes documentados/missing, destinos com referência bilateral/omitidos e motivo de moradia incomparável. Nenhuma imputação ou economia líquida. |
| P2 proveniência | Manifesto mínimo de 10 pistas materiais de lotes 5/9/10, IDs/canais, unidades, aliases, flags, motivos, linhas e hashes Git dos documentos. Classificação manual explícita, não contagem de imóveis. | Testes de divergência município/unidade/preço/promoção, validação das linhas e hashes. Não representa recaptura de todas as fontes. |
| P2 validação | Workflow roda em cada push do branch e executa replays independentes FIN08/FIN13 mais regressões selecionadas. | CI final pendente de confirmação no novo HEAD; não inferir aprovação de commits anteriores. |

## Escopo comparável e limitações

A matriz econômica é produzida pelos contratos canônicos em uma fixture pública com entrada 23/09/2027, duas pessoas, 29/34/39/44/49 noites e visitas hipotéticas a Strasbourg, Mulhouse, Basel, Nancy e Paris. Não é wishlist nem roteiro particular. A escolha de visitas sem atribuição de datas impede assumir bilhete operacional, calendário e elegibilidade de passe. As tarifas com Carte Fluo e os passes de lotes anteriores ficam como referências condicionais de pesquisa, não são injetados em LOG01D/FIN07A nem multiplicados para uma cesta; o seletor FIN07A rejeita descontos presumidos. O artefato distingue referências históricas, cobertura documentada, custo parcial e inexistência de total comparável. As transferências seguem sem preço integral; diferenças completas e economia líquida nulas. Os valores canônicos de moradia podem estar em BRL, com FX de referência do projeto, sem converter indevidamente o display mensal em valor para janelas longas.

A observação de Châtenois pode ter valor de planejamento parcial sem ser cotação nem demonstrar superioridade. As candidatas permanecem bloqueadas por falta de evidência comparável e autorização individual. A matriz ROUND10 é snapshot manual de pesquisa; gates do inventário explicitamente rotulados como parecer manual, não elegibilidade calculada.

## Cobertura de regressões

O workflow usa testes originais FIN08/FIN13 (5 + 25 casos) em worktrees independentes, exige igualdade integral e preserva artefatos. Adicionalmente roda:
- test_fin08_base_tradeoff: escopo compartilhado, ausência de vencedor e AppTest de consulta.
- test_fin09c_duration: variação de duração e limites do checkout.
- test_fin10b_group_financial, test_fin11c_integrated_audit: passeios/grupos e reconciliação do ledger.
- test_fin12a_bound_quotes, test_fin12a_fare_invalidation, test_fin12b_review_flow: adoções, invalidação, revisão e fluxo de alteração.
- test_base04b_research_comparison: isolamento da comparação de pesquisa.

CI geral e QA visual de comparação são gates adicionais. O benchmark FIN13 original é executado no módulo de replay; verificar logs/artefato antes de afirmar resultados. Não há nova UI, persistência ou seleção oficial neste branch: capturas de uma nova experiência de habilitação e benchmark dessa experiência não são aplicáveis enquanto o gate de promoção permanecer fechado. Capturas existentes devem ser verificadas no novo HEAD, sem confundir workflow verde com inspeção humana. Eventuais lacunas de cobertura de transferência/Itália/persistência ainda devem ser inventariadas na revisão final; não certificar escopo completo de promoção.

## Disposição
Correções implementadas; execução e parecer final pendentes. Preservar Colmar, nenhuma candidata habilitada. Se a insuficiência persistir após a validação, solicitar aceite explícito de encerramento parcial, sem repetir pesquisa genérica.
