# DATA50A — Eliminar viés de cobertura na escolha da cidade-base

Atue como engenheiro sênior e pesquisador de fontes. Objetivo: permitir que todas as 34 candidatas recebam triagem suficiente para o casal escolher base para 59 noites, trabalho remoto e passeios. Não otimizar apenas as favoritas. Não confundir dado ausente com desempenho ruim.

## Implementação
1. Reproduzir o universo completo e a cesta pública REC12 de 13 destinos, com Interlaken, Obernai e Strasbourg obrigatórios. Preservar o núcleo DATA46B, acrescentando todos os imperdíveis; não confundir a antiga auditoria de 11 destinos/Paris obrigatório com a nova.
2. Usar recommend_bases, audit_candidates, REC08, DATA46B, DATA47D e os validadores existentes. Sem nova pontuação, ranking, exclusão, fila persistente, UI ou motor financeiro.
3. Medir as lacunas mínimas para todas as cidades: pares do núcleo, referência individual de hospedagem aplicável, custo cotidiano específico, contexto remoto. Exibir sinais logísticos e limites coletivos existentes; distinguir baseline completa de aptidão comprovada. As referências restantes da cesta também devem permanecer pesquisáveis. Não usar preferência anterior para descartar candidatas.
4. Executar pesquisa real em lotes proporcionais: priorizar imperdíveis sem evidência, cidades de alta proximidade mas sem dados de estadia (Saint-Louis, Sélestat, Saverne, Kehl, Offenburg), e alternativas menos pesquisadas. Reutilizar fontes arquivadas, operadores, ofertas individuais, cardápios e coworkings, conforme os gates existentes. Registrar fonte, data, unidade, restrições, escopo e motivo de não admissão. Não presumir disponibilidade de 2027 ou dois postos. Não confundir bairro/município homônimo.
5. Admitir somente registros que passem pelos contratos existentes. Medir antes/depois com o mesmo universo/cesta; nenhuma alteração de ranking, roteiro ou orçamento. Pesquisa negativa não fecha lacuna. Limite logístico desfavorável documentado permite reduzir profundidade, não excluir cidade nem liberar gate global.
6. Aceite por rodada: teste integrado sobre catálogo real, conservação de tarefas, evidências e categorias, regressões e CI; relatório dos ganhos reais, das pendências e dos próximos lotes. Objetivo final: 34 triagens mínimas completas, ou justificar explicitamente lacunas que continuem abertas e por que não impedem uma decisão condicional; nunca marcar a meta como atingida sem evidência.
7. Draft, sem merge automático. Não alterar ITA01 ou REC12D2–D4.

## Baseline histórica (não congelar em teste)
CI 47674345086: 34 bases, 334/442 pares avaliados no REC12 (13 destinos), 7 recomendadas/5 promissoras/20 insuficientes/1 mista/1 baixa. DATA46B anterior (11 destinos, Paris obrigatório) registrou 6 baselines completas, 70 tarefas (32 núcleo, 17 hospedagem, 14 remoto, 7 custo diário). Recalcular a nova cesta antes de comparar ganhos; não comparar denominadores distintos.
