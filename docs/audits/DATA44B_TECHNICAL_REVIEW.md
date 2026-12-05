# DATA44B — revisão técnica após segundo lote

HEAD anterior 5997ecc019ae058d643a1ad8494743abb4c97619; CI 46879781648 falhou em dois testes: Nancy–Interlaken já tinha outra referência selecionada de 290 min. Removida nova linha de 370 min e composição ativa; pesquisa rejeitada preservada no manifesto. Não modificar precedência ou afrouxar teste de ganho.

## Revisão de arquitetura e dívida técnica
- P1: contagem por ausência no REC06 não prova lacuna no motor (Nancy). Corrigido com retirada e assert explícito de paridade; o teste real deve provar os 20 ganhos, não somente presença de linhas.
- P2: bloco de ~300 linhas de fatos anuais dentro de `rec06_composed_rail.py` tornava cada rodada uma edição de código. Movido para `data/rec06_reviewed_annual_rail_2026_12.json`, carregado sob demanda/cache; preservar igualdade com referência curada separada dos candidatos, não gerar referência a partir do próprio dado. Tipos de página, dia da semana e duração/trocas reforçados. Nenhuma nova engine.
- P2: remoção dos dados ativos de Nancy não deve deixar captura e estação órfãs. Removidas somente entradas não referenciadas e registro de direção/serviço Nancy; preservada trilha de auditoria.
- P2: segundo lote usa `secondary_complete_option` já existente; não promover a ferrovia, mínimo, data ou serviço oficial. O manifesto separa opção publicada e fonte oficial de contexto do último trecho. Não é corroboração independente da duração. Teste diferencia células ferroviárias e não ferroviárias e preserva aritmética de mínimos. Evita criar outro contrato multimodal.
- P2: regras de estação/serviço continuam listas editoriais revisadas, dívida de escalabilidade herdada. Não migrar todas as tabelas nesta rodada; uma revisão posterior pode consolidar registros sem alterar validação ou introduzir mecanismo de autoaprovação.
- P2: fontes secundárias podem mudar; 1 opção histórica de Thionville (cache de cinco meses, variantes de parada) está explicitamente rotulada. 9 opções dependem da qualificação existente e da CI; não se afirma operação, ligação garantida, nem mínimo. Haut-Koenigsbourg permanece pendente devido ao calendário sazonal e divergência de escopo das fontes.
- Revisão documental: opções integrais e extremos registrados no manifesto; contexto Fluo 816 e RGTR 180/181 não prova horários integrais. Tandel Schoul temporariamente indisponível; não usar alternativa via Bitburg. Nenhum preço, retorno, validade 2027 ou confirmação independente inventados.

## Validação
20 novos registros propostos (11 ferroviários compostos, 9 opções secundárias). Projeção 262→282/374, 853→873/2006. Ainda não confirmar +20 antes da CI. Conferir dados antigos, cobertura e comparações no HEAD corrigido; review estático não substitui CI. A prioridade é qualidade e não maquiar cobertura.

## Revisão adicional de manutenção

Consolidado o registro de estações e serviços em uma única definição (as entradas da rodada anterior são preservadas); direções derivadas das triplas de serviços. Verificação independente da equivalência dos conjuntos antes/depois. Eliminada a duplicação das asserções de delta e paridade DATA44A/DATA44B em helper exclusivo de testes, preservando testes específicos e logs de cada rodada. Ainda há expansão editorial do registro de serviços, intencionalmente fail-closed; uma futura extração para dados versionados pode ser avaliada quando houver escala suficiente. Nenhuma alteração no catálogo nem em regras de recomendação nesta correção.

## Follow-up review

Historical REC06 routes checked against main 8ef3eb97. Thionville–Vianden withdrawn from active data pending reconciliation; 19 proposed gains, 281/374 priority and 872/2006 global, not measured until CI. Shared corridor contexts consolidated in the manifest. Annual registry structural checks and REC10 qualification invariants added. Target remains 20; one additional independently supported option is needed. No merge until CI and evidence review.

## Final candidate

Nancy–Riquewihr: 185 min published complete train/bus option, matching French and English Rome2Rio versions; official Fluo 816 forward endpoints confirmed, Christmas restrictions noted. No dated service or independent duration confirmation. Candidate added under existing contract; exact delta and REC10 parity tests must prove gain. 20 proposed, not yet confirmed.

## CI correction — Nancy–Riquewihr

CI 46902888825 ran 1797 tests (1 failure, 3 skips). Nancy–Riquewihr did not change the actual coverage row. Remove active record, preserve full rejected documentary evidence, preserve exact delta and existing selection semantics. CI DATA44A log on that HEAD reported 281/374 and 872/2006 actual usable with DATA44B present. Target remains 20; 19 gains retained. Next candidate must be selected from full inventory of unusable priority pairs, not absence from REC06.
