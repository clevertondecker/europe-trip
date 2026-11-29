# DATA35 — cobertura e utilidade para decisão

Baseline: `f9d509405e51510e9806b298258d6042a2fa65a6`; 374 pares (34 cidades, 11 destinos, prioridade interested). [CI DATA34](https://github.com/clevertondecker/europe-trip/actions/runs/46302346859/job/141469871283). Baseline extraída da projeção REC10 e reproduzida pelo teste, não por contagem de arquivos.

## Revisão documental

- 33 observações, 23 tabelas oficiais datadas, 8 cruzamentos (não garantem independência nem concordância).
- 13 resumos reproduzidos, 9 revisados, 7 capturas em cache não reproduzidas e 3 relidas em cache (não equivalem a reprodução ao vivo), 1 inconclusiva.
- Todas as dez capturas históricas em cache permanecem documentais, mas não são utilizáveis pela REC10. Nenhuma captura em cache recebe status de reprodução atual. `capture_origin: live` indica tabela publicada para 29–30/11 consultada, não garantia de acesso direto em tempo real à operadora.
- 19 amostras de dias úteis; 4 de fim de semana (2 sábados, 2 domingos), todas apenas ida. Não extrapolar dia útil para sábado/domingo. Notas individuais sem transferências urbanas fictícias.
- Saverne–Belfort-Ville: [Trainline](https://www.thetrainline.com/fr/horaires-train/saverne-a-belfort-ville) reaberta em 29/11 confirma explicitamente as estações, 132 min mínimo, 174 min média e duas trocas. Exemplo datado de 01/12, 10:15–12:56 (161 min), não comprova o mínimo em dia específico. [Rome2Rio](https://www.rome2rio.com/s/Saverne/Belfort) publica outra opção de 230 min, não corrobora o mínimo. SNCF inacessível. Mantida como referência secundária, não confirmação independente ou operacional.
- Luxembourg–Basel: nova tabela SNCF de 30/11 confirma serviço 07:13–10:26, 193 min, média 240. Captura de 27/11 preservada como original; não alegar reprodução do dia anterior.

## Medição

A [CI do HEAD anterior b6602a1](https://github.com/clevertondecker/europe-trip/actions/runs/46312258461/job/141501093039) mediu 238 documentadas e 233 utilizáveis. Esse resultado precede a correção de cache. Não é o resultado do HEAD corrigido.

| Cidade | Documental antes | Utilizável antes | Documental esperado | Utilizável esperado | Ganho utilizável esperado (p.p.) |
|---|---:|---:|---:|---:|---:|
| aachen | 8/11 (72.7%) | 8/11 (72.7%) | 8/11 (72.7%) | 8/11 (72.7%) | +0.0 |
| angers | 0/11 (0.0%) | 0/11 (0.0%) | 5/11 (45.5%) | 2/11 (18.2%) | +18.2 |
| annecy | 0/11 (0.0%) | 0/11 (0.0%) | 4/11 (36.4%) | 1/11 (9.1%) | +9.1 |
| arlon | 7/11 (63.6%) | 7/11 (63.6%) | 7/11 (63.6%) | 7/11 (63.6%) | +0.0 |
| arras | 7/11 (63.6%) | 7/11 (63.6%) | 7/11 (63.6%) | 7/11 (63.6%) | +0.0 |
| baden_baden | 6/11 (54.5%) | 6/11 (54.5%) | 6/11 (54.5%) | 6/11 (54.5%) | +0.0 |
| belfort | 9/11 (81.8%) | 9/11 (81.8%) | 9/11 (81.8%) | 9/11 (81.8%) | +0.0 |
| besancon | 4/11 (36.4%) | 4/11 (36.4%) | 6/11 (54.5%) | 6/11 (54.5%) | +18.2 |
| colmar | 11/11 (100.0%) | 11/11 (100.0%) | 11/11 (100.0%) | 11/11 (100.0%) | +0.0 |
| dijon | 5/11 (45.5%) | 5/11 (45.5%) | 6/11 (54.5%) | 6/11 (54.5%) | +9.1 |
| esch | 2/11 (18.2%) | 2/11 (18.2%) | 3/11 (27.3%) | 3/11 (27.3%) | +9.1 |
| freiburg | 10/11 (90.9%) | 10/11 (90.9%) | 10/11 (90.9%) | 10/11 (90.9%) | +0.0 |
| haguenau | 8/11 (72.7%) | 8/11 (72.7%) | 8/11 (72.7%) | 8/11 (72.7%) | +0.0 |
| karlsruhe | 8/11 (72.7%) | 8/11 (72.7%) | 8/11 (72.7%) | 8/11 (72.7%) | +0.0 |
| kehl | 7/11 (63.6%) | 7/11 (63.6%) | 8/11 (72.7%) | 8/11 (72.7%) | +9.1 |
| le_mans | 1/11 (9.1%) | 1/11 (9.1%) | 4/11 (36.4%) | 2/11 (18.2%) | +9.1 |
| liege | 5/11 (45.5%) | 5/11 (45.5%) | 5/11 (45.5%) | 5/11 (45.5%) | +0.0 |
| lille | 10/11 (90.9%) | 10/11 (90.9%) | 10/11 (90.9%) | 10/11 (90.9%) | +0.0 |
| lorrach | 6/11 (54.5%) | 6/11 (54.5%) | 6/11 (54.5%) | 6/11 (54.5%) | +0.0 |
| luxembourg_city | 3/11 (27.3%) | 3/11 (27.3%) | 5/11 (45.5%) | 5/11 (45.5%) | +18.2 |
| metz | 11/11 (100.0%) | 11/11 (100.0%) | 11/11 (100.0%) | 11/11 (100.0%) | +0.0 |
| mulhouse | 10/11 (90.9%) | 8/11 (72.7%) | 10/11 (90.9%) | 8/11 (72.7%) | +0.0 |
| namur | 4/11 (36.4%) | 4/11 (36.4%) | 4/11 (36.4%) | 4/11 (36.4%) | +0.0 |
| nancy | 11/11 (100.0%) | 10/11 (90.9%) | 11/11 (100.0%) | 10/11 (90.9%) | +0.0 |
| offenburg | 6/11 (54.5%) | 5/11 (45.5%) | 8/11 (72.7%) | 7/11 (63.6%) | +18.2 |
| reims | 3/11 (27.3%) | 3/11 (27.3%) | 4/11 (36.4%) | 4/11 (36.4%) | +9.1 |
| rennes | 0/11 (0.0%) | 0/11 (0.0%) | 5/11 (45.5%) | 3/11 (27.3%) | +27.3 |
| saarbrucken | 2/11 (18.2%) | 2/11 (18.2%) | 4/11 (36.4%) | 4/11 (36.4%) | +18.2 |
| saint_louis | 6/11 (54.5%) | 6/11 (54.5%) | 7/11 (63.6%) | 7/11 (63.6%) | +9.1 |
| saverne | 7/11 (63.6%) | 7/11 (63.6%) | 8/11 (72.7%) | 8/11 (72.7%) | +9.1 |
| selestat | 9/11 (81.8%) | 9/11 (81.8%) | 9/11 (81.8%) | 9/11 (81.8%) | +0.0 |
| strasbourg | 11/11 (100.0%) | 10/11 (90.9%) | 11/11 (100.0%) | 10/11 (90.9%) | +0.0 |
| thionville | 4/11 (36.4%) | 4/11 (36.4%) | 4/11 (36.4%) | 4/11 (36.4%) | +0.0 |
| trier | 6/11 (54.5%) | 6/11 (54.5%) | 6/11 (54.5%) | 6/11 (54.5%) | +0.0 |

**Expectativas de regressão, não resultados já medidos do HEAD corrigido:** 207/374 (55.3%) → 238/374 (63.6%) documental; 202/374 (54.0%) → 223/374 (59.6%) utilizável. Os testes agora afirmam ganhos exatos por base e totais derivados do manifesto (31 novas lacunas documentais, 21 utilizáveis), verificam que cache não qualifica e preservam referências anteriores. O teste de integridade das fontes é separado da medição. Os totais e categorias reais são emitidos em DATA35_RESULT; publicar como finais somente após CI do HEAD final.

## Prioridades decisórias (não meta de preenchimento)

Remover metas agregadas de 80/70% como critério de sucesso. Percentuais são diagnóstico, não objetivo de pesquisa. As quatro cidades Angers, Annecy, Rennes e Le Mans representam 17 das 31 novas lacunas documentais e não são prioridades do plano; preservá-las como evidência documental, mas não ampliar pesquisas distantes para elevar uma métrica. A próxima rodada deve priorizar as bases do plano (Lille, Metz, Nancy, Mulhouse, Strasbourg), candidatas plausíveis (Sélestat, Colmar, etc.) e lacunas decisivas: retorno aos sábados/domingos com tempo útil no destino, tarifas comparáveis de ida e volta do casal, moradia e condições reais de trabalho remoto. Reconciliar referências disputadas e verificar estações. Não criar ranking, nem alterar REC10 ou orçamento. Pesquisa externa de todo catálogo permanece incompleta; não declarar meta atingida nem recomendar cidades só pela cobertura.

Arquivos: [baseline](data35_baseline_2026_11.json), [auditoria de fontes](data35_source_review_2026_11.json).
