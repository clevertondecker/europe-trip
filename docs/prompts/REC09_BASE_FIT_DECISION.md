# REC09 — Adequação global e custo-benefício da cidade-base

Status: planejamento para review. Baseline main 4602733. Implementação depende dos contratos aprovados de REC07 e REC08. Não antecipar critérios sem validar esses resultados.

## Objetivo

Ajudar a decidir onde morar e trabalhar remotamente durante aproximadamente dois meses para conhecer os destinos selecionados. Integrar evidências logísticas, econômicas e qualidade da estadia, com vantagens, desvantagens e incertezas explícitas. Não criar nota 0–100, pesos arbitrários ou ranking global. Uma cidade pode ser melhor em uma dimensão e pior em outra.

## Reutilização

Consumir a projeção logística REC07 (mesmos destinos, prioridades, grupos comparáveis, locais, outras modalidades, cobertura, pares e limites) e econômica REC08 (cesta equivalente, componentes, custo/caixa, margem hipotética, lacunas). Reutilizar ux124_city_profile_model/UI, ux105_base_city_context, rec05_priority_research_model/UI, data26a, base_research_expanded_model, city_market, ux132c2_living_coverage_model e rec04_candidate_capabilities. Não duplicar roteamento, orçamento, pesquisa, validação de fontes ou estados de UI. Nova composição mínima em modelo existente/adapter puro somente se necessário e com consumidor real. Confirmar main atual e dependências DATA27/UX134; não alterar TripPlan.BASES.

## Dimensões e política

1. Logística: aproveitar as explicações verificadas de REC07, tempos e cobertura sobre mesmo subconjunto, imperdíveis, conexões locais/multimodais, frequência/retorno e última milha apenas quando documentadas. Não reclassificar métricas históricas como 2027.
2. Economia: usar cenário REC08 na mesma janela e cesta, custos do casal, caixa/caução, estimativas e margem sob hipóteses. Se incompleto, não afirmar cidade mais barata, cabe no orçamento ou melhor custo-benefício. Comparar componentes equivalentes e intervalos; sem total artificial.
3. Estadia/trabalho remoto: internet anunciada vs medida (upload/download, data e fonte, estabilidade), espaço de trabalho, mobiliário, ruído/ergonomia, localização/acesso à estação, supermercados e serviços, condições de aluguel e disponibilidade para casal nas datas. Separar evidência do imóvel e indicador urbano, não transferir internet de um imóvel a toda cidade. Condições legais/contratuais ou permissão de trabalhar, se material, exigem fonte oficial e confirmação individual; não inferir pela nacionalidade ou por catálogo. Preservar pesquisa histórica. Desconhecido não é inadequado.
4. Decisão explicável: comparar alternativas em dimensões equivalentes. Expor "vantagem logística demonstrada", "menor custo no cenário comparável", "condições de estadia documentadas" e "alternativas promissoras com pendências" sem hierarquia artificial. Identificar trade-off ("X tem menores tempos neste conjunto, Y tem menor custo neste cenário") com nomes, diferenças, bases de comparação e lacunas. Só apresentar vantagem de equilíbrio/dominância quando as mesmas dimensões essenciais têm dados comparáveis, nenhuma é pior e pelo menos uma é melhor, com direções e intervalos coerentes; não tratar local, desconhecido ou categoria qualitativa não ordenável como número. Se dados/intervalos não decidirem, assumir decisão inconclusiva e mostrar alternativas. Não escolher vencedor por número de evidências, contagem de vitórias, elegibilidade técnica ou prioridade fictícia. Preferências explícitas do usuário (ex.: limite de custo ou exigência de internet medida) podem funcionar como filtros transparentes, nunca imputadas ou salvas sem ação; se dados insuficientes, marcar pendente, não excluir silenciosamente.
5. Pesquisa orientada à decisão: aproveitar REC05 para listar poucas lacunas que distinguem alternativas (imperdível sem retorno, cotação comparável, internet, custos importantes). Não inventar dados; fontes, datas, unidades e condições. Nenhuma nova pesquisa generalizada ou score só para preencher.

## UX

Manter jornada Explorar → Comparar bases → Conhecer cidade/Consultor → Planejar/Orçamento. Reutilizar comparação existente com resumo de três dimensões e "O que pesa na decisão" concreto. Por base, 1 vantagem e 1 limitação material, detalhes existentes para pares, custos e fontes. Mostrar "Dados insuficientes para recomendar uma base definitiva" quando apropriado. Não criar quarta navegação, tela de ranking, controles redundantes ou duplicar card completo. Comparar mesmo conjunto de destinos e mesma hipótese financeira; disponibilizar alternativas exploratórias sem declarar inferioridade por falta de integração. Aplicação de base ao roteiro exige fluxo atual de confirmação e validação; sem modificar plano, orçamento, wishlist ou estudos ao consultar.

## Cenário e aceite

Rodar o mesmo escopo REC07 dos 11 destinos com 2 adultos/59 noites e teto de R$70 mil como exemplo explicitamente hipotético, usando premissas atuais do app quando disponíveis. Apresentar Mulhouse, Strasbourg, Colmar, Belfort, Freiburg e as demais prioritárias com evidência, não ranking fixo. Testar caso de base mais rápida porém mais cara, mais barata com internet não medida, base local sem vantagem ampla, ausência de retorno/tarifa, diferença de cobertura, intervalos sobrepostos, dominância somente quando completa, empates e preferências/filtros. Validar que mudar prioridade/escopo recalcula justificativas e não altera orçamento oficial. Testes de unidade, AppTest, paridade das projeções REC07/08, UX127, CHOICE/SCOPE/DRAFT, wishlist, TripPlan, navegação/consultor/handoff, snapshots e contratos. CI completa e QA visual desktop/mobile/teclado; reportar qualquer limitação. Não alegar avaliação global definitiva sem dados. Não fazer merge da implementação sem autorização.

## Fora de escopo

Motor global novo, pesos/nota, recomendações de compra/reserva, alterações da política de viagem, multi-base ou múltiplos roteiros, expansão de BASES, mudança do orçamento oficial, pesquisa sem proveniência.

## Implementação incremental

REC09 é um adapter read-only: recebe a recomendação REC07 já calculada na jornada e a projeção REC08 reutilizada na aba financeira, sem recomputar preços ou criar outra nota. Resumo na Minha comparação, detalhe por par e fontes de imóveis/coworking, amostra REC05 por dimensão e base. Hipóteses somente se contexto REC08 corresponder ao plano/identidade/escopo; alterações não persistem no plano. Relações monetárias distinguem intervalo estritamente menor, maior, empate e sobreposição. Trade-off só para par explícito e custo completo documental equivalente ou hipótese completa; não transforma tempo mínimo em viabilidade integral. Nenhum contrato atual fornece prontidão integral verificável de trabalho remoto de duas pessoas e logística completa; resultado global permanece inconclusivo, sem dominância inventada. Preferências continuam na wishlist e nas hipóteses REC08; nenhum filtro adicional de elegibilidade ou preço introduzido. Dependência temporária do HEAD REC08 7274aa2 enquanto CI executa; revalidar branch após squash merge de REC08. QA visual pendente.

### Integração pós-merge REC08

A branch foi sincronizada com main 2b111c8 (REC08 aprovado e mergeado), mantendo o diff REC09 isolado. O resumo mostra faixa de amostras mensais heterogêneas quando ainda não há custo integral, sem sugerir adotar menor anúncio. Diferenças econômicas parciais permanecem limitadas às rubricas equivalentes já calculadas pelo REC08; trade-off de custo completo só com cesta completa. AppTest da jornada real de 11 destinos agora exige a síntese REC09 sem fallback e confirma preservação do estado. Nenhum novo filtro, nova página ou escolha automática da base.

## Revisão incremental de df389e2

Vantagens direcionadas por dimensão e diferença de tempo REC07 explicitam conclusões parciais, sem dominância. Decisão definitiva, recommended_base e balanced_advantage continuam indisponíveis sem evidências equivalentes de retorno, estadia e trabalho remoto. REC05 admite planned_only apenas na ordenação editorial de pesquisa e não altera a wishlist. Modalidade integral não ferroviária evita pesquisa de mínimo ferroviário; modalidade inconclusiva pede revisão do modo. REC09 lê as hipóteses após o editor REC08, em container reservado na posição original. Contexto local UX105 reutilizado por ID. CI e QA visual deste incremento precisam de validação própria.
