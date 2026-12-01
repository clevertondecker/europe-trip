# DATA44A — lote de admissões de lacunas prioritárias

Base: DATA43D #321, HEAD 07826965ec8714e6cc36f1d1405b3fcf25ba134a. Objetivo: +15 pares efetivamente utilizáveis (não somente pesquisados). 15 registros propostos no REC06; nenhum dado existente substituído. 12 pares reaproveitam fila DATA43C, 3 adicionais da fila DATA43B (Thionville→Obernai, Le Mans→Obernai, Karlsruhe→Belfort). Todos pertencem às lacunas do baseline DATA43B. DATA43D já propõe outros 2 pares; não contá-los novamente.

Amostras de 02/12/2026 (dia útil), via estações nominalmente identificadas e opções diretas de trechos SNCF, espera editorial >=15 min. Estações revisadas em páginas oficiais SNCF Gares & Connexions/DB, sem UIC inventados. Prefixos TRAIN NOMAD e DB SNCF Voyageurs en coopération referem-se aos serviços ferroviários identificados nos trechos retidos; não interpretar ônibus ou transferências urbanas como rail. Sem alteração de critérios de comparação/qualificação, somente expansão do registro de direções/estações e famílias ferroviárias revisadas. Reutilização dos mesmos captures por ID. Parte das páginas abertas retornou 29/11 ou 03/12 em vez de 02/12; nesses casos a opção datada indexada e a observação complementar de 02/12 (quando disponível) permanecem separadas. Transcrição factual não é HTML arquivado nem confirmação independente. As alternativas não são mínimos, nem necessariamente as mais curtas. Sem retorno ou 2027.

| Base | Destino | Saída | Chegada | min | trocas | esperas |
|---|---|---|---|---:|---:|---|
| luxembourg_city | obernai | 07:13 | 09:53 | 160 | 1 | 25 |
| thionville | obernai | 07:41 | 09:53 | 132 | 1 | 25 |
| saarbrucken | obernai | 05:40 | 08:52 | 192 | 2 | 22/18 |
| saarbrucken | colmar | 05:40 | 09:21 | 221 | 2 | 22/56 |
| saarbrucken | belfort | 05:40 | 10:56 | 316 | 3 | 22/69/30 |
| annecy | obernai | 05:59 | 13:23 | 444 | 2 | 40/29 |
| annecy | belfort | 05:59 | 12:56 | 417 | 2 | 40/59 |
| angers | belfort | 08:48 | 16:01 | 433 | 2 | 39/50 |
| le_mans | belfort | 09:30 | 16:01 | 391 | 2 | 39/50 |
| le_mans | obernai | 09:30 | 15:30 | 360 | 1 | 104 |
| rennes | belfort | 07:48 | 16:01 | 493 | 3 | 45/39/50 |
| rennes | obernai | 07:48 | 15:30 | 462 | 2 | 45/104 |
| baden_baden | belfort | 15:35 | 18:31 | 176 | 2 | 16/37 |
| baden_baden | obernai | 15:35 | 17:14 | 99 | 1 | 29 |
| karlsruhe | belfort | 07:32 | 10:56 | 204 | 2 | 48/30 |

## Medição
DATA43D CI anterior confirmou 247/374 utilizáveis e 838/2006 global. Projeção se todos os registros qualificarem: 262/374 (70,05%) e 853/2006 (42,52%). Teste de integração remove exclusivamente o lote para baseline, exige delta exato, nível C e paridade de todos os demais registros do relatório. CI ainda necessária para comprovar ganho. Não promover as outras lacunas sem evidência compatível. PR inicialmente empilhado sobre DATA43D enquanto #321 permanece aberto; não fazer merge sem autorização.
