# DATA40A — medição do catálogo completo

- Dados da main: `8c42ad06f0780e45ea0a52a0fff87fb786a9ca18` (REC11E).
- Execução de medição: [46546743791](https://github.com/clevertondecker/europe-trip/actions/runs/46546743791), conclusão success, commit `c29f8f3a5a3fb5adf0d342926cfdf1dd2b30b109`, 30/11/2026 (01/12 UTC).
- [Artefato integral](https://github.com/clevertondecker/europe-trip/actions/runs/46546743791/artifacts/15439406653), ZIP SHA-256 `cbaf73a9b0da5b19b7707587207b73ce86e3755ce9e617a77e07b99406c3af2e`.
- 34 bases, 59 destinos, 2.006 pares dirigidos e distintos. Não é ranking nem confirmação de serviço em 2027.

## Método

Usa o catálogo exploratório público completo e o motor real REC02/REC07/REC10 com overlay REC06 live. Todos os destinos recebem prioridade hipotética igual (interested), sem alteração de preferências reais. Compara a cesta de 11 destinos com uma execução independente e verifica igualdade das células e da elegibilidade por par; total reproduzido 253 documentados/244 utilizáveis de 374. Confere a métrica ferroviária documental com DATA24 incluindo explicitamente REC06. Cobertura utilizável conta local, referências ferroviárias qualificadas e opções integrais multimodais, não garante frequência, volta, custo ou operação. O denominador REC10 inclui pares locais. DATA24 ferroviário exclui locais. A matriz usa somente dados versionados, sem novas pesquisas nem alterações no runtime.

| Recorte | Pares | Documentados | Utilizáveis | Cobertura utilizável |
|---|---:|---:|---:|---:|
| Catálogo completo | 2006 | 779 | 748 | 37,29% |
| Cesta prioritária | 374 | 253 | 244 | 65,24% |
| Fora da cesta | 1632 | 526 | 504 | 30,88% |
| Cinco bases de pesquisa | 295 | 269 | 246 | 83,39% |

DATA24 live: 692/1972 pares não locais com tempo ferroviário documentado (35,09%); sem overlay REC06, 634/1972 (32,15%). Não confundir essas referências documentadas com tempos utilizáveis. REC10: 34 locais, 53 opções integrais não ferroviárias, 661 referências ferroviárias utilizáveis; 31 contestadas, 9 inconclusivas, 3 parciais, 1215 unknown. 300 pares até 120 minutos ou locais. Níveis REC11: A=0, B=8, C=706, D=1258, local=34.

## Cobertura por base

| Cidade-base | 11 prioritários utilizáveis | 48 demais utilizáveis | Total utilizável (59) | Documentados (59) | Cobertura utilizável |
|---|---:|---:|---:|---:|---:|
| Mulhouse | 10 | 44 | 54 | 56 | 91,53% |
| Lille | 10 | 41 | 51 | 55 | 86,44% |
| Strasbourg | 11 | 39 | 50 | 54 | 84,75% |
| Metz | 11 | 36 | 47 | 52 | 79,66% |
| Nancy | 10 | 34 | 44 | 52 | 74,58% |
| Colmar | 11 | 20 | 31 | 31 | 52,54% |
| Offenburg | 9 | 17 | 26 | 26 | 44,07% |
| Belfort | 9 | 15 | 24 | 24 | 40,68% |
| Aachen | 8 | 15 | 23 | 23 | 38,98% |
| Arlon | 7 | 16 | 23 | 23 | 38,98% |
| Freiburg im Breisgau | 11 | 12 | 23 | 23 | 38,98% |
| Kehl | 9 | 14 | 23 | 24 | 38,98% |
| Saint-Louis | 8 | 14 | 22 | 23 | 37,29% |
| Arras | 7 | 14 | 21 | 21 | 35,59% |
| Liège | 5 | 16 | 21 | 21 | 35,59% |
| Trier | 6 | 15 | 21 | 21 | 35,59% |
| Namur | 4 | 16 | 20 | 20 | 33,90% |
| Sélestat | 9 | 10 | 19 | 20 | 32,20% |
| Besançon | 7 | 11 | 18 | 18 | 30,51% |
| Reims | 4 | 14 | 18 | 19 | 30,51% |
| Dijon | 6 | 11 | 17 | 19 | 28,81% |
| Karlsruhe | 8 | 9 | 17 | 17 | 28,81% |
| Luxembourg City | 6 | 11 | 17 | 17 | 28,81% |
| Saverne | 9 | 8 | 17 | 17 | 28,81% |
| Thionville | 4 | 11 | 15 | 16 | 25,42% |
| Haguenau | 8 | 6 | 14 | 14 | 23,73% |
| Esch-sur-Alzette | 3 | 10 | 13 | 13 | 22,03% |
| Saarbrücken | 4 | 9 | 13 | 13 | 22,03% |
| Baden-Baden | 6 | 5 | 11 | 12 | 18,64% |
| Lörrach | 6 | 4 | 10 | 10 | 16,95% |
| Rennes | 5 | 3 | 8 | 8 | 13,56% |
| Angers | 5 | 2 | 7 | 7 | 11,86% |
| Annecy | 4 | 1 | 5 | 5 | 8,47% |
| Le Mans | 4 | 1 | 5 | 5 | 8,47% |

## Cobertura por destino

| Destino | Cesta prioritária | Utilizáveis (34) | Documentados (34) | Cobertura utilizável |
|---|---|---:|---:|---:|
| Paris | Sim | 34 | 34 | 100,00% |
| Strasbourg | Sim | 34 | 34 | 100,00% |
| Basel | Sim | 32 | 32 | 94,12% |
| Colmar | Sim | 31 | 31 | 91,18% |
| Metz | Não | 27 | 27 | 79,41% |
| Bruxelas | Não | 24 | 24 | 70,59% |
| Lille | Não | 24 | 24 | 70,59% |
| Amsterdam | Não | 23 | 23 | 67,65% |
| Freiburg im Breisgau | Sim | 23 | 24 | 67,65% |
| Nancy | Não | 23 | 23 | 67,65% |
| Lyon | Não | 22 | 22 | 64,71% |
| Dijon | Não | 19 | 19 | 55,88% |
| Luxemburgo | Não | 19 | 19 | 55,88% |
| Riquewihr | Sim | 19 | 19 | 55,88% |
| Lausanne | Não | 18 | 18 | 52,94% |
| Obernai | Sim | 18 | 20 | 52,94% |
| Reims | Não | 18 | 18 | 52,94% |
| Belfort | Sim | 17 | 17 | 50,00% |
| Mulhouse | Não | 17 | 18 | 50,00% |
| Colônia | Não | 16 | 16 | 47,06% |
| Bruges | Não | 14 | 14 | 41,18% |
| Besançon | Não | 13 | 13 | 38,24% |
| Castelo de Haut-Koenigsbourg | Sim | 13 | 13 | 38,24% |
| Vianden | Sim | 13 | 13 | 38,24% |
| Liège | Não | 11 | 12 | 32,35% |
| Rotterdam | Não | 11 | 11 | 32,35% |
| Stuttgart | Não | 11 | 11 | 32,35% |
| Aachen | Não | 10 | 11 | 29,41% |
| Gand | Não | 10 | 10 | 29,41% |
| Interlaken | Sim | 10 | 16 | 29,41% |
| Karlsruhe | Não | 10 | 10 | 29,41% |
| Saint-Louis | Não | 10 | 10 | 29,41% |
| Arras | Não | 9 | 9 | 26,47% |
| Haguenau | Não | 9 | 9 | 26,47% |
| Saverne | Não | 9 | 9 | 26,47% |
| Thionville | Não | 9 | 9 | 26,47% |
| Baden-Baden | Não | 8 | 10 | 23,53% |
| Beaune | Não | 8 | 8 | 23,53% |
| Offenburg | Não | 8 | 9 | 23,53% |
| Sélestat | Não | 8 | 8 | 23,53% |
| Arlon | Não | 7 | 9 | 20,59% |
| Namur | Não | 7 | 9 | 20,59% |
| Saarbrücken | Não | 7 | 8 | 20,59% |
| Angers | Não | 6 | 6 | 17,65% |
| Annecy | Não | 6 | 6 | 17,65% |
| Épernay | Não | 6 | 6 | 17,65% |
| Kehl | Não | 6 | 6 | 17,65% |
| Le Mans | Não | 6 | 6 | 17,65% |
| Lucerna | Não | 6 | 6 | 17,65% |
| Rennes | Não | 6 | 6 | 17,65% |
| Trier | Não | 6 | 7 | 17,65% |
| Esch-sur-Alzette | Não | 5 | 5 | 14,71% |
| Wengen | Não | 4 | 4 | 11,76% |
| Dinan | Não | 2 | 3 | 5,88% |
| Lörrach | Não | 2 | 2 | 5,88% |
| Saint-Malo | Não | 2 | 6 | 5,88% |
| Lauterbrunnen | Não | 1 | 1 | 2,94% |
| Saumur | Não | 1 | 6 | 2,94% |
| Oeschinensee / Kandersteg | Não | 0 | 0 | 0,00% |

## Lacunas fora da cesta nas cinco bases de pesquisa

- **Mulhouse** (4): Dinan, Oeschinensee / Kandersteg, Saint-Malo, Saumur.
- **Lille** (7): Baden-Baden, Dinan, Lauterbrunnen, Lörrach, Oeschinensee / Kandersteg, Saint-Malo, Saumur.
- **Strasbourg** (9): Arlon, Esch-sur-Alzette, Lauterbrunnen, Lörrach, Mulhouse, Namur, Oeschinensee / Kandersteg, Saumur, Trier.
- **Metz** (12): Arlon, Bruges, Dinan, Esch-sur-Alzette, Gand, Lauterbrunnen, Liège, Lörrach, Namur, Oeschinensee / Kandersteg, Saint-Malo, Saumur.
- **Nancy** (14): Aachen, Arlon, Baden-Baden, Dinan, Gand, Lauterbrunnen, Lörrach, Lucerna, Oeschinensee / Kandersteg, Offenburg, Saarbrücken, Saint-Malo, Saumur, Wengen.

## Direção de pesquisa

O diagnóstico não exige elevar todas as 34 bases a 80% no catálogo completo. A cesta atual de 11 destinos tem 65,24% utilizáveis e as cinco bases originalmente prioritárias possuem 83,39% no catálogo inteiro. A expansão dos destinos suíços e das lacunas nas bases competitivas é mais relevante para decisão do que completar pares pouco prováveis. Oeschinensee 0/34, Lauterbrunnen 1/34, Wengen 4/34, Lucerna 6/34 e Interlaken 10/34. Priorizar pares dirigidos dessas atrações nas bases escolhidas; depois ampliar Vianden e outros destinos internacionais. Ausência de evidência não significa ausência de transporte.

Reprodução offline: `python -m tools.audit_data40a_catalog`. O relatório JSON por par é gerado localmente, sem duplicar a matriz completa no Git. O workflow específico da branch foi temporário e removido após sucesso. O relatório acima é um snapshot da execução identificada; reexecuções com dados posteriores podem produzir resultados diferentes.

## Revalidação após DATA40B

A medição histórica acima permanece inalterada. O DATA40B foi incorporado à main no commit `0db9fed92abde56b15b2a2f13a28b0e8bc9db612`. Seu CI [46562789896](https://github.com/clevertondecker/europe-trip/actions/runs/46562789896) confirmou 792 pares documentados e 761 utilizáveis (37,94%), em 2.006 pares, sem alteração da cesta prioritária. Esses números são a referência para a reexecução do script neste contexto, não uma substituição do snapshot histórico. O teste de integração executa `measure()` sobre a main atualizada e confronta o resultado com a projeção real e, quando o conjunto REC06 corresponde ao DATA40B, com o manifesto desse PR. A reexecução própria do DATA40A deve ser confirmada pelo CI deste HEAD.
