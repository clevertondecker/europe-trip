# DATA36 — matriz 34 × 11, rodada parcial de dupla conferência

Baseline confirmada na CI do #302: 238 documentados e 223 utilizáveis de 374.
Snapshot REC06 congelado do commit b9e3dfab8a3a61113f96d86b936af0b9249aea6c: data35_rec06_snapshot_2026_11.json.
O manifesto data36_matrix_review_2026_11.json distingue os 374 pares da pesquisa efetivamente realizada. 16 pares pesquisados na rodada inicial; 6 reconsultados e estruturados na revisão, 10 permanecem com notas iniciais sem reconsulta estruturada, 358 sem reconsulta nesta rodada.

| Par | Observação selecionada | Resultado |
|---|---:|---|
| Dijon Ville → Obernai | 174 min (01/12, 13:00–15:54, 2 conexões) | Trainline média 266, outra opção 183; Rome2Rio 201. Documental, confirmação cruzada do mínimo pendente. |
| Saint-Louis → Interlaken West | 111 min (08/12, 16:12–18:03, 1 conexão) | Trainline média 155; Rome2Rio mínimo 130 e média 146, destino em nível de cidade. Documental, confirmação cruzada pendente. |
| Besançon → Freiburg | 190 min ônibus direto | FlixBus 190, Kavolu 30/11 21:35–00:45 (+1 dia), sem trocas; fonte de dados FlixMobility. Rome2Rio 195. Concordância, não independência. Utilizável como referência indicativa não ferroviária. |

As observações anteriores ficam no manifesto. Para as duas ferroviárias, status crosscheck_pending na projeção exclui o mínimo da qualificação REC10. Nenhuma alteração de limiares, plano, orçamento ou precedência histórica. Três conflitos antigos foram reconsultados (Mulhouse–Basel, Mulhouse–Strasbourg, Strasbourg–Colmar); continuam disputados, sem substituição automática. Testes verificam baseline, ganhos exatos, status por par, paridade e preservação dos demais dados. Expectativa **241 documentais e 224 utilizáveis**, não resultado confirmado até CI. As fontes não confirmam operação em 2027, retorno ou tarifa. A pesquisa integral segue pendente.

## Expansão de 30/11 — segunda rodada

Quatro referências antes disputadas foram recuperadas com tabelas atuais da SNCF e outro publicador com o mesmo feed (não independentes). Seis novas referências ferroviárias são somente documentais; nove consultas adicionais foram registradas sem promoção. Nenhum limite do REC10 ou precedência foi alterado. Originais substituídos mantidos no manifesto e snapshot.

| Par recuperado | Minutos |
|---|---:|
| angers → paris | 84 |
| rennes → paris | 89 |
| annecy → paris | 225 |
| le_mans → strasbourg | 222 |

Expectativa acumulada: **247 documentais e 228 utilizáveis de 374**, sujeita à CI. A meta de 300 utilizáveis não foi alcançada. As fontes não confirmam 2027, retorno ou tarifas. As demais observações têm proveniência histórica, estação ambígua, ou mínimos sem corroboração. Não aceitar estimativas de trechos somadas como itinerário integrado.

## Correção de review — isolamento de pendências

Tempos com crosscheck_pending permanecem visíveis na cobertura documental e nos detalhes, mas não entram nas médias, conjuntos comparáveis ou vantagens REC02/REC07/REC09. REC10 mantém a distinção documental/utilizável. REC05 cria tarefa source_crosscheck para esses pares; a comparação UX87 não os inclui no conjunto comum. A validação exige estações nomeadas equivalentes (sem colapsar estações distintas), ou cidades compatíveis para ônibus direto, relação de feed declarada coerente, e separa concordância entre mínimos de concordância com duração de um serviço. Não confirma operação de 2027. Expectativa de cobertura permanece 247/228; CI é necessária.
