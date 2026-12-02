# DATA44C — recuperação das lacunas prioritárias

Baseline: main 00006b795dbc41ec821298688caf1afc0b05f7bd, CI DATA44B 46906602186.
Cobertura efetiva: 281/374 prioritários, 872/2006 globais. Meta: 300/374 (80% arredondado para cima), +19 pares efetivos.

## Implementação
1. Reutilizar measure() de DATA40A, que compara REC10 e REC11. Publicar inventário completo de pares prioritários não utilizáveis no log do teste de auditoria existente e no CLI. Não inferir lacuna por ausência em REC06.
2. Separar ausência de evidência de referência documentada mas não utilizável. A fila é editorial, não ranking de cidades nem nova política.
3. Pesquisar somente chaves presentes no inventário; priorizar as bases relevantes para a viagem e corredores com evidência integral. Não admitir um trecho final isolado, soma de mínimos ou opção com extremos ambíguos. Documentar calendário, fontes, data de captura e divergências; manter evidência rejeitada.
4. Reutilizar contratos REC06 existentes e asserções de delta/paridade DATA44A/B. Não substituir referências históricas silenciosamente. Para reconciliações, preservar originais e usar testes específicos ao contrato.
5. Medir antes/depois real; não contar candidatos, não relaxar a precedência ou alterar mínimos/qualificação. Revisar as fontes e CI antes de merge.

## Estado inicial
Nenhuma admissão nesta etapa. Inventário será produzido pelo motor real no teste existente; 93 lacunas esperadas (75 unknown, 8 inconclusive, 9 disputed, 1 partial), 19 necessárias para a meta. Nancy–Riquewihr e Nancy–Interlaken não devem ser tratados como novas lacunas apenas por ausência no REC06. Não houve novas consultas Transitous nem afirmações sobre operação/retorno/2027.

## Correções do review
- Diagnósticos REC11 opt-in na auditoria (measure(include_diagnostics=True)); consumidores anteriores e testes de delta mantêm o contrato original.
- Fila editorial aceita prioridades explícitas de bases e destinos, mantendo todas as lacunas. CI prioriza Mulhouse, Colmar, Freiburg e Belfort; CLI: python -m tools.audit_data40a_catalog --prefer-base mulhouse --prefer-base colmar --prefer-base freiburg --prefer-base belfort.
- Testes de duplicidade, contagem global/por base, diagnóstico preservado, preferências inválidas e meta atingida. O check validate do HEAD inicial apareceu diretamente em check-runs (46926906795); não modificar workflows.
