# DATA51A — Auditoria integrada de suficiência para decisão

## Plano executado e limites
Base inicial main `6e88b76260bc1b8daadeb7ebbdf70f5ecc82e25e` (FIN05E mergeada). Autorização do usuário para implementar DATA51A, não para merge. Objetivo: orientar pesquisa para escolha da cidade-base, não alterar a política nem confirmar a viagem.

Contratos revisados: DATA46B/candidate_coverage_audit, DATA47D (já incorporada pelo produtor), REC08, REC12B/REC10, REC12D1, DATA50A/DATA50B2 e auditorias DATA47C/E, DATA48A, DATA49A/B. A auditoria usa a cesta pública REC12 (13 destinos, 34 bases) e baseline de 7 destinos centrais/obrigatórios + 3 dimensões por base, total 340 requisitos. Não é a lista privada. Paris obrigatório é cenário opcional separado, sem alteração de preferências.

## Arquitetura
- `tools/audit_data51a_decision_readiness.py`: orquestra recomendação, auditoria econômica e direcional uma vez por execução. Usa o mesmo overlay REC06 para REC12B, REC08 e recuperação esparsa REC12D1; fontes econômicas carregadas uma vez. Preserva DATA47D como autoridade da fila, DATA46B como autoridade da baseline, REC12B como autoridade de classificação.
- Extensões retrocompatíveis: audit_candidates aceita snapshot opcional e detalhes de moradia vindos diretamente do REC08 (sem novos cálculos); audit_rec12d_evidence expõe papéis/estratégias das ocorrências de lacunas que já contava.
- Consolidação: associa pares ordenados às pesquisas DATA47D existentes; pares residuais têm prioridade editorial explícita, não substituem prioridade canônica. Um par pode atender várias ocorrências e contextos. Não somar os dois denominadores como esforço. Preserva itens deferred, bloqueios de produtor, cenário e confirmação futura. Não assumir simetria, não inventar totais, não selecionar finalistas.
- Histórico: comparação agregada com CI DATA50A 47679161356 (70 pendências, 6 baselines completas; 36 rotas, 16 moradia, 11 remoto, 7 alimentação) somente na mesma cesta pública e núcleo. Não é replay histórico exato nem prova de impacto isolado DATA50B2. Recorte DATA50B2 de cinco cidades tem denominador ferroviário distinto do assessed REC12B; não misturá-los.
- Gate REC12D2: documentação completa não prova comparabilidade dos dois cenários; se nenhuma hipótese passa os bloqueios documentais, adiar; se houver hipótese sem bloqueio evidente, apenas piloto semântico antes de implementar. Nenhuma autorização automática.

## Execução
```bash
python -m tools.audit_data51a_decision_readiness --format summary
python -m tools.audit_data51a_decision_readiness --format json > /tmp/data51a.json
python -m tools.audit_data51a_decision_readiness --format markdown
python -m tools.audit_data51a_decision_readiness --paris-mandatory --format summary
```
O JSON completo preserva dados de origem, fontes, datas, termos, rubricas, hipóteses, lacunas, pares e denominadores; Markdown/summary são visões compactas, não novos cálculos. Não versionar o JSON integral. Prioridades dos lotes canônicos não são reclassificadas. Não interpretar contagens de referências como imóveis independentes.

## Resultados
Pendente de execução real na CI do PR. `tests/test_data51a_decision_readiness.py` executa a auditoria pública, imprime DATA51A_SUMMARY e DATA51A_RUNTIME, verifica conservação, denominadores, ausência de mutação e serialização. Cenário Paris tem teste de escopo; a execução integral opcional ainda deve ser medida. Nenhuma coleta externa, dados privados, UI, política, orçamento ou roteiro alterados. Antes do merge registrar resultados efetivos e review rigoroso; não declarar gate operacional aprovado sem evidência.
