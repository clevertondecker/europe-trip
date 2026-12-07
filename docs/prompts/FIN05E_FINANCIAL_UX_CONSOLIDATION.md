# FIN05E — Validação e consolidação da jornada financeira

## Estado e objetivo
Planejamento revisado em 07/12/2026 sobre main `4a3d2d3d27e4b6358cfcb9847e2db199f07c6d10`, após FIN05A (#391), FIN05D (#394), FIN05C (#393). Draft; não implementar, marcar ready ou mergear sem autorização. Executar após decisão sobre FIN05B (#392): merge se houver valor comprovado, ou encerramento se redundante. Não é necessário forçar B para iniciar E após esse gate.

Atue como Staff Software Engineer e UX designer especializado em aplicações pessoais Streamlit. O objetivo é uma experiência que permita entender o orçamento do casal, pesquisar o que falta e comparar alternativas com segurança, com pouca fricção. Não criar novo motor, tela ou estrutura de persistência.

## Diagnóstico a validar na jornada real
A main já tem três tarefas públicas (Visão financeira, Simulações, Cotações), dashboard FIN05A, handoff FIN05D, comparação FIN05C e FIN03B/ITA03. Comparação tem cards, barras, memória comparativa, avisos e pendências; Simulações ainda contém controles, relatório FIN04A, componentes históricos e editor italiano. Cotações exibe referências, detalhes/fontes e pesquisa privada opt-in. São candidatos a repetição/densidade, não defeitos visuais comprovados. AppTest demonstra comportamento, não layout ou compreensão em navegador. Não declarar validação visual apenas pela CI.

## Protocolo de validação (antes de código)
Usar dados públicos e hipóteses explicitamente rotuladas, dois adultos, Strasbourg 15 Itália + 60 base; Mulhouse/Colmar e alternativa de 10–15 dias (incluir 8–9 no teste de limites); apartamento inteiro, passeios parcialmente precificados, trabalho remoto. Registrar estado, resultado esperado/observado, problema reproduzível, severidade P1/P2/P3 e evidência (screenshots desktop e viewport estreito quando ambiente permite). Não acessar dados privados reais sem autorização; fixtures/mocks para opt-in e isolamento. Não inventar preços.

A. Visão financeira: localizar em uma leitura o subtotal parcial, reserva, caução, origem/pendências e próxima ação; conferir distinção de etapas e meta opcional. B já deve fornecer semântica das prioridades se aprovada.
B. Cotações: entrar pelo oficial e pela alternativa; preservar cidade/janela corretas, seleção válida, filtros, opt-in privado, distinguir observações do mesmo imóvel e escopos; selecionar referência, revisar taxas, contas e caução no FIN02, adotar somente com confirmação. Testar sem dados, fonte indisponível e cotação incompatível.
C. Simulações: localizar controles essenciais (cidade/duração/Itália) e resultado; comparar despesas/reserva/total e lacunas; testar mudança de base, janela, distribuição italiana e FX; retornar às cotações e à visão financeira; confirmar revogação de aprovações incompatíveis, restauração e persistência válida somente na sessão. Não oferecer falsa economia por redução de reserva ou comparação de cobertura incompleta. Verificar se alteração de parâmetros é fácil e se resultado continua visível sem scroll excessivo.
D. Itália: FIN03B oficial e exploratório, ITA03, cópia explícita de custos, calendário conflitante, 8–9 dias exploratórios, ausência de proposta compatível, adoção e retorno. Nenhum save implícito.
E. Detalhes: rastrear composição/pendências e fonte sem repetir tabela integral, subtotais e avisos de mesmo sentido; memória secundária permanece acessível. Verificar planejamento oficial, visão geral, roteiro salvo, alternativas e telas legadas em paridade. Testar identidade/plano diferente, sessão restaurada, modo padrão e fontes offline.

## Correções permitidas somente se problemas comprovados
- Reduzir repetição visual, melhorar ordem/hierarquia de resumo, ações e controles; agrupamento progressivo e expanders existentes; não esconder avisos essenciais ou controles necessários. Não criar quarta tarefa pública, segundo editor, roteador, dashboard ou fluxo paralelo.
- Corrigir navegação/contexto residual com mecanismos existentes; evitar alterar keys/callbacks sem testar sessão e recuperação. Não duplicar prioridades FIN05B nem refazer gráfico FIN05C. Se uma inconsistência semântica relevante for descoberta, registrar no relatório e corrigir na autoridade existente com teste, sem modificar regras financeiras por conveniência de UX.
- Formatação consistente (BRL/EUR/CHF e sinais), labels, estados vazios e acessibilidade: textos legíveis, não depender só da cor, alinhamento, colunas que funcionem em viewport estreito, foco visual na ação principal. Reaproveitar estilos/componentes do app; sem CSS global frágil, framework novo ou JS injetado.
- Medir fricção com contagem reproduzível de passos nas jornadas principais, redundâncias concretas e screenshots quando possível. Sem metas arbitrárias de cliques; justificar trade-offs. Não confundir design conceitual com UI efetivamente inspecionada.

## Gates de aceite
1. Sincronizar main após decisão FIN05B; verificar concorrência, revisar escopo e produzir relatório curto antes/depois com P1/P2/P3, evidências e alterações mínimas. Se nada relevante, propor fechar sem código. Não corrigir problemas imaginados.
2. AppTest integrado com cenários oficiais/alternativos, cotação -> FIN02 -> adoção -> comparação -> Itália -> restauração; modos sem dados, erros, incompatibilidade, mudança de conta/plano e privacidade. Reusar testes FIN05A/D/C, FIN03B, ITA03 e FIN04A. Testar controles existentes e caminhos legados. CI completa e benchmark se alteração de renderização aumentar custo.
3. Paridade centesimal do FIN04A/FIN03A, reserva incluída uma vez, caução fora da despesa, moeda original/origem preservadas, custos desconhecidos não zero, meta opcional, nenhuma gravação de TripPlan por navegar/simular/pesquisar, não enfraquecer REC12 nem segurança. Nenhuma dependência nova sem justificativa explícita.
4. Inspeção real em navegador desktop (~1440 px) e estreito (~390 px), capturas dos estados principais, sem expor dados privados. Se navegador indisponível, registrar bloqueio e fornecer roteiro manual reproduzível; não afirmar aceite visual, solicitar confirmação do usuário antes de encerrar a frente. AppTest/CI não substituem essa validação.
5. Review rigoroso das mudanças; não ampliar para novas funcionalidades. PR permanece draft até autorização; merge só após autorização explícita. Concluir FIN05 quando jornada estiver validada, não pelo número de PRs.

## Fronteira com FIN05B
FIN05B trata regras de prioridade, semântica e ações úteis; FIN05E trata compreensão, densidade, navegação, estados e validação transversal. Não duplicar alterações; se B for cancelada, E não assume automaticamente seu escopo. O resultado esperado é menos fricção, não mais funcionalidades.

## Gate de início e diagnóstico — 07/12/2026
FIN05B (#392) mergeada em `70f82f99ca5107960fa83c24bd698527147ee34b`, CI final aprovada. Usuário autorizou iniciar FIN05E. Auditoria estática dos consumidores na main, sem acesso a navegador/ambiente executável privado. São redundâncias e caminhos comprováveis pelo código e contratos AppTest, não avaliação visual concluída.

| Prioridade | Evidência anterior | Correção mínima / critério |
|---|---|---|
| P2 | app.py reserva comparação e estimativa antes do controle de personalização; FIN05C e FIN04A repetem o subtotal alternativo, reserva, duração e hipóteses | controle de modo antes do resultado; uma única apresentação primária dos valores em comparação, preservando a memória FIN04A e fallback reconciliado |
| P2 | Cotações usa primeira cidade pesquisada quando base do contexto não está no catálogo, sem declarar ausência | manter a cidade de contexto selecionável e mostrar ausência, sem apresentar outra cidade como equivalente |
| P2 | fallback de Visão financeira usa navegação genérica e pode herdar contexto de alternativa | reaproveitar intenção oficial FIN05B |
| P3 | Cotações apresenta retorno após todas as tabelas e detalhes; tabela secundária repete colunas da principal | retorno no topo, informações documentais complementares sem repetir tabela inteira |
| P3 | faixa condicional FIN05C rotulada como adicional, embora seja subtotal mais adicionais; comparação repete meta | rótulo de total explícito e uma apresentação com diferença para meta, sem alterar aritmética |

Preservar os controles existentes, tab de hospedagem em handoff, keys e escopos, testes e detalhes de origem. Não esconder condições essenciais. Validação visual real bloqueada pela ausência de acesso ao navegador; roteiro manual será documentado. Não declarar aceite visual até inspeção do usuário.

## Implementação e validação manual pendente
- O modo de personalização fica antes dos resultados. A comparação é a única apresentação primária da alternativa (antes: dois subtotais alternativos, depois: um; atual preservado). Reserva e caução continuam visíveis. O FIN04A mantém seus controles e detalhes, sem duplicar a apresentação do resultado. Quando apenas a alternativa é válida, conserva seu subtotal, escopo e prioridades, sem delta; quando inválida, nenhum subtotal indevido. Até três maiores diferenças não nulas são destacadas; a tabela mantém todas as categorias. Faixa de total parcial com adicionais e meta aparecem uma vez.
- Cotações: retorno antes de tabelas, nenhuma etapa adicional; campos de preço e compatibilidade ficam na tabela principal, identidade e fonte na secundária (nove colunas repetidas anteriormente, agora só o identificador legível Imóvel é comum). Cidade não pesquisada permanece selecionada; outra cidade exige escolha. Valor alternativo permanece acessível se o oficial estiver indisponível. Fallback do dashboard usa intenção oficial.
- Testes AppTest existentes preservam seleção, confirmação, janela, navegação, isolamento e subtotal; novos casos verificam contador de métricas/intervalos, fallback, ausência de referência e relatório oficial inválido. Resultados dependem da CI do HEAD. Nenhuma nova fonte, fórmula financeira, persistência ou dependência.

### Roteiro de inspeção no navegador (desktop 1440 e estreito 390 px)
1. Abra Orçamento > Visão financeira em um roteiro de teste público Strasbourg 15+60, sem dados privados. Verifique subtotal, reserva, caução, prioridades, distribuição e acesso aos detalhes; abra Cotações.
2. Confira período e cidade; selecione uma referência compatível e revise no FIN02. Confirme apenas se desejar simular; volte a Cotações e retome. Confira uma cidade sem referência ou filtros sem resultado, sem redirecionamento silencioso.
3. Em Simulações, ative personalização, altere Colmar/Mulhouse, 55 dias base e 10–15 Itália (inclua 8–9 exploratório). Verifique o resultado único lado a lado, prioridades, três diferenças e memória completa. Alterne meta e faixa, confira se os valores e limites aparecem uma vez e não mudam o subtotal. Confira avisos de cobertura, reserva, caução e origem; teste cancelar a hipótese e retorno ao roteiro atual.
4. Revise Itália FIN03B e, se cabível, ITA03, confirme hipótese de teste, altere duração e confira revogação. Volte à visão financeira: roteiro salvo não mudou. Não grave dados reais. Em cada viewport, conferir alinhamento, quebra de textos, rolagem e acesso às ações. Capturas reais ainda não disponíveis; aceite visual não realizado. Se houver problema, registrar reprodução e screenshot sem informação privada.

### Correções do review FIN05E
- Cards e fallback compartilham resumo de passeios com estado vazio/desconhecido/parcial e câmbio efetivo; faixa explicita que não é previsão probabilística. Destaques limitados a despesas não nulas, escala própria, reserva separada e conciliação com rótulo explícito; categorias não comparáveis sinalizadas, memória integral mantida.
- Referência visual numerada na lista completa ordenada da cidade, antes de filtros; desempate por ID canônico. Preços, fontes, seletor e detalhe usam o mesmo rótulo; adoção mantém ID/token originais. Identidade do imóvel não é identidade da observação. Testes sintéticos de nomes iguais, filtragem, estados dos passeios, fallback e exclusão de reserva/conciliação nos destaques. Validação visual permanece pendente.
