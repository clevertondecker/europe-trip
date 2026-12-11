# DATA56 — Baseline e fila de pesquisa

## Fotografia executada
Fonte: [UX139, shard 3, execução 48791607507](https://github.com/clevertondecker/europe-trip/actions/runs/48791607507/job/150006073284), HEAD `85d4de704384d72bc6cfc2b8b26873706bb72090`, base `53d8e05ea3f964ca648ef851f2b05e2123dbe965`. Os três testes UX139 passaram. Esta fotografia de ida é anterior à correção de recuperação esparsa de retorno via REC12C; não usar a cobertura de retorno antiga como baseline final.

- 34 bases × 59 destinos = 2.006 pares; 34 locais; 1.972 não locais.
- DATA24 documental: 839/1.972 (42,55%); 52 históricos, 787 indicativos; 1.133 sem tempo ferroviário.
- Qualificação: 817 ferrovia utilizável, 109 alternativas integrais, 29 inconclusivas, 1.017 lacunas efetivas. Total utilizável 926/1.972 (46,96%).
- Diferença de +87 pares, sem novas admissões de dados. Não confundir com ganho de pesquisa DATA56.

| Destino | Elegíveis | Utilizáveis | Inconclusivos | Lacunas | Incremento teórico para 50% utilizável |
|---|---:|---:|---:|---:|---:|
| Lörrach | 33 | 1 | 0 | 32 | 16 |
| Dinan | 34 | 3 | 1 | 30 | 14 |
| Esch-sur-Alzette | 33 | 4 | 0 | 29 | 13 |
| Épernay | 34 | 6 | 0 | 28 | 11 |
| Lucerna | 34 | 6 | 0 | 28 | 11 |
| Oeschinensee | 34 | 6 | 0 | 28 | 11 |
| Trier | 33 | 6 | 1 | 26 | 11 |
| Haut-Koenigsbourg | 34 | 13 | 2 | 19 | 4 |
| Riquewihr | 34 | 25 | 0 | 9 | 0 |
| Vianden | 34 | 19 | 0 | 15 | 0 |

Sete destinos prioritários: 87 incrementos utilizáveis teóricos para 50%; 91 incluindo Haut-Koenigsbourg. Não é meta obrigatória nem número de admissões ferroviárias; pode ser atingido por evidência integral ou resolução de inconclusão, somente com contrato existente. Riquewihr e Vianden já superam 50% utilizável; não repetir pesquisas bem qualificadas.

## Gates antes de admissão
1. Consumir lista exata de pares `UX139_DATA56_TARGET` e `UX139_DIRECTION_BASELINE` no HEAD validado de #432 (ou exportação `python -m ux132_research_coverage_model`). Não deduzir lacuna por ausência num único catálogo.
2. Ordenar por impacto de destinos imperdíveis, comparação das bases viáveis, retornos e pernoites, depois demais destinos; organizar por corredor DB/SBB, CFL/SNCB e SNCF/TER.
3. Reutilizar REC06, DATA51–55 e capturas existentes. Admitir somente nova evidência direcional, validada e não duplicada, distinguindo estação Kandersteg e lago. Se fonte não confirmar calendário, modalidade ou percurso integral, manter lacuna.
4. Comparar antes/depois no mesmo universo e produtor, sem inferir 2027 ou retorno por simetria. Sincronizar com FIN07B e main após UX139.
5. Relatar fontes, tentativas sem resultado, impacto e testes. Nenhuma coleta ou admissão nova consta desta fotografia.

A fila por par e o baseline de retorno finais permanecem pendentes de execução do HEAD corrigido do UX139. DATA55B já aprovado no HEAD `65eea005a375444db1ee966c884fcacf5ba7e2a9`, mas o PR permanece draft até encerrar DATA56. Sem merge automático.
