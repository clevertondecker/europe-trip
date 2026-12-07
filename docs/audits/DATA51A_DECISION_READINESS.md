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

## Correções do review e evidências anteriores à nova CI
- Falha real em 47866785192 / job 146795139778: Luxemburgo utiliza `luxembourg_city` no catálogo e `luxembourg` nas consultas direcionais. Join via canonical_destination_id, preservando IDs originais e rejeitando colisões/estratégias duplicadas; também aplicado ao cruzamento de pares e tarefas.
- Pesquisas canônicas adiadas e pares sem sinal competitivo/imperdível ficam em fila condicionada separada; preservadas ocorrências, razões e fontes. Não reativar automaticamente. Prioridades DATA47D permanecem originais.
- Histórico verificado no job 146176010438 do run 47679161356 (HEAD 85cf8f0e): mesma lista exata de 34 IDs, 13 destinos, sete destinos centrais, 340 requisitos. Código de candidate_coverage_audit, rec10_recommendation_policy, audit_rec12_recommendations e city_research_round2 idêntico entre HEAD histórico e main 6e88b76. Comparação agregada condicionada também aos denominadores e dimensões; não é replay de dados.
- CI anterior 47866785192: teste DATA50A aprovado, 59 pendências (25 rotas, 16 moradia, 11 remoto, 7 alimentação), 281/340 (82,65%); 7 baselines completas: Colmar, Karlsruhe, Lille, Metz, Mulhouse, Nancy, Strasbourg. REC12D1 aprovado: 204 hipóteses, 148 com ausências/inutilizáveis, 56 apenas contextuais, zero candidatas sem bloqueio documental. Esses dados vêm dos produtores existentes, não da DATA51A integrada, que falhou naquela CI.
- Gate REC12D2 agora usa ocorrências individuais do mesmo grupo de destinos, sem novas consultas; lista base/grupo/estratégia e bloqueios de ambas, sem autorização de implementação. Markdown destaca grupos de pesquisa, bloqueios, lotes de estadia/logística e condicionados.
- Testes de alias, coorte histórica, fila condicionada, gate bilateral, execução integral Paris e determinismo entre execuções independentes. Resultados finais da nova CI ainda pendentes.
