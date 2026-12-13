# FIN12A — Consistência financeira entre roteiro, despesas e cotações

## Objetivo e decisão de escopo — revisão integrada 13/12/2026

Atue como Staff Software Engineer especialista em Python, Streamlit, contratos de domínio, planejamento financeiro e arquitetura pragmática. Base da proposta main 04391fd após FIN11A/B/C e UX142; revisão do mantenedor sobre 42db325 e dbec354 aprova a estratégia conceitual e restringe a complexidade. Atualizar com main antes de implementar. Este documento substitui a ordem anterior: reatividade primeiro, consistência e contrato de prévia depois, cotações vinculadas por último e somente no menor escopo seguro. FIN12B #466 depende desta base. Proposta revisada; ainda sem código de produção.

Objetivo: decisões confirmadas no roteiro produzem consequências financeiras corretas e compreensíveis. Alteração relevante pode mudar valor ou somente cobertura; nunca forçar preço nem ignorar destino selecionado. Cotação salva não é despesa, adoção não é contratação/pagamento. O produto é planejamento de uma viagem, não plataforma comercial financeira ou de roteamento.

## Baseline e evidência inicial

Ler AGENTS.md e política de conectividade habitual. Mapear seleção/edição confirmada → TripPlan e sidecar UX48 → referências/adoções → produtor canônico → ledger/envelope → Despesas, Cotações, Simulações e duração. Separar lista de desejos, rascunho, roteiro salvo e alternativa. Reproduzir findings no HEAD de implementação; se resolvidos por outra evolução, preservar solução e testar.

Inspeção estática inicial em main 04391fd:
- planning_session._commit() reconcilia grupos no limite de mutação: valida novos assignments, senão reconcile_removed_outings; após isso atualiza session state e sincroniza legado. A prévia não pode reproduzir uma versão alternativa dessa regra.
- quote_research_model._money() rejeita <=0; validate_quote() exige conjunto exato de campos e end_date > start_date. comparable_quotes() usa campos genéricos e cidade para não hospedagem; quote_difference() depende desse filtro. Exige extensão semântica, não relaxamento global.
- financial_adoption_model.resolve_fares() percorre apenas destinos selecionados e compara escopo/referência atual; não demonstra, por si só, revogação persistente após remover e reinserir. Reproduzir ciclo e investigar arquivo de decisões antes de modificar.
- financial_quote_handoff.remember_simulation() guarda housing recebido e valores de widgets; conferir origem em app.py e seus consumidores. financial_dashboard_model calcula complemento turístico somente com pendências ou cesta vazia, usando max(0, provisão herdada - conhecido). Não confundir residual zero com cobertura.

Baseline executável: FIN11A HEAD 8297b85, CI 49145692560, jobs 151180753703/151180753718; Colmar + Alpes, 15 dias Itália, 20/30 férias, 45/50/55/60/65 dias, EUR6,30 CHF7,10; cinco bases/cesta comum; grupo R$5901,52, delta FIN11A R$2243,60 nos cenários datados. Reexecutar antes de modificar; manter valores corretos, não congelar bugs. Auditoria docs/audits/FIN12A_ITINERARY_FINANCIAL_CONSISTENCY.md: decisões, alternativas descartadas, limitações, evidências e replays observados. Fixtures públicas, nenhum acesso a roteiro privado.

## Incremento A1 — Reatividade do roteiro (primeiro)

Investigar planning_session.py, ux45_outing_contract.py, itinerary_flow_model.py, ux48_weekend_groups_model.py, route_budget_model.py, outing_financial_projection.py, attractions_model.py, italy_financial_projection.py e italy_honeymoon_model.py. Não iniciar expansão de cotações privadas neste incremento.

| Alteração confirmada | Resultado esperado |
|---|---|
| Adicionar destino/experiência com preço conhecido | Incluir apenas despesas aplicáveis |
| Adicionar sem preço | Pendência identificável; não tratar como zero |
| Remover destino/experiência | Excluir ocorrências que deixaram de ser necessárias |
| Adicionar experiência gratuita | Gratuidade documentada distinta de não aplicável |
| Remover membro do grupo | Reavaliar topologia, custos compartilhados e pernoite; preservar o que continua necessário |
| Alterar estratégia, ordem, base temporária, noites | Reavaliar trechos, hotel e quantidade sem duplicação |
| Alterar data/base/duração | Revalidar escopo e referência, inclusive FIN11A CHF; datas incompatíveis não viram visita sem data |
| Alterar wishlist ou texto editorial | Não cobrar desejos nem invalidar escolhas financeiras compatíveis |

Itália: auditar ticket_sample(), priced_visit_scope(), researched_italy_estimate(), flexible_proposal_snapshot e projeção ITA05. Toda visita efetivamente selecionada (Roma, Capri, Pompeia, Ravello e outros IDs existentes) deve ter despesa conhecida, serviço já contemplado, compartilhado, gratuidade documentada, não aplicável ou pendência identificável. Uma visita pode ter vários estados por parcela; desconhecidos não desaparecem. Não pressupor nova diária, ingresso ou transporte opcional pela seleção da cidade/mirante. Reutilizar catálogos, FIN03B e margens; não pesquisar amplamente.

Recalcular com o produtor existente; preservar FIN10B, FIN11A, despesas independentes, voos/hospedagem/alimentação não afetados e reconciliação monetária. Validar casos de remover Wengen, remover grupo inteiro, mudar noites/datas/ordem, adicionar/remover experiências pagas/gratuitas/desconhecidas. Executar testes pertinentes, review do diff e registrar resultado antes de A2.

## Incremento A2 — Consistência financeira e contrato transitório

### A2.1 — Equivalência e semântica dos contratos

Investigar comparable_quotes(), quote_difference(), validate_quote(), _money(), normalização e consumidores. Serviços distintos (Coliseu vs Vaticano), direções opostas, unidades/quantidades/períodos/condições incompatíveis não geram diferença financeira. Comparar somente identidade explícita, origem/destino/direção quando pertinente, classe/modalidade, viajantes, unidade/quantidade, moeda e datas/condições materiais. Preservar comparações de hospedagem válidas, legados consultáveis; sem identidade suficiente, não calcular delta enganoso.

Não inferir identidade de nome/descrição/cidade; A2 pode bloquear comparações indevidas sem criar vínculo persistente antecipadamente. Definir com A3 os menores campos opcionais necessários. Manter validação de preço positivo para contratos que exigem preço; gratuidade zero apenas quando explícita/documentada e admitida pela categoria, desconhecido separado (não forçar registro monetário zero). Estadia exige checkout posterior; ingresso/transporte de dia único pode usar data de ocorrência explícita e semântica própria, validade comercial distinta. Não flexibilizar globalmente, não inventar datas para contornar contrato. Validar legado, exportação e diferenças, sem migração destrutiva.

### A2.2 — Memória da moradia

Investigar app.py → remember_simulation() → simulation_draft() → handoff. Snapshot exclusivamente derivado do relatório canônico correspondente: aluguel, taxas obrigatórias, utilidades, ajustes de conciliação, despesa bruta, impacto líquido, caução, cobertura, cidade-base/janela e origem/identidade de referências. Não misturar widgets manuais com valores automáticos, não converter memória em fonte de cálculo. Preservar rascunhos, adoções, isolamento e invalidação local.

Fixture FIN11C Colmar 34 noites: aluguel 14868,00; taxas 6799,59; utilidades 628,68; bruto 22296,27; conciliação -792,54; líquido 21503,73 BRL; caução separada. Testar também manual, parcial, desconhecido, troca de alternativa e recuperação de memória legada.

### A2.3 — Provisões: decisão proposta, sem alteração silenciosa da política

FIN09D atualmente aplica max(0, inherited_outing_provision - known_outings) quando há pendências ou cesta vazia. Proposta inicial de menor risco: manter aritmética vigente, discriminar significado na apresentação.
- Cesta vazia: nenhum custo de passeio selecionado; se o envelope mantém provisão histórica, identificar como verba genérica para futuras escolhas, não custo conhecido de um roteiro vazio nem garantia de economia.
- Cesta parcialmente conhecida: conhecido para ocorrências selecionadas e complemento residual separado, não preço imputado por destino; pode não cobrir todas as pendências. Se residual zero, manter pendências explícitas.
- Cesta com cobertura suficiente e sem pendências: seguir condição atual de não complementar. Não inferir completude pelo valor.
- Exemplo: provisão histórica 4000, conhecido 3000 e residual 1000; remover 600 resulta conhecido 2400, residual 1600, envelope 4000. Exibir delta de cada parcela, não economia de 600.
- Margens, reserva, recomendação antes da caução, caução e caixa com caução conhecida seguem contratos canônicos. Nunca restaurar despesa removida como conhecida ou reduzir provisão para forçar economia.

Reproduzir casos e apresentar justificativa/alternativas se houver motivo para alterar política de valores; solicitar aprovação explícita ANTES de implementar qualquer mudança dessa política. Não bloquear A1/A2 demais correções enquanto isso; se não houver aprovação, preservar FIN09D.

### A2.4 — Contrato compartilhado de comparação antes/depois para FIN12B

Definir e testar composição transitória, não histórico persistente. Entradas/saídas conceituais (não impor DTO, API nova ou nomes sem examinar implementação):
1. Estado anterior canônico (TripPlan, grupos, decisões, evidências relevantes, FX/contexto de simulação) e identidade/revisão/fingerprint material compatível com estado atual.
2. Candidato produzido pelas mesmas operações de domínio que a ação confirmada. Aplicar validação de timing, grupos e reconciliação a partir da mesma regra utilizada em _commit(), incluindo caminho de novos assignments vs remoções e mutações de grupos. Preferir extrair/reutilizar apenas a preparação pura necessária, se comprovadamente útil; não duplicar regra em UI nem chamar _commit para prévia.
3. Reavaliar adoções para o candidato sem escrita; simular invalidações materiais que a confirmação aplicará, preservando independentes compatíveis. Projeções puras de antes e candidato via produtor/ledger/envelope existente, usando mesmos insumos, FX e identidade; não comparar escopos incompatíveis como economia.
4. Se inválido, não retornar total fictício; explicar bloqueio/pendência. Se estado ou evidência relevante mudou, descartar prévia e recalcular candidato no fluxo existente antes da confirmação. Não usar revisão editorial isolada como invalidação financeira indiscriminada.
5. Confirmar com validação material atual; usar exatamente a mesma preparação/reconciliação, aplicar mutação e invalidação uma vez, calcular/obter resultado efetivamente confirmado. Se persistência/conflito falhar, não anunciar sucesso/delta confirmado. Cancelar não altera estado nem decisões.
6. Expor apenas comparações necessárias dos relatórios: parcelas conhecidas, pendências, compartilhados mantidos/reavaliados, provisões, margens, recomendação, caução/caixa. FIN12B apresenta fatos, não calcula custos. Reutilizar projeção atual e calcular candidato somente quando efetivamente em revisão, sem projeção por checkbox/destino/rerun e sem novo cache complexo.

Teste de contrato: prévia e confirmação com remoção de membro de grupo, novas datas, mudança de noites, candidato inválido, cancelamento, revisão/insumo obsoleto, adoção incompatível/compatível. Grupos e despesas finais iguais à prévia quando entradas não mudam; nenhuma escrita na leitura. A3 deve preservar/completar esse contrato com os vínculos mínimos.

Executar testes pertinentes de A2 e revisar diff; antes de A3 avaliar tamanho real da persistência/adoção e limites.

## Incremento A3 — Cotações vinculadas, escopo inicial restrito

Investigar quote_research_model.py, financial_adoption_model.py, financial_adoption_archive.py, financial_quote_handoff.py e persistência/exportação/recuperação privadas, inclusive concorrência/CAS e identidade do plano. Começar pelo menor vínculo estruturado opcional com identidades existentes. Prioridade 1: ingresso de atração específica; 2: transporte independente de direção identificável; 3: substituir a referência compatível, não somá-la. Adoção explícita e reversível, com prova de escopo e proveniência; não aplicar automaticamente favoritos/pesquisas.

Preservar registros não vinculados como pesquisas contextuais, leitura/edição/exportação/recuperação de legados, sem inferência de identidade. Vínculo de ingresso inclui identidade de experiência/destino; transporte independente, origem/destino/sentido e ocorrência/período compatíveis, unidade/quantidade/viajantes, classe/modalidade/condições materiais. Validadores e estados definidos em A2; sem novo modelo genérico de ocorrência. Não propagar ida para retorno nem inventar proteção de conexão. Moedas EUR/CHF/BRL conforme capacidade real, quantidade e centavos reconciliados.

Investigar remoção e reintrodução de Interlaken após adoção: pesquisa permanece, incidência cessa, escolha invalidada não volta automaticamente. Diferenciar pesquisa salva, contextual, adotada, ativa, inativa e a revisar/incompatível. Reavaliar compatibilidade na projeção sem efeitos colaterais; invalidação material no fluxo de mutação confirmada (também edição/exclusão da evidência adotada), preservar decisões independentes e alterações editoriais. Não apagar pesquisa ou persistir mudança só ao abrir Despesas/Cotações/Simulações. Reutilizar arquivo/recuperação de adoções e CAS, sem armazenamento paralelo nem restauração automática de escolha invalidada.

Trechos compartilhados/bilhetes multissegmento NÃO fazem parte do primeiro lote obrigatório de adoção. Somente ampliar se contratos existentes permitirem solução pequena, segura e testável, sem dupla cobertura. Se A3 exigir alteração significativa de persistência, migração ou arquitetura, parar esse subescopo, documentar limitação/alternativas e propor separação para aprovação antes de ampliar. Não criar editor universal; voos/seguro/estadia preservam fluxos próprios. Não separar PR apenas por organização técnica; manter A1/A2/A3 no #465 se pequenos e revisáveis.

## Validação e encerramento

Após cada incremento, testes pertinentes, review do diff e registro real; CI integral, benchmark e QA visual pertinentes no HEAD final, review formal antes de merge. Reutilizar FIN06B, FIN07A, FIN09D, FIN10B, FIN11A/C, UX38, UX142. Matriz sintética: adicionar/remover pago/gratuito/desconhecido e italiano; grupo e compartilhados, noites/data/estratégia/ordem, wishlist; retirar/reintroduzir adotado, editar/excluir vinculada, rejeitar incompatíveis, legados e isolamento/concorrência/recuperação privada; memória moradia; prévia/cancelamento/confirmação; cesta vazia/residual; paridade Despesas/Cotações/Simulações/duração, ledger, amount_brl, centavos e envelope. Não congelar resultados incorretos; registrar antes/depois, limitações e dados realmente observados, sem log privado.

Restrições: nenhum novo ledger/motor financeiro/motor genérico de impacto/catálogo/histórico persistente/editor universal/otimizador/score/infraestrutura assíncrona/redesign/refactoring amplo/pesquisa massiva. Eliminar apenas duplicações diretamente introduzidas. Preservar UX139–143 (UX143 #464 independente), produtores, escolhas manuais, adoções, persistência compatível. FIN10C, REC12D e UX134 independentes. FIN12B inicia após integração e validação dos contratos necessários desta etapa. Não mergear automaticamente. Esta revisão é documental; implementação e resultados de testes ainda não executados.
