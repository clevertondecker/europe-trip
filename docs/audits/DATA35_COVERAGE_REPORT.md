# DATA35 — expansão de cobertura (rodada parcial)

Baseline: `f9d509405e51510e9806b298258d6042a2fa65a6`; 374 pares (34 cidades, 11 destinos, prioridade interested). Fonte: [CI DATA34](https://github.com/clevertondecker/europe-trip/actions/runs/46302346859/job/141469871283). A baseline foi extraída da projeção REC10 registrada na CI, não de contagem bruta de JSON. O teste DATA35 reproduz a baseline e calcula novamente a projeção com exatamente o mesmo escopo.

## Evidências adicionadas

- 33 observações, 23 tabelas oficiais datadas, 8 com segunda fonte (inclusive divergências/segmentos, não necessariamente confirmação independente), 8 revisadas após inclusão, 1 inconclusiva, 1 corroboração de célula existente.
- 31 observações elegíveis em lacunas documentais. Elegibilidade não equivale a ganho efetivo na projeção.
- Todas as 33 fontes primárias foram reabertas após a primeira inclusão. Fontes dinâmicas podem mudar; originais das revisões preservados no `quality_review`.
- Não foram confirmados retorno, operação 2027, preços nem equivalência entre estações distintas.

## Cobertura antes e limite superior condicionado

| Cidade | Documental antes | Utilizável antes | Novas lacunas elegíveis | Documental: teto | Utilizável: teto |
|---|---:|---:|---:|---:|---:|
| aachen | 8/11 (72.7%) | 8/11 (72.7%) | 0 | 8/11 (72.7%) | 8/11 (72.7%) |
| angers | 0/11 (0.0%) | 0/11 (0.0%) | 5 | 5/11 (45.5%) | 5/11 (45.5%) |
| annecy | 0/11 (0.0%) | 0/11 (0.0%) | 4 | 4/11 (36.4%) | 4/11 (36.4%) |
| arlon | 7/11 (63.6%) | 7/11 (63.6%) | 0 | 7/11 (63.6%) | 7/11 (63.6%) |
| arras | 7/11 (63.6%) | 7/11 (63.6%) | 0 | 7/11 (63.6%) | 7/11 (63.6%) |
| baden_baden | 6/11 (54.5%) | 6/11 (54.5%) | 0 | 6/11 (54.5%) | 6/11 (54.5%) |
| belfort | 9/11 (81.8%) | 9/11 (81.8%) | 0 | 9/11 (81.8%) | 9/11 (81.8%) |
| besancon | 4/11 (36.4%) | 4/11 (36.4%) | 2 | 6/11 (54.5%) | 6/11 (54.5%) |
| colmar | 11/11 (100.0%) | 11/11 (100.0%) | 0 | 11/11 (100.0%) | 11/11 (100.0%) |
| dijon | 5/11 (45.5%) | 5/11 (45.5%) | 1 | 6/11 (54.5%) | 6/11 (54.5%) |
| esch | 2/11 (18.2%) | 2/11 (18.2%) | 1 | 3/11 (27.3%) | 3/11 (27.3%) |
| freiburg | 10/11 (90.9%) | 10/11 (90.9%) | 0 | 10/11 (90.9%) | 10/11 (90.9%) |
| haguenau | 8/11 (72.7%) | 8/11 (72.7%) | 0 | 8/11 (72.7%) | 8/11 (72.7%) |
| karlsruhe | 8/11 (72.7%) | 8/11 (72.7%) | 0 | 8/11 (72.7%) | 8/11 (72.7%) |
| kehl | 7/11 (63.6%) | 7/11 (63.6%) | 1 | 8/11 (72.7%) | 8/11 (72.7%) |
| le_mans | 1/11 (9.1%) | 1/11 (9.1%) | 3 | 4/11 (36.4%) | 4/11 (36.4%) |
| liege | 5/11 (45.5%) | 5/11 (45.5%) | 0 | 5/11 (45.5%) | 5/11 (45.5%) |
| lille | 10/11 (90.9%) | 10/11 (90.9%) | 0 | 10/11 (90.9%) | 10/11 (90.9%) |
| lorrach | 6/11 (54.5%) | 6/11 (54.5%) | 0 | 6/11 (54.5%) | 6/11 (54.5%) |
| luxembourg_city | 3/11 (27.3%) | 3/11 (27.3%) | 2 | 5/11 (45.5%) | 5/11 (45.5%) |
| metz | 11/11 (100.0%) | 11/11 (100.0%) | 0 | 11/11 (100.0%) | 11/11 (100.0%) |
| mulhouse | 10/11 (90.9%) | 8/11 (72.7%) | 0 | 10/11 (90.9%) | 8/11 (72.7%) |
| namur | 4/11 (36.4%) | 4/11 (36.4%) | 0 | 4/11 (36.4%) | 4/11 (36.4%) |
| nancy | 11/11 (100.0%) | 10/11 (90.9%) | 0 | 11/11 (100.0%) | 10/11 (90.9%) |
| offenburg | 6/11 (54.5%) | 5/11 (45.5%) | 2 | 8/11 (72.7%) | 7/11 (63.6%) |
| reims | 3/11 (27.3%) | 3/11 (27.3%) | 1 | 4/11 (36.4%) | 4/11 (36.4%) |
| rennes | 0/11 (0.0%) | 0/11 (0.0%) | 5 | 5/11 (45.5%) | 5/11 (45.5%) |
| saarbrucken | 2/11 (18.2%) | 2/11 (18.2%) | 2 | 4/11 (36.4%) | 4/11 (36.4%) |
| saint_louis | 6/11 (54.5%) | 6/11 (54.5%) | 1 | 7/11 (63.6%) | 7/11 (63.6%) |
| saverne | 7/11 (63.6%) | 7/11 (63.6%) | 1 | 8/11 (72.7%) | 8/11 (72.7%) |
| selestat | 9/11 (81.8%) | 9/11 (81.8%) | 0 | 9/11 (81.8%) | 9/11 (81.8%) |
| strasbourg | 11/11 (100.0%) | 10/11 (90.9%) | 0 | 11/11 (100.0%) | 10/11 (90.9%) |
| thionville | 4/11 (36.4%) | 4/11 (36.4%) | 0 | 4/11 (36.4%) | 4/11 (36.4%) |
| trier | 6/11 (54.5%) | 6/11 (54.5%) | 0 | 6/11 (54.5%) | 6/11 (54.5%) |

**Não são resultados observados após a integração.** O teto considera apenas novas lacunas elegíveis e pressupõe que todas sejam selecionadas pela projeção. A precedência, a modalidade ou referências disputadas podem reduzir o ganho. Baseline: 207/374 (55.3%) documental, 202/374 (54.0%) utilizável. Teto deste lote: 238/374 (63.6%) documental, 233/374 (62.3%) utilizável. O relatório real é emitido como `DATA35_RESULT` pelo teste; preencher resultado final somente após CI bem-sucedida.

## Pendências

Não foi concluída a pesquisa de todas as 374 combinações. Todas foram auditadas na baseline, mas a pesquisa externa foi parcial. As metas de 80%/70% não foram alcançadas nesta rodada. Continuam pendentes as demais lacunas, reconciliação das referências disputadas, retorno e verificação em 2027. As tentativas não promovidas estão no manifesto de fontes. Nenhuma alteração no motor REC10, nas referências históricas, em orçamento, moradia ou roteiro. PR em draft até revisão e validação.

Arquivos: [baseline](data35_baseline_2026_11.json), [auditoria de fontes](data35_source_review_2026_11.json).
