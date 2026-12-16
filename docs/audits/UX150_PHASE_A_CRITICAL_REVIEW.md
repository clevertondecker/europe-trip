# UX150 — Revisão crítica preliminar (fase A)

Escopo: revisão do mantenedor de 16/12/2026, 19 seções, PR #480 HEAD cc2bcb93c7fe35543ca1d2b2b82c062fc37a6005; main 1a67840826fc122a5678e36849bee135f3861101. Leitura de AGENTS.md e inspeção estática dos consumidores indicados; as três capturas do mantenedor são evidência visual externa, não reprodução independente. O ambiente local não resolve github.com (git ls-remote falhou); não houve execução local da aplicação, testes, medição ou inspeção de novas capturas. A reprodução de navegador e validação da proposta ainda são gates abertos. Não acessar plano privado. Nenhuma mudança produtiva.

## 1. Matriz de decisão da revisão

| Item | Evidência estática e decisão | Validação exigida |
|---|---|---|
| 1 — três responsabilidades | Aceitar: Visão financeira responde custo, Simulações impacto, Cotações evidência. Sem nova página. Preservar navegação e agenda atuais. | Tarefas reais, handoffs e inspeção de tela. |
| 2 — histórico | Confirmado: official_budget_model.py:29–64 retorna cenário da planilha + excedente conhecido; duração de referência e do plano são independentes. app.py:1991–2014 rotula três métricas como oficiais. Aceitar rótulos naturais apenas na apresentação, distinguindo planilha histórica ou sincronizada da estimativa atual. | Replays 60k/70k, 65/70 dias, avisos de cobertura. |
| 3 — simulação histórica | Confirmado: app.py:1988–2090 executa result, render_budget_composition e usa composition como gate/insumo para cálculo da alternativa; budget_composition_ui.py:8–46 produz compose_budget e renderiza. Adaptar: separar pontualmente chamada ao produtor e renderização de relatório pré-computado, preservar retorno/API se consumidores exigirem. Não remover result, origins, composition, timing_conflicts, mode ou dependência de FIN03A sem teste. | Contagem de chamadas e paridade de ledger; erros de conciliação/import e modos existentes. |
| 4 — meta | Confirmado: app.py:1564–1569 inicializa meta com scenario cap; route_budget_model.py:534–542 suprime diferença em certos escopos parciais/researched; financial_comparison_ui.py:39–45 já consome diferenças. Aceitar meta opcional, sem preenchimento imposto nem nova persistência; não reinterpretar None como zero. | Ativar/desativar, valores explícitos anteriores, nenhuma alteração de despesas, ausência de diferença quando indisponível. |
| 5 — cotações | Confirmado: quote_research_ui.py:98–125,383–413 mostra carregar/atualizar, texto e formulário só após leitura. Adaptar rótulo ao estado e ação de cadastro após leitura válida, sem botões concorrentes. Reutilizar sessão já implementada. | Estados ausente, vazia, preenchida, falha, sem permissão, desatualizada. |
| 6 — privacidade | Confirmado: financial_quotes_ui.py:281–308 monta todas as tabs; quote_research_ui.py:75–125 separa leitura autoritativa condicional e gestão. Rejeitar auto_load=True indiscriminado e nova leitura privada implícita. Preservar leitura autoritativa existente (uma por avaliação) e cache somente para consulta. | Spies de load/save por rerun, ausência de novas chamadas; identidade, CAS e stale. |
| 7 — órfãs | Confirmado: quote_research_ui.py:389–400 usa (data or {}) e calcula ausentes antes de saber se data foi carregada. Texto atual já admite indisponibilidade, mas lista não distingue evidência. Adaptar status e ações: ausente só após leitura autoritativa válida ou estado válido adequado; cache stale nunca comprova exclusão; revisão incompatível conforme contrato. | Fixtures com ponteiro ativo, leitura ausente/falha/retorno válido, revisão divergente, remoção voluntária sem mutação implícita. |
| 8 — fontes | Aceitar apresentação compartilhada com origem explícita; manter catálogo público, dados HOUSING01 por plano e coleção UX38 por proprietário separadamente. Sem migração/schema. Avaliar ocultar filtro técnico em vez de forçar seleção. | Filtros, fontes disponíveis e duplicatas, elegibilidade, fonte/identidade/período preservados. |
| 9 — market_inputs | Confirmado: housing_assisted_ui.py:22–41,63–105 reset_context pode invalidar, restore_once usa store.load e set_archive pode invalidar adoções. Não ativar filtro automaticamente como está. Propor accessor puro e contextual somente para leitura do que já está disponível; restauração e mudança de contexto legítimas continuam em fluxo apropriado. | Spies de restore/load/clear_market_adoptions; contexto incompatível não exibe dados nem muta; alterações reais continuam invalidando. |
| 10 — moradia | Confirmado: financial_quotes_ui.py:68–110 usa net_brl na alternativa e rent no roteiro. financial_quote_handoff.py:78–105 possui housing_snapshot canônico, inclui gross/net/fees/utilities/coverage/deposit. Preferir rótulo comparável de impacto líquido conhecido, detalhes de composição e caveats; solução mínima segura: aluguel explícito em ambos quando não discriminado. | Mesma fixture atual/alternativa, crédito de conciliação, taxas desconhecidas, caução e valores zero vs None. |
| 11 — cidade | Aceitar reforço de escopo: financial_quotes_ui.py:47–66,97–108 separa default_city e janela de pesquisa; seletor posterior não deve mudar orçamento. Não repetir informações quando coincidem. | Colmar salvo, Sélestat pesquisada, alternativa de outra duração; nenhuma escrita. |
| 12 — estados | Aceitar linguagem consistente, sem equiparar consulta, aplicação e contratação. Não criar status de reserva contratada se não há evidência/contrato correspondente. | Adoção, incompatibilidade, retirada, rascunhos, mensalidade vs total. |
| 13 — auditoria | Aceitar redução de duplicações e profundidade. Não ocultar erro de conciliação ou despesa pendente; preservar planilha, tabela e premissas. | Capturas expandidas e recolhidas, teclado, avisos acionáveis. |
| 14 — FIN15B | Aceitar independência: #479 altera produtores/qualificação; não modificar catálogos e regras. | Conferir diff concorrente, rebase/replay no HEAD integrado. |
| 15–18 — incrementos/testes/arquitetura | Aceitar quatro incrementos revisáveis, sem desmembrar prematuramente. Rejeitar refactor geral, stores/schema e novo simulador/ledger. | Paridade, QA, CI e review formal. |
| 19 — gate | Aceitar. Esta revisão é preliminar: reprodução e métricas ainda não verificadas. Aguardar confirmação após completar diagnóstico; sem fase B. | Inspeção das capturas e registro das limitações. |

## 2. Decisões arquiteturais propostas

- Manter internamente cenários 60k/70k, official_budget_projection, official_simulation_result, scenario_total, resolve_french_budget, compose_budget, simulation_origins, simulation_evidence_inputs, ledger de rota, fallback, conciliação, regras de adoção e estado persistido. Não renomear APIs internas por UX.
- app.py:1553–1556 mantém modo explícito de cálculo histórico, que é uma decisão funcional (não só métricas). NÃO retirar nesta entrega por padrão: manter em controles avançados, claramente identificado, até provar ausência de tarefa legítima, compatibilidade de rascunhos e equivalência de resultados. Retirar o painel duplicado de métricas da posição de destaque é diferente de remover esse modo. Controles históricos de passeios (1952–1974) precisam permanecer acessíveis se têm efeito no cenário escolhido.
- Separar apresentação de composição com a menor mudança compatível: produzir o relatório uma vez no ponto atual de avaliação, passar ao renderizador read-only; preservar a produção adicional da alternativa fundamentada quando necessária. Não prometer uma única chamada global porque há dois cenários distintos. Não colocar cálculo atrás de botão/expander. Caso um relatório esteja indisponível, conservar comportamento de segurança, não fabricar composição.
- Meta: preservar o controle existente, preferir campo inicialmente sem valor quando não há meta explicitamente escolhida (validar versão do Streamlit), manter valores explicitamente escolhidos em rascunho. Não usar 70k/80k como preenchimento. Comparar apenas a grandeza já admitida no contrato de diferença da alternativa; quando não comparável, mostrar "Estimativa parcial — comparação ainda indisponível". Não calcular nova diferença sobre envelope provável/recomendado por conveniência. Se o contrato fundamentado nunca permitir comparação útil, documentar para PR financeiro independente. O envelope já existe em financial_dashboard_ui.py:272–320 (planning_reserve_summary); recomendação e caixa com caução separados, não são custo final.
- Privacidade: não habilitar auto_load. Reutilizar contexto UX38 válido; rótulo "Acessar minhas cotações" na leitura inicial e "Atualizar" quando carregado. Sem coleção válida, não habilitar nova cotação que dependa de CAS; oferecer acesso, não falso vazio. Falha de atualização mantém dados de sessão apenas para consulta; respeitar as restrições existentes e investigar quaisquer ações ainda habilitadas. Contexto UX38 usa identidade + store.key, filtra por plan_id; HOUSING01 usa identidade + plan_id. Não compartilhar dados entre escopos. Leitura autoritativa atual de adoções ativas permanece separada; não criar uma nova para enriquecer UI.
- Moradia: accessor puro retorna dados de sessão somente se contexto atual coincide, sem reset_context, restore_once ou invalidação; não alterar market_inputs global (consumidores financeiros podem depender de seu contrato). Ação explícita de recuperar quando necessária, reusar fluxo legítimo de HOUSING01. Preferir fontes disponíveis selecionadas sem leitura adicional, filtros compactos; manter catálogo público acessível. Usar housing_snapshot para mostrar composição conhecida sem agregação nova; se indisponível, rotular rent como aluguel e não inferir taxas.
- Estados de adoção: usar snapshot autoritativo que o produtor já fornece quando presente; se indisponível, status "não foi possível verificar". Diferenciar cotação inexistente em leitura válida de divergência de revisão, e preserve a ação explícita de remover vínculo. Não apresentar cache como prova de inexistência.

## 3. Esboços de UX (não são capturas)

Visão financeira:
```
Estimativa do roteiro atual · 65 dias · 2 pessoas
[Subtotal considerado] [Quanto reservar — indicação]
Despesas pendentes: [Ver o que falta]
Composição: Itália | Temporada | Compartilhadas
Detalhes: Fontes e condições | Histórico e conciliação
```
Simulações:
```
Roteiro atual × alternativa | [Editar alternativa]
[Estimativa atual] [Alternativa] [Diferença comparável, se disponível]
Itália | Temporada | Geral
Geral > Meta opcional [ ] [Valor escolhido]
Detalhes > Histórico e conciliação (recolhido; tabela compacta)
Controles avançados > Base de cálculo histórica (se necessária)
```
Cotações pessoais:
```
Guarde preços encontrados e compare antes de escolher.
Não carregada: [Acessar minhas cotações]
Vazia após leitura: [Nova cotação]
Com registros: [Nova cotação] [Atualizar] | lista e detalhe
Falha: leitura indisponível [Tentar novamente]
Sessão desatualizada: consulta apenas [Atualizar]
```
Moradia:
```
Considerado no roteiro: Colmar · 49 noites
Impacto líquido conhecido: [valor do ledger, se disponível]
Aluguel | taxas | utilidades | conciliação | caução fora da despesa
Pesquisar: Sélestat · 49 noites (não altera o roteiro)
[Fontes de hospedagem ▸] — referências públicas e pessoais disponíveis
Lista e detalhe | [Preparar hipótese] quando elegível
```
Alternativa mínima caso a composição não possa ser reaproveitada: mostrar "Aluguel considerado" nos dois contextos e detalhes existentes sem novo cálculo.

## 4. Plano incremental sujeito ao aceite

B1 vocabulário e histórico: reduzir métricas redundantes, separar produção/apresentação pontual, preservar modo avançado e meta opcional. B2 cotações: estados, ações, classificação da adoção e chamadas privadas. B3 moradia: accessor puro, fontes compartilhadas, escopos e housing_snapshot. B4 integração: replays, testes, QA e review. Não iniciar B1 antes de aceite após diagnóstico de navegador. Comparar alternativa menor (só rótulos e recolhimento) com a separação de apresentação; escolher a menor que atende às tarefas sem perder contratos.

## 5. Gates pendentes

Reprodução independente e inspeção de capturas do roteiro sintético (desktop, mobile, ultrawide), com histórico aberto, cotações não carregadas, moradia e alternativa. Medir cliques, scroll, profundidade de expanders e estado da coleção; não atribuir números sem observar. Validar fixtures de identidade, stale, CAS, falhas e efeitos de market_inputs. Fixar baseline de ledger 60k/70k, 65/70 dias, 49 noites, alternativa, fallback, meta, adoções, taxas/utilidades/caução; reexecutar após B1–B4. Testes e CI ainda não executados nesta revisão. O workflow de diagnóstico, se adicionado, usa as fixtures existentes isoladas da rede; não comprova novas capturas até inspecionar artefatos. Não declarar fase A concluída nem dar aprovação de implementação.

## 6. Fonte da revisão

As decisões acima incorporam as 19 seções do texto do mantenedor enviado em 16/12/2026. Complementam o prompt original com precedência quando conflitantes: principalmente não ativar auto-load, não ativar automaticamente market_inputs, manter modo histórico funcional até provar desnecessidade, corrigir estados de adoção e escopo monetário, meta sem imposição. Nenhuma alteração financeira, pesquisa ou migração.


## 7. Baseline visual e início autorizado de B1

O mantenedor autorizou iniciar a implementação após a revisão preliminar. Run [49681254232](https://github.com/clevertondecker/europe-trip/actions/runs/49681254232), HEAD documental 42b46b1: três jobs concluídos com sucesso. ZIPs desktop 16947360605, mobile 16947020993, ultrawide 16946996052 baixados, integridade CRC verificada; manifests com SHA correto, seis cenários cada (finance, quotes, quotes-private, quotes-linked, simulations, simulations-alternative), sem erros registrados. Inspecionadas 12 capturas (quotes-private/001, quotes/001, simulations-alternative/001 e simulations/ux147-general-expanded, nos três perfis). Confirmados tela de cotações pessoais pouco acionável sem autenticação, controles técnicos de moradia e espaço/hierarquia de comparação. As capturas gerais não reproduzem a abertura do bloco histórico específico nem o estado autenticado não carregado da captura do mantenedor; a evidência destes pontos continua estática + captura fornecida. Medições de tarefas/scroll e reprodução dirigida ficam pendentes de QA adicional. Nenhum dado privado usado.

B1 iniciado com intervenção mínima: app.py e budget_sections_ui.py substituem cartões históricos por resumos compactos com rótulos explícitos e preservam valores, avisos, tabela e composição existente. Mantido modo histórico avançado, cálculo de result e compose_budget; não separar produtor apenas para fins cosméticos, pois a composição continua visível para auditoria e consumida pela alternativa. Meta opcional começa vazia quando nenhum valor foi escolhido; estado existente e contrato de cálculo mantidos. Teste UX127 conserva as verificações numéricas e de navegação, atualiza os rótulos e verifica ausência de meta imposta. Validação do novo HEAD pendente. B2/B3/B4 permanecem abertas.

## 8. B2/B3 — implementação incremental

- B2 (2a898fb, c0557ab, 552da3d, 72f913d): acesso explícito com ação adequada ao estado, cadastro em coleção válida, falha de leitura não equivale a vazio, bloqueio de gravações/adoção quando refresh falhou, inclusive defesa em _persist; mantém rascunho e remoção voluntária de adoção. Leitura autoritativa existente não substituída por cache. Classificação de vínculo baseada no snapshot autoritativo quando disponível; revisão incompatível, ausência comprovada e indisponibilidade distintas. Sem novo acesso privado implícito. Testes existentes ampliados para ausência de leitura inicial, erro, rascunho, CAS e descrição de adoções.
- B3 (1420bbd, b14e1b4, c9ab31e, 9aec06d): consulta de fontes pessoais já disponíveis via session_market_inputs, sem reset/restauração/invalidação; recuperação permanece ação explícita. Filtros agrupados/recolhidos e nomes de origem sem códigos internos na consulta. Referências públicas permanecem presentes. Mantido market_inputs nos consumidores existentes; nenhuma mudança de armazenamento. Moradia atual e alternativa usam snapshot canônico (líquido conhecido, bruto, aluguel, taxas, utilidades, conciliação, caução), fallback de memória legada explicitamente rotulado como aluguel. Cidade pesquisada independente do escopo financeiro. Testes incluem isolamento por identidade/plano, não mutação, valor líquido canônico, filtros sem restauração e troca de cidade.
- B1–B3 implementados, ainda não considerados validados. Execuções anteriores foram canceladas por novos commits; B4 precisa CI no HEAD final, capturas dirigidas, regressões e review. Não alegar paridade comprovada antes de obter resultados. Nenhuma alteração em preços, catálogos, produtores financeiros, plano privado ou merge.

## 9. B4 — revisão e evidência intermediária

- Execução visual [49683063041](https://github.com/clevertondecker/europe-trip/actions/runs/49683063041) aprovada nos três perfis, HEAD 9c75376 (B1–B3). ZIPs 16947047791, 16947368363 e 16947022723 com CRC válido; manifests confirmam SHA e 18 cenários executados sem erros (seis por perfil). Inspecionadas 15 capturas dos primeiros tiles de moradia, cotações privadas sem conta, cotações vinculadas e simulações atual/alternativa. Identificados rótulo de moradia truncado no mobile e rótulo de acesso que permanecia na primeira renderização após carregar. Corrigidos por métrica mais curta com escopo na legenda e rerun apenas após atualização explícita de cotações, sem nova leitura automática no fluxo de consulta. Preservada a semântica da coleção e dos valores.
- Commit dde0fe0 acrescentou verificação diferencial de ledger em worktrees (mesma base ancestral e HEAD) para cenários 60k/70k, 65/70 dias, alternativa manual, meta explícita e adoção privada sintética disponível/indisponível, e cenários dirigidos de navegador para histórico aberto, fontes abertas e primeira leitura privada ainda não realizada. Amplia contraste aos novos rótulos e inclui modo escuro. O replay compara apenas campos financeiros e cobertura; não substitui AppTests do fluxo real. A validação deve ocorrer no HEAD atualizado.
- Ainda não há comprovação final de CI, replay e novas capturas: execuções anteriores de teste foram canceladas por novos commits. Não declarar PR pronto ou mergeável até concluir os gates. Sem alterações em preços, catálogos, cálculo financeiro ou dados privados.

## 10. Correção dos dois achados P2 do review formal

Após autorização do mantenedor, a recuperação das pesquisas pessoais em Cotações passa a usar ação explícita com resultado por contexto, retry em falha, distinção entre acesso indisponível e coleção validamente vazia e proteção de rascunhos. O caminho novo lê/decodifica antes de alterar contexto, não chama reset/invalidação em falha, não grava nem ativa leitura automática; sucesso mantém a semântica do arquivo HOUSING01. A origem do aluguel é apresentada junto do valor líquido, distinguindo provisão histórica, hipótese manual/adotada, estimativa automática e evidência insuficiente. A indicação se refere ao aluguel, não atribui certeza a todos os encargos. Fallback deixa claro que encargos e caução não estão discriminados. Testes unitários e AppTest incluem leitura falha, sem store, retry, vazio, sucesso, proteção de sessão e classificação de origem. A nova CI e QA são gates pendentes; não foram alterados produtores financeiros nem catálogos FIN15B.
