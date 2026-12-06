# UX — Visão geral e indicadores por etapa (06/12/2026)

## Correção funcional
Organizar visitas deve usar desejos, inclusões, organização e elegibilidade da etapa selecionada, incluindo desejos ainda não incluídos. Visão geral permanece global. Wishlist, TripPlan, datas e grupos não são modificados. A contagem organizada significa período ou data, não reserva. Testes de projeção e alternância real de etapa.

## Proposta de UX para aprovação (não implementada neste commit)
As capturas mostram cabeçalho alto, indicadores soltos, próximo passo antes dos cartões de etapa, botões repetidos e compromisso vazio ocupando um cartão inteiro. O orçamento é apresentado como texto corrido e a margem pode ser confundida com saldo livre.

1. Cabeçalho compacto: Nossa viagem, data proposta, duração total, estado de salvamento real, uma ação de configuração. Revisão de alternativa como ação secundária.
2. Etapas como conteúdo principal: cartões simétricos Itália/Temporada europeia, duração, hospedagem/base oficial, desejados/incluídos/organizados, ação principal contextual e link secundário de revisão quando necessário. Reutilizar projeção existente.
3. Pendências em faixa curta abaixo das etapas. Diferenciar compatíveis não incluídos, somente pesquisa e organização opcional; não repetir os números em múltiplos painéis. Uma CTA global se necessário.
4. Orçamento compacto: teto, projeção e margem nominal; pendências de preço próximas da margem, sem tratá-la como dinheiro disponível. Reutilizar cálculo oficial, sem refactoring financeiro.
5. Compromissos: quando vazio, linha discreta; quando houver, até quatro registros e link para Organizar. Não transformar período em data confirmada.
6. Preservar navegação e estados de edição/salvamento; não criar dashboard paralelo, schema ou dependência. Validar desktop, viewport estreito e estados vazio/parcial/salvo. Aprovação de UX antes da implementação.

## Implementação após retomada
Visão geral reorganizada: cabeçalho compacto, faixa proporcional às durações, quatro indicadores globais, fotos licenciadas existentes e cartões de etapas com desejos e ações contextuais; pendências depois das etapas, projeção financeira em destaque com avisos preservados e compromissos vazios sem cartão. Controles de configuração e alternativa existentes permanecem no contexto global para evitar widgets duplicados. Nenhuma escrita em TripPlan. CI e validação visual ainda pendentes.

## Correções do review
Exploração da temporada europeia encaminha explicitamente a etapa e evita herdar filtros italianos. Incluir, organizar e consultar ficam disponíveis simultaneamente quando aplicáveis, com destaque único da recomendação global. Visitas individuais com período sem data entram nos compromissos sem inferir reserva ou data. A moldura de foto existente recebe proporção 16:9 apenas na visão geral. Testes incluem handoff, ações independentes, estado vazio, foto ausente, proposta legada divergente e orçamento parcial. Validação no navegador permanece pendente.

CI anterior: corrigidos os dois testes de etapa que usavam a descoberta exclusivamente europeia e os dois testes de paridade financeira que ainda esperavam uma legenda combinada. A paridade continua exigindo os mesmos valores oficiais exatos na nova apresentação.

Revisão final: compromissos usam os rótulos públicos de período já existentes; o teste de handoff agora monta a tela real de exploração, verifica seletor, filtros e IDs dos cartões europeus, preservando roteiro e desejos. Teste adicional cobre rótulos de visitas e grupos sem data. Validação visual em navegador continua pendente.
