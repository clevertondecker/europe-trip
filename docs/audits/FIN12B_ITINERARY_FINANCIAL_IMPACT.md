# FIN12B — Auditoria de implementação (13/12/2026)

## Escopo e integração

PR #466, base sincronizada `2c6d24114b96dab42d9359404a13118a05109558` (FIN12A + UX145).
FIN12B não recria a consulta de passeios/cotações da UX146 #469. Não foram alterados route_budget_ui.py, financial_quotes_ui.py, quote_research_ui.py nem produtores de preços e moradia. Na comparação com UX146 `4626f474`, o único arquivo comum é app.py: FIN12B acrescenta contexto financeiro da execução e encaminhamento do roteiro predefinido perto da inicialização; UX146 altera o expander de auditoria perto das telas financeiras. Hunks distintos; ainda necessário validar a combinação após o merge de uma das branches.

## B1 — Fluxos integrados

- itinerary_flow_ui.py e ux_planning_journey_ui.py: inclusão individual e lote, edição de atrações, remoção, período e datas.
- my_outings_ui.py, explorer_dialog_ui.py, attractions_ui.py, discovery_ui.py, outing_guide_ui.py: entradas secundárias de passeios/experiências e calendário, guardas de edição e feedback existente.
- planning_context_ui.py, city_decision_ui.py, base_explorer_ui.py, travel_advisor_ui.py: configurações, base, duração e adoção de propostas.
- scenario_board_ui.py, active_preset_ui.py, predefined_budget_ui.py: revisão e adoção de alternativas e roteiros predefinidos.
- smart_calendar_ui.py: revisão de proposta de datas.
- ux48_weekend_groups_ui.py: edição, criação, remoção e importação de grupos, pernoites e bases temporárias; nome, notas e status editorial não acrescentam confirmação financeira.
- italy_honeymoon_ui.py: revisão existente da proposta italiana.

O adaptador de UI transitório conserva um candidato e seu contexto, não cria armazenamento, ledger ou motor de preços. O primeiro clique material prepara operações puras; o único clique de confirmação chama confirm_financial_review; o retorno estruturado do domínio é reutilizado. Prévia de grupo-only mantém plano e sidecar distintos. Mudança de revisão, identidade, seleção, grupo ou adoção invalida a revisão. Na confirmação, recalcular pelos produtores canônicos e reler a coleção privada quando existem vínculos ativos; o token inclui resultados, premissas públicas e revisões relevantes das cotações. Não reutilizar current_report sem prova de equivalência; a implementação escolhe sempre recalcular. Sem projeção disponível, não confirmar por fallback. Cobertura parcial legítima permanece permitida. Não alterar política de invalidação da FIN12A nem expandir adoções privadas. Limpeza transitória no fluxo de restauração/identidade existente.

## B2 — Apresentação e consulta

Antes/depois das parcelas consideradas, variação aritmética identificada como parcial quando aplicável, ocorrências compartilhadas comprovadamente mantidas, pendências e impacto sobre adoções. A variação conhecida de uma viagem agrupada aparece no resumo apenas quando a diferença do grupo explica a diferença monetária exibida; não há rateio inventado. Provisão, recomendação, reserva, caução e pendências completas em detalhe. A consulta em Logística e custos calcula a projeção somente por solicitação explícita e encaminha ao fluxo público Visão financeira quando a atribuição não é inequívoca. Referências de logística continuam identificadas como referências.

## B3 — Evidências e limites de validação

- Novos testes tests/test_fin12b_review_flow.py: cancelamento, confirmação única, rejeição de contexto obsoleto, relatório incompatível com mesmo FX, indisponibilidade de fonte/projeção, edição editorial e contagens de chamadas. Testes de interação existentes adaptados à confirmação material sem retirar verificações do resultado.
- Medições específicas instrumentadas: preparação (duas projeções), confirmação (duas projeções), rerun sem mudança (nenhuma nova projeção), leitura privada condicionada a vínculo ativo; teste de troca de candidato e indisponibilidade. Tempos registrados nos testes como amostras, não medianas nem latência de produção.
- HEAD intermediário `3fc23d4164c399df74059a75b2620229cc1b508a`: [QA visual FIN12B](https://github.com/clevertondecker/europe-trip/actions/runs/49163145969) aprovada em desktop 1440×900, mobile 390×844 e ultrawide 3440×1440; [benchmark UX135C](https://github.com/clevertondecker/europe-trip/actions/runs/49163145485) aprovado. Checks estáticos aprovados; suíte completa e QA global/comparação foram canceladas por commits posteriores, não contar como aprovadas. Artefatos visuais baixados e inspecionados nas três resoluções: prévia preservou o roteiro, cancelamento preservou o roteiro e confirmação removeu Amalfi no cenário sintético. Painel sem overflow horizontal; no celular a primeira pendência italiana extensa ocupava espaço excessivo. Ajuste posterior `a07f1aa` compacta o assunto da pendência, preservando o texto completo em Detalhar impacto. Também corrigidos guarda de group_id e destino da navegação contextual.
- CI, QA visual e benchmark devem concluir no HEAD definitivo; não transferir aprovação do HEAD intermediário. Não há validação com dados privados reais nem benchmark de latência de rede de produção. Fluxo combinado com UX146 deve ser revalidado após integração. Sem merge automático.

## Estado

B1 e B2 implementados; B3 possui testes, instrumentação, QA visual real intermediária e revisão estática. Gate de encerramento depende dos resultados no HEAD definitivo e do review integrado. Manter PR em draft até as verificações.


## Review complementar — correções (6322216925)

HEAD de referência fd6d6e9: QA específica desktop/mobile/ultrawide, QA global, QA de comparação e UX135C aprovadas; CI integral ainda não concluída no momento da revisão. Correções no HEAD a51d1a2 e nesta revisão:

- P1: incluir tarifas direcionais históricas com incidência perdida, inclusive quando o destino removido desaparece do relatório. Distinguir decisão histórica e cotação privada nos detalhes, sem modificar a política de invalidação. Regressão utiliza referência real do replay FIN06B, confirma remoção/reintrodução e verifica estado a revisar.
- P2: consulta do grupo une as pendências canônicas dos membros e do grupo sem repetir textos idênticos, mantém subtotal agregado e nenhum rateio.
- P2: comparar serviço compartilhado por origem/destino, papel e janela/data, ou hotel/local/data/noites; preservar valor nativo, FX, quantidade, fonte e condições. Permitir apenas diferença de até um centavo com arredondamento cumulativo comprovado; sequência de ledger não é identidade de serviço. Regressão usa projeção real do grupo Alpes e perturba somente centavo alocado, testa data e valor alterados.
- P2: ferramenta tools/benchmark_fin12b_review.py mede cinco repetições de preparação, confirmação, rerun inalterado, troca, cancelamento, autoridade privada disponível/indisponível e retorno da fonte. Registra amostras, mediana, mínimo/máximo e ambiente no artefato existente UX135C. Baseline é a revisão canônica direta no mesmo fixture e runner (a interação FIN12B não existia na main); contagens exatas de projeções, leituras e commits são gates. Não representa latência de GCS nem do navegador. Sem novo workflow paralelo; preservar comparação UX135C e seus limiares. Resultados numéricos ainda não observados neste HEAD.

As correções são localizadas no adaptador de UI, regressões e benchmark. Nenhuma alteração no motor financeiro ou módulos sob responsabilidade da UX146. Validar CI, QA, benchmark e integração conjunta antes do merge.

## Fechamento do review 6322704189

- P1: grupos com qualquer membro repetido em outra viagem não têm subtotal contextual inequívoco, inclusive ao consultar um membro exclusivo. A consulta devolve indisponibilidade e usa o encaminhamento existente. O resumo antes/depois só restringe o valor ao grupo quando não há sobreposição em nenhum dos relatórios. Sem cálculo paralelo ou dependência da UI da UX146.
- Regressões para A em G1/G2, B e C exclusivos, grupo independente e delta coincidente no resumo. Aguardam execução no novo HEAD.
- Benchmark do HEAD 601a388 (run 49173510746): medianas de preparação 169,371 ms, confirmação 164,271 ms, troca 170,218 ms, rerun 0,259 ms e cancelamento 0,051 ms; cinco repetições em fixture, não latência de rede. CI e QA visual automatizada aprovadas nesse HEAD anterior.
