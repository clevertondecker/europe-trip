# FIN09D — auditoria inicial e incremento de implementação

Base bca0c39, FIN09B mergeada. FIN08 já possui planning_reserve_summary; o ledger e as decisões não devem ser recalculados pela UI. Este incremento reutiliza esse produtor, com reconciliação de reservas, dispersão de pernoites já incluídos, alternativa separada FIN04A (sem somar provisões concorrentes) e stress parcial de moeda demonstrada. As faixas de moradia e Itália permanecem no contrato original. A taxa da adoção não é reprecificada.

Baselines de referência confirmados na FIN09B: Sélestat 45/50/65 dias, férias 30, Itália 15, EUR6,30 e CHF7,10: R$88.974,90 / R$94.870,97 / R$103.457,34; +R$1.491,00 para uma noite de Interlaken explicitamente atribuída; caução R$630,00. Não são replays executados neste HEAD. Risco cambial limitado à parcela automática cuja proveniência reconcilia com o ledger, excluindo BRL, manual/adotado, reservas, ajustes e custos desconhecidos. +5/+10% são hipóteses editoriais, não previsões nem incrementos automáticos ao caixa recomendado.

Pendências: integração visual, verificar consumidores, testes dirigidos, replays, QA e CI no HEAD final; ausência de preço não resolvida nesta tarefa. Não mergear.

## Review formal do HEAD e455948
- P1: contexto do envelope não verificava base/duração nem subtotal de passeios contra o ledger; corrigido.
- P1: faixa de pernoite podia ser produzida a partir de proveniência não reconciliada/duplicada e omitia falhas de qualificação; corrigido.
- P2: faixa alternativa FIN04A menor que provisão pode aparentar economia; preservar recomendação principal e explicitar cobertura parcial, inclusive caixa com caução conhecida.
- P2: stress cambial não exibia o montante fora de escopo; decomposição de parcelas expostas, BRL documentado, parcelas não reprecificadas e rubricas desconhecidas. Origem ausente em passeios não é automática.
- P2: não aplicar banda de moradia sobre taxas/utilidades editadas; validar origem. Testes de caução zero/desconhecida, escopo e proveniência corrompida.
- Não altera preços, frequências, ledger, metas, adoções nem catálogo. Cotações permanecem fonte por rubrica. CI e replays do novo HEAD ainda não confirmados.

Complemento do review: o escopo de apresentação inclui data de partida e cenário financeiro, sem persistência adicional. Faixa FIN04A só é admissível com passeios pendentes. Regressões dirigidas à absorção da margem italiana em ambos os limites e paridade com Simulações foram adicionadas. Logs do HEAD e455948: os cinco testes FIN09D originais apareceram como ok no shard 2, mas o workflow foi cancelado após atualização; não constitui validação do HEAD final.
