# BASE03A — Expandir planejamento para as 20 cidades francesas

PR dependente de BASE02 (#340, HEAD d0c3da7). A política explícita TripPlan admite exatamente as 20 cidades francesas da pesquisa vigente (16 do snapshot de 30 e quatro DATA23). As 14 estrangeiras continuam exploratórias; nenhum novo país ou destino adicionado.

A identidade de origem não depende de existir como destino no catálogo de atrações. base_place reutiliza identidade e coordenadas já catalogadas (atrações, exploração, DATA23); coordenadas não encontradas permanecem nulas. Mapas omitem o pino da base ausente, distâncias ficam desconhecidas. Nenhum dado novo ou coordenada estimada, nenhum destino artificial, nenhum preço ou tempo ferroviário operacional inventado. Preserva 72 pares históricos e os contratos DATA23. A seleção continua explícita. O catálogo de visitas existente permanece independente; habilitar uma origem não cria atrações locais.

Reutiliza a projeção parcial BASE02 para todas as novas origens, orçamento comum e persistência existente. Testes verificam conjunto de 20, exclusão das estrangeiras, todos os novos guias e orçamento parcial, identidade sem coordenadas e integridade dos datasets. A regressão BASE01 percorre criação, calendário e roundtrip das 20. Revisar consumidores adicionais e executar AppTests de cidades sem coordenadas/novas candidatas antes de aprovar. Não houve teste local ou GCS real. Este draft não pode ser integrado antes do BASE02; depois do squash da dependência, atualizar base para main e revalidar CI do diff isolado.

## Revisão BASE03A

BASE02 integrado com CI aprovada; a árvore da main após squash foi conferida como idêntica ao HEAD d0c3da7. Branch atualizada com a main como segundo pai, sem reescrever histórico. A exploração de todas as cidades permanece disponível em modo somente leitura para origens estrangeiras, com DATA16 projetando dinamicamente o produto de origens e hubs (34 × 3 na versão atual). Sete referências de centros urbanos GeoNames foram adicionadas em arquivo separado, com URL e data; ausência de coordenada ainda é testada com fixture, sem imputação. Impacto financeiro identifica provisão de moradia geral versus referência editorial. Teste de interface cobre Freiburg sem mutação, e Lille/Belfort/Angers com adoção explícita, passeios, calendário, orçamento e recuperação simulada. CI do novo HEAD pendente; não há teste GCS real.


## Correção da CI 47392200794

A primeira execução teve 15 falhas e 3 erros. `base_options()` volta a preservar as 30 origens históricas, com `include_candidates=True` explícito nas interfaces atuais de planejamento, consultor e macroexploração. DATA9/10/13 não mudam denominadores. DATA23 continua no catálogo atual com elegibilidade oficial explícita; testes de pesquisa somente leitura passam a usar bases estrangeiras ainda não habilitadas. Provisão financeira geral fica explícita nas novas bases. AppTests reutilizam a jornada de adoção BASE02 já validada, incluindo confirmação, passeio, calendário e persistência; mapa ausente testa a interação real do checkbox. Nova CI integral pendente. Não foram removidos testes nem alteradas as métricas históricas.

## Correção da CI 47395155131

A execução de 1.930 testes identificou cinco falhas/erros. O diálogo de atrações resolve a identidade da origem pelo catálogo de bases, sem exigir que a origem seja também um destino. Os estudos de troca (UI, validação, impacto e persistência) usam explicitamente o catálogo atual, incluindo DATA23. A regressão DATA11 mantém o denominador histórico de 50 e confere a lista integral da interface atual contra a projeção de descoberta. O teste de catálogo distingue o escopo histórico do atual. Há cobertura de comparação, aprovação explícita e roundtrip de estudos para as quatro bases DATA23. Nenhum teste desabilitado ou evidência modificada. CI integral pendente.
