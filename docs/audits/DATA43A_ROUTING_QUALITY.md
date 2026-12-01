# DATA43A — auditoria de qualidade offline

Implementação sobre main 63c616f. Ver [plano](../prompts/DATA43A_ROUTING_QUALITY.md). Nenhuma mudança de dados de produção, recomendação ou níveis REC11. A matriz oficial de referência permanece 836/2006 e 245/374, sem novas admissões.

## Contrato

summarize adiciona quality a cada par e à matriz. Estados de coleta e contagens originais permanecem intactos. A qualidade distingue pending/local/missing/invalid (estados originais), inconclusivo (sem alternativas de transporte), plausível não confirmado e revisão. Cada alternativa preserva índice, duração, trocas e diagnósticos. Todos os retornos são analisados, inclusive opções que não são a mais rápida. Sem captura não há resultado verificado. Flags não são rejeições de serviço.

Limites de triagem decididos nesta implementação: velocidade média mínima de superfície >350 km/h, caminhada >8 km/h, agregado >24h, >=5 trocas, duração zero, coordenadas coincidentes não locais, caminhada acima do limite solicitado, alternativas repetidas/dominadas, hashes iguais em requisições diferentes. São heurísticas conservadoras; não são limites físicos/operacionais oficiais. Distância em linha reta não é percurso. Coordenadas provisórias continuam sinalizadas separadamente, mesmo sem anomalias. Nem plausibilidade nem uma resposta sem flags implica garantia.

## Auditoria no repositório

```bash
python -m tools.audit_transitous_quality --plan plan.json --captures captures --output quality.json
```

Opcional: --controls controls.json, lista de objetos request_id, destination_id, capture (caminho relativo ao manifesto), metadata (caminho relativo), window_minutes (inteiro positivo). Recalcula relatório detalhado a partir de bytes e metadados; controles com contexto incompatível são inconclusivos. Não importa relatório normalizado como prova. A concordância de cinco minutos continua apenas exploratória, com transferências separadas; rejeições parciais no detalhe exigem revisão. Controles não mudam o estado estrutural da captura nem autorizam admissão. Relatório junta a medição existente DATA40A por par, somente contexto; não calcula diferença entre métricas de escopo, data e endpoints não comprovadamente equivalentes. Não há fonte independente verificada por este PR.

O CLI exige plano canônico da versão do catálogo correspondente; para snapshots antigos, usar o commit correspondente. O coletor e bundle incluem a triagem automaticamente via summarize. Histórico DATA42: os dois lotes reais têm 11 linhas e 24 alternativas, mas sem metadados HTTP completos, permanecem inválidos para importação na matriz canônica. O resumo Obernai não substitui os bytes originais; não fabricamos metadados. Os testes históricos checam isso. Nenhuma chamada HTTP na CI. Não execute novas coletas para validar este PR.

## Aceite

Todos os pares recebem estado; todas as alternativas estruturalmente válidas recebem diagnósticos; contagens fecham no denominador. Zero admissões, zero alegações de confirmação independente e validade 2027. Testes cobrem corrupção, controles, anomalias, dados históricos e portabilidade via suíte existente. CI deve confirmar a implementação.

A revisão do incremento reutiliza o mesmo parser de chaves JSON únicas nos dois endpoints. Controle inconclusivo ou divergente impede estado de plausibilidade sem ressalvas (review_required, sem alterar estado original de coleta). Os testes históricos também aplicam a triagem a todas as 24 alternativas de cada lote, com associação declarada e sem promover os resultados; Vianden é sinalizado pelo número de trocas. Não há metadados retrospectivos.
