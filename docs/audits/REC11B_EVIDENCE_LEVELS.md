# REC11B — contrato de qualidade (shadow)

REC11A #308 confirmou 249 documentados, 238 utilizáveis em 374 pares. REC11B não altera esse contrato. Com REC11C no mesmo PR, o classificador é consumido pelo motor depois da qualificação REC10 como metadados aditivos, sem consumo pela UI ou mudanças nos critérios de recomendação; reutiliza o seletor extraído do REC11A e os validadores REC06.

| Nível | Contrato inicial |
|---|---|
| A | Serviço direto oficial datado, integral entre endpoints declarados, com serviço exato e corroboração independente validada. |
| B | Mesmo serviço oficial exato, com corroboração de feed compartilhado; sem afirmar independência. |
| C | Referência já selecionada, com URL e duração válidas: mínimo publicado, histórico ou opção integral secundária; não significa jornada datada completa. |
| D | Sem referência selecionada ou insuficiente para o contrato; não é veto novo de REC10. |
| local | Mesmo município, sem tempo ferroviário artificial. |

A/B são conservadores nesta primeira versão: apenas o contrato de serviço direto exato já validado por REC06, não mínimos de operador, serviços com datas ausentes, ou um mínimo numericamente igual a uma amostra. Distinguir relação de feed e tipo de concordância de completude. Escopo A/B limitado aos endpoints declarados; não pressupõe chegada a uma atração, frequência, tarifa, retorno nem funcionamento em 2027. Mesmo feed não é fonte independente. C não equivale a evidência incorreta; preserva referências legítimas com suas limitações. Não inferir oficialidade por domínio. Anexo não selecionado não modifica o nível. Nenhuma classificação de cidade ou limite foi alterado.

A expansão de B para amostras oficiais integrais com múltiplas pernas requer contrato próprio (identidades, data e calendário, acesso público, continuidade, margens, regras de direção, conflitos materiais). Os três pilotos do DATA39B permanecem fora da cobertura; REC11D deve formalizar e validar esses critérios antes de qualquer promoção. Não usar reconciliação ferroviária direta para esse fim.

Reprodução: `PYTHONPATH=tests:. python -m unittest test_rec11b_evidence_levels -v`. Emite REC11B_PAIR / REC11B_INVENTORY para histórico e live; reconcilia todas as linhas com REC10, mede níveis e relações de confirmação cruzada e verifica ausência de mutação. Esperado histórico A=0, B=5, C=229, D=136, local=4; hipótese de classificação a ser confirmada em CI. Mudanças futuras em live são medidas, não forçadas a repetir o histórico. A elegibilidade por finalidade está formalizada abaixo; ainda não governa o ranking ou a cobertura oficial.


## REC11C — elegibilidade por finalidade

O resultado de evaluate_matrix recebe evidence_quality por candidata, depois de qualify_candidates, sem alterar a seleção REC10, a cobertura histórica, a ordenação ou a aritmética REC02/REC07. O módulo passa a ter consumidor real no grafo de produção (ARCH15E permanece intacto). O classificador não altera células; o campo inclui nível, origem selecionada, limitações, finalidades e cobertura por finalidade com IDs e denominador explícito.

| Finalidade | Admissão inicial |
|---|---|
| Planejamento indicativo | A/B/C e local; C permanece referência limitada, local exige validação de acesso. |
| Comparação ferroviária estrita | A/B somente como insumo de duração de serviço datado exato, nunca como mínimo publicado. Não confirma comparabilidade entre bases; datas, métricas e endpoints equivalentes ainda precisam ser estabelecidos pelo consumidor. |
| Confirmação operacional | Nenhum par: data efetiva, retorno e operação da viagem não confirmados. |

Não há novo cálculo de ranking, média ou equivalência entre bases. Não há substituição da métrica ferroviária atual por amostras de serviço, que não são mínimos. Não há soma de trechos nem promoção de dados. D e local não entram como tempos ferroviários. Os 5 insumos estritos esperados são amostras exatas, não cinco comparações prontas. A matriz histórica deve reproduzir 238/374 indicativos, 5/374 insumos estritos e 0/374 operacionalmente confirmados. O teste REC11C_PURPOSE_COVERAGE verifica esses totais e a integração real sem mutação. A implementação de múltiplas pernas continua reservada ao REC11D.
