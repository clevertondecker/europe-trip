# QA02B — Auditoria visual e plano de refatoração UX
## Baseline e método
- QA02A #413, HEAD `36a2cf5c04c61dd55a58df10a61941d8eb8e5a4c`; [execução 48184803383](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383). QA01, testes convencionais e nove jobs globais aprovados.
- 44 estados distintos, 82 combinações estado/resolução, 338 screenshots (161 desktop, 139 mobile, 38 ultrawide). As 338 imagens foram percorridas em mosaicos identificados por cenário/tile; primeiras telas desktop também em mosaicos ampliados. Manifestos dos nove artefatos inspecionados para geometria, ações e densidade. Não equivale a revisão de cada pixel em resolução nativa nem a teste de interação de todos os fluxos.
- Evidência: D=desktop 1440×900, M=mobile 390×844, U=ultrawide 3440×1440. Referências `D/discover/002` significam `screens/discover/002.png` no artefato da área/resolução. Números de scroll e posições são CSS px, não esforço de leitura; contagens DOM incluem controles desabilitados/ocultos de alguns componentes. Não usar contagem de contraste como número de defeitos únicos.
- Fotos externas, mapas base, fontes remotas, OAuth, Drive e armazenamento privado foram bloqueados/indisponíveis no ambiente QA. Fotos locais podem aparecer. Não atribuir indisponibilidade do ambiente à produção. Mesmo assim, tamanho de placeholders, layout e texto de fallback são avaliáveis. Não propor dados, preços ou horários inventados. O plano sintético não representa o planejamento pessoal atual.
- Escopo: jornada pública e subfluxos capturados, tema claro. Não cobertos: perfil individual de cidade, revisão oficial de adoção da base/Itália, editores abertos de visita e grupo, sessão autenticada, todos os filtros/estados de erro, notebook. Capturas pontuais desses estados serão pré-requisito dos respectivos módulos, não nova rodada global.
- Prioridade: P1 bloqueia/dificulta decisão ou leitura/ação essencial; P2 gera atrito relevante; P3 refinamento. V=observado visualmente; M=manifesto; C=código verificado; H=hipótese a validar. Não afirmar que uma hipótese é defeito comprovado.

## Inventário de artefatos
| Área | D (cenários/imagens) | M | U |
|---|---|---|---|
| Explorar | [22/78](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16228234695) | [13/76](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16228184826) | [8/21](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16229280895) |
| Planejar | [16/60](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16229405678) | [7/39](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16229495315) | [4/11](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16228214708) |
| Orçamento | [6/23](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16228124895) | [4/24](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16226679487) | [2/6](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383/artifacts/16227413453) |

## Backlog consolidado
### A — Fundação transversal
| ID | Pri. | Evidência | Achado e impacto | Solução/aceite |
|---|---|---|---|---|
| A01 | P1 | D/organize/001; D/italy-route/001; D/discover/001; M/overview/001 | Navegação, configuração e cabeçalhos em sequência; primeiro heading de Organizar y509, Itália y364, Visão geral y318. Conteúdo/ação chega tarde. V/M/C app.py:397–466 | Ordem única: área/atividade, título/contexto breve, controles essenciais, resultado. Configuração e atalhos secundários compactos. Preservar handoffs/estado; primeira ação e início do conteúdo acima da dobra nos casos prioritários desktop. |
| A02 | P2 | D/overview/001; D/research-tasks/001; D/comparison-summary/001; D/coverage/001 | Hero em painel, cabeçalho simples e título nativo coexistem; níveis de tipografia e espaçamento inconsistentes. V | Reusar ux_shared_ui_presentation; um H1 visual por tarefa, subtítulos sem redundância; manter contexto de pesquisa, rascunho e fontes. |
| A03 | P1 | M/discover/002–007, M/finance/001–002, M/comparison-summary/006 | Colunas estreitas quebram palavras e valores; controles truncados mesmo sem overflow global. V | Contrato responsivo compartilhado: breakpoints, min-width:0, grid responsivo, botões legíveis, valores atômicos. Módulos aplicam componente local; não forçar regra CSS global que quebre layouts. |
| A04 | P2 | U/comparison-five/001–003; U/simulations-custom/001–004; U/discover/001–003 | Bloco principal 1520 px num espaço de 3140 px, cerca de 48%; muitas margens laterais em telas analíticas. V/M | Largura adaptativa por densidade; ampliar comparação, calendário e orçamento somente onde melhora leitura. Texto corrido com largura confortável; não esticar tudo a 3440. |
| A05 | P2 | D/wishlist-empty/002; D/overview/001; sidebar desktop | Avisos de armazenamento/conta repetidos; elementos administrativos competem com tarefa. V, ambiente sem auth | Um estado global de persistência claro, detalhes/backup acessíveis sob ação contextual. Não esconder erro crítico, acesso, logout ou recuperação. Validar sessão sem auth e auth quando disponível. |
| A06 | P2 | D/finance/003; D/comparison-costs/004; D/italy-housing/004 | Muitas pilhas de expanders; fontes e operações são tratadas com o mesmo peso. V | Padrões de resumo/ação/detalhes/avançado, agrupamento sem remover campos; links/fontes próximos da afirmação. |
| A07 | P3 | D/coverage/001 vs D/comparison-summary/001; inputs bege | Paleta e tipografia heterogêneas. V | Usar tom azul/petróleo da cobertura como referência, tokens compartilhados; cores semânticas distinguem alerta/seleção, foco visível, contraste auditável. Não transformar em projeto de recoloração. |
| A08 | P2 | M/map/002–003; M/destinations/003–007; D/discover-filtered/002 | Fallbacks, créditos e imagens com alturas desproporcionais em cards de operação. V | Componente de mídia com proporção/tamanho contextual, crédito e licença preservados; fallback compacto. Fotos reais e mapa externo exigem verificação separada. |
| A09 | P2 | M/overview/001, M/finance/001, M/organize/001 | Ações secundárias empilhadas e métricas ocupando viewports completos. V | Padrões de KPI responsivo, ação primária inequívoca, ações secundárias agrupadas sem mudar significado. |
| A10 | P2 | todos os módulos, especialmente M/discover/002 | QA verde não significa usabilidade. V/M | Acrescentar testes de largura mínima de card/label, overflow de conteúdo principal e integridade de valores; tabelas podem ter scroll local explícito. Não usar redução artificial de fonte/zoom, CSS QA-only ou ocultar conteúdo para passar. |

### B — Descobrir, Minha lista, Cobertura e Mapa
| ID | Pri. | Evidência | Achado e impacto | Solução/aceite |
|---|---|---|---|---|
| B01 | P1 | M/discover/002–007; M/discover-italy/002–005; D/discover/002–004 | Cards de três colunas no mobile, palavras quebradas quase letra a letra, botão Quero… truncado. C ux501_destination_discovery_ui.py:338 | Uma coluna em 390 px; 2–4 conforme largura útil, cards alinhados. Nome/CTA integral, detalhes legíveis, clique nativo e estados de interesse preservados. |
| B02 | P1 | D/discover/001–002; D/discover-italy/001–002; M/discover/001–002 | Primeiro CTA de descoberta y1125 D / y1730 M; filtros, cabeçalho e paginação atrasam resultados. M | Filtros compactos, busca em destaque, extras sob controle; quantidade e paginação junto dos resultados. Pelo menos primeiro destino e CTA integral visíveis no desktop 900px na fixture. |
| B03 | P2 | D/discover-filtered/002; D/discover-details/002–003; D/discover-italy/004 | Um único resultado usa largura inteira e mídia gigantesca; último card órfão cresce excessivamente. V | Largura máxima e proporção por card, detalhes com nomes de atrações, status e fonte. Em busca vazia, limpar filtros ou retornar diretamente, mantendo etapa. |
| B04 | P2 | D/wishlist/001–004; M/wishlist/001–008; D/wishlist-empty/001–002 | Lista de sete desejos requer 8 tiles mobile; grandes fotos, edição individual, estados e backup espalhados. V/M | Lista de gestão compacta por etapa/prioridade, foto miniatura opcional, estados desejado/roteiro/indisponível separados, CTA incluir compatíveis evidente. Não excluir itens em lote sem confirmação; persistência e import/export mantidos. |
| B05 | P2 | D/coverage/001–003; D/coverage-transport/001–004; D/coverage-attractions/001–003; D/coverage-pending/001–002 | Filtros e KPIs gerais repetidos antes de cada domínio; tabelas e detalhes distantes, pendências exigem rolar muitos filtros. V | Manter indicadores gerais compactos, trocar domínio perto do resultado; visão de pendências relevantes para decisão, pesquisa/seleção ligada ao detalhe. Não fundir denominadores, não confundir cobertura com viabilidade. |
| B06 | P2 | M/coverage/001–004; U/coverage/001–002 | Tabela densa cortada no mobile, largura analítica ociosa no ultrawide. V | Resumo por cidade/destino e colunas essenciais, detalhe sob demanda ou scroll local com indicação. Preservar fontes, estados históricos/indicativos e recortes independentes. |
| B07 | P2 | D/map/001–003; M/map/001–003; U/map/001–002 | Quatro filtros antes do mapa, chips truncados e legenda em expander ao final; instrução depende de hover. V | Mapa/legenda em destaque, filtros principais compactos, detalhe selecionável sem hover, sem inferir rotas. Confirmar tiles reais num ambiente autorizado. |
| B08 | P2 | D/discover-details/003; D/wishlist-empty/001 | Atrações e próximo passo aparecem após detalhes longos; vazio não oferece reset junto do resultado. V | Detalhes progressivos, fonte explícita, estado vazio com ação útil e retorno preservando filtros. |
 
### C — Comparação de cidades-base
| ID | Pri. | Evidência | Achado e impacto | Solução/aceite |
|---|---|---|---|---|
| C01 | P1 | D/compare/001–002; D/compare-catalog/001–003; D/compare-suggestions/001–003; M/compare/001–002 | Escopo, chips, seleção atual e área de pesquisa repetem contexto; CTA de comparação y1170 D e y1696 M no catálogo. V/M | Fluxo confirmar escopo → sugestões/catálogo → comparar; escopo recolhido resumido após confirmação, seleção 2/5 visível e CTA contextual próximo do conteúdo. Preservar confirmação e escopo independente do plano. |
| C02 | P2 | D/compare-catalog/003–006; D/compare-suggestions/003–006; M/compare-catalog/004–010 | Cards de catálogo densos, texto repetitivo de metodologia, pouca diferença visual entre qualificação, cobertura e elegibilidade. V | Cards resumem dados que mudam decisão: proximidade, imperdíveis, lacunas, disponibilidade oficial. Detalhes e fontes sob demanda; pesquisa insuficiente não implica cidade ruim. |
| C03 | P1 | D/comparison-summary/002–004; D/comparison-three/002–004; D/comparison-five/002–005; U/comparison-five/001–003; M/comparison-five/002–009 | Cards com indicadores densos; cinco bases exigem 9 tiles M; seleção e pareamento distante; decisão final no fim. V/M | Matriz de decisão por métrica alinhada (ou cards comparáveis compactos) e seleção de par perto do resultado; priorizar logística e custo comparável. Acesso direto a detalhes; não eleger vencedor global nem somar categorias incompatíveis. |
| C04 | P1 | D/comparison-logistics/002–006; M/comparison-logistics/003–007 | Overflow principal 497 vs 390 px, segunda base fora da área; principais diferenças e tabela distantes. V/M | Sem overflow global; tabela local com indicação e cabeçalho fixo ou cartões por destino. Manter ida/retorno separados, imperdíveis, pernoite, local, divergente, fonte e denominadores. |
| C05 | P1 | D/comparison-costs/002–004; M/comparison-costs/003–005 | Subtotal equivalente sem moradia/passeios pode ser confundido com custo total; 49 botões/26 inputs DOM; fontes e ajustes em longa pilha. V/M | Rótulo de subtotal parcial junto do valor; moradia e passeios conhecidos/pendentes lado a lado, categoria equivalente explícita; ajustes avançados agrupados. Não converter parcial em economia final. |
| C06 | P2 | D/comparison-routine/002; M/comparison-routine/003 | Tabela de coworking cortada, condições de internet e cobertura de turno pouco destacadas. V | Cartões comparáveis de rotina com o que falta confirmar, horários e condições do imóvel, tabela de fontes detalhada. Não prometer internet/turno confirmado. |
| C07 | P1 | D/comparison-partial/001–004 | Alerta de prévia indisponível e campos pendentes; informação logística permanece útil. V | Preservar degradação parcial, indicar motivo e caminho para premissas. Nunca substituir ausência por zero, nunca bloquear demais dimensões. |
| C08 | P2 | D/comparison-summary/003–004; M/comparison-summary/006 | Pendências e próximos passos distantes, CTA de revisão de base truncado no mobile; frases explicativas repetidas. V | Encaminhar por pendência com destino/assunto; CTA legível e confirmação oficial intacta; seleção de cidade não altera plano. |
 
### D — Visão geral, destinos, organização, pesquisas
| ID | Pri. | Evidência | Achado e impacto | Solução/aceite |
|---|---|---|---|---|
| D01 | P1 | D/overview/001–003; M/overview/001–005 | Configuração antes da navegação, quatro métricas empilhadas no M, ação principal y1341 D / y2408 M; orçamento/compromissos no fim. V/M/C app.py:397–417 | Painel inicial resume etapas, próxima ação real, pendências e subtotal parcial de modo compacto. Configuração secundária acessível; datas/status e contagens por etapa preservados. |
| D02 | P2 | D/destinations/001–005; D/destinations-empty/001–002; M/destinations/001–008 | Hero + três métricas + próximo passo grande antes dos destinos; cards operacionais com mídia dominante. V | Lista de trabalho por etapa/estado, CTA incluir desejos ou editar quando apropriado; miniatura e ações compactas. Vazio orienta ao primeiro destino sem números/ações redundantes. |
| D03 | P1 | D/organize/001–004; D/organize-europe/001–004; M/organize/001–005 | Navegação em camadas, hero, métricas, próximo passo, depois título Organizar visitas e novas métricas; primeiro heading y509 D, y519 M. V/M/C app.py:423–461 | Etapa e modo próximos do título, fila de visitas com filtros de período/data/estado; uma ação principal; preservar estado e organização opcional. |
| D04 | P1 | D/organize-calendar-week/001–002; M/organize-calendar-week/001–003 | Calendário semanal começa após controles/contexto/métricas; tabela corta colunas e seleção de semana fica abaixo. V | Calendário/semana no início, dias protegidos e compromissos claros, detalhe de dia/agenda mobile. Propostas nunca confirmadas implicitamente; preservar conflito, fim de semana, trabalho e instalação. |
| D05 | P1 | D/organize-calendar-full/001–004; U/organize-calendar-full/001–003 | Controle Completo leva a workspace de planejamento/sugestões, não uma visão imediatamente reconhecível de calendário; diferença semântica com semanal. V/C ux120_organizer_navigation.py, app.py | Verificar rota e expectativa com modelo atual; entregar calendário completo reconhecível ou renomear explicitamente ferramenta se intenção aprovada. Não reimplementar motor/calendário nem trocar compromissos silenciosamente. Marcador específico, não heading genérico. |
| D06 | P2 | D/organize-groups/002–005; D/organize-groups-filled/001–005; M equivalentes | Oito fins de semana como cards grandes com botões repetidos; grupo criado e períodos desconectados. V | Uma visão compacta de fins de semana (livre/descanso/viagem), card de viagem ligado ao período, criar/editar no contexto, estado sem passeios explica desabilitação. Preservar grupo/pernoite hipotético e regra de conflitos. |
| D07 | P2 | D/research-tasks/001–002; D/research-decisions/001–002 | Mesmos KPIs e nota extensa nos dois estados; lista de pendências não oferece leitura rápida por impacto na decisão. V | Pendências e decisões como abas/subseções claras; prioridade e origem visíveis; link ao documento oficial, somente leitura. Não criar estados inexistentes nem alterar dados do Drive. |
| D08 | P2 | D/destinations/005; D/organize-europe/004; M/destinations/008 | Voltar, consultar lista, organizar e revisar orçamento dispersos; ações de continuidade repetidas. V | Ações contextuais claras no item/etapa e rodapé enxuto; edição/volta preserva plano, wishlist, estágio, rascunho e foco. |

### E — Lua de mel na Itália
| ID | Pri. | Evidência | Achado e impacto | Solução/aceite |
|---|---|---|---|---|
| E01 | P1 | D/italy-route/001–002; D/italy-generated/001–002; M/italy-generated/001–003 | Título Melhorar nosso roteiro, subtítulo Configurar lua de mel, select de apoio, quatro atalhos e tabs antes da duração. CTA gerar y1398 D / y1792 M. V/M | Fluxo direto preferências → distribuição → timeline/revisão, estilo e duração próximos do topo; atalhos secundários agrupados. Duração e CTA de gerar acima da dobra desktop, mantendo rascunhos por estilo. |
| E02 | P1 | D/italy-fifteen/002–006 | Plano atual 10 dias no topo enquanto proposta 15, 14 noites e seis dias livres. Mudança de temporada só aparece perto da adoção. V | Diferenciar plano oficial e rascunho no topo; mostrar impacto da duração, hospedagens, dias livres e mudança de período imediatamente. Oferecer preencher dias livres com experiências existentes ou deixar livre; não inventar atrações/forçar redistribuição. |
| E03 | P2 | D/italy-generated/003–005; M/italy-generated/004–008; U/italy-generated/002–003 | Timeline linear longa; mesma ação Editar por dia, transição e saída misturadas, foto/crédito dominam o grupo no mobile. V | Resumo das hospedagens/noites e dias por tipo, grupos compactos e navegação por hospedagem/dia; distinguir transfer/livre/visita/saída; edição contextual e notas preservadas. |
| E04 | P2 | D/italy-housing/002–004 | Quatro cards e vários expanders repetem bases, condições e logística. V | Comparar bases costeiras em matriz/cards compactos: noites, acesso, logística, condição e motivo da escolha. Detalhe e fonte sob demanda; ausência de cotação não vira preço. |
| E05 | P1 | D/italy-costs/001–002; D/italy-generated/005 | Subtotal de bilhetes €193,80 separado de custos ainda a definir; proposta pode ser confundida com orçamento completo. V | Resumo conhecido/pendente, cobertura e unidade para casal, transição Itália→Europa separada; simulação manual opcional, sem duplicar FIN. Adoção usa a mesma projeção da timeline e mantém confirmação. |
| E06 | P2 | D/italy-route/005; D/italy-fifteen/006; M/italy-generated/008 | CTA Revisar roteiro após longa timeline, contexto e ressalvas repetidos. V | Resumo da proposta e ação de revisão em local previsível; não adotar automaticamente nem substituir visitas oficiais. Validar confirmação e retorno a rascunho. |

### F — Orçamento
| ID | Pri. | Evidência | Achado e impacto | Solução/aceite |
|---|---|---|---|---|
| F01 | P1 | D/finance/001; M/finance/001–002 | R$ 61.437,52 e R$ 5.000,00 quebram em múltiplas linhas, inclusive no meio do número. V | KPI monetário atômico, layout 1/2 colunas adaptativo; não abreviar nem arredondar sem indicar. Testar valores extremos, desconhecido e zero. |
| F02 | P1 | D/finance/001–003; M/finance/002–005 | Subtotal, reserva, caução e pendências separados; muitos links de revisão e composição no final. V | Leitura em ordem: subtotal considerado, o que está incluído/excluído, recursos adicionais, principais pendências e ações. Preservar reserva incluída e caução fora das despesas. |
| F03 | P2 | D/finance/002; U/finance/001–002 | Barras de rubricas têm ações separadas e descrição repetida; custo parcial de passeios visualmente pequeno pode sugerir irrelevância. V | Barras + valor + status no mesmo alinhamento, cobertura parcial clara, revisão contextual. Não ocultar proporção real nem inferir custo total. |
| F04 | P2 | D/quotes/001–003; M/quotes/001–003; D/quotes-private/001 | Filtros, recorte, provisão e tabela; no M preço/compatibilidade fora de vista. Auth indisponível limita o estado privado. V | Resumo de referência/recorte, cards/tabela adaptativa com preço original, conversão e aplicabilidade, seleção clara; preservar histórico, origem, condições, dados privados. |
| F05 | P1 | D/simulations/001–005; D/simulations-alternative/001–005; M/simulations/001–007 | Alternativa igual ao roteiro, controles de duração/base só no quarto tile D/sexto M; resultado e input distantes. V | Mostrar alteração e comparação juntas; fluxo editar principais → resultado e diferenças → detalhes/avançado. Estado explícito atual/alternativa, reset confirmado e sem alteração do TripPlan. |
| F06 | P1 | D/simulations-custom/004–006; M/simulations-custom/006–009 | 77 botões e 47 inputs DOM D (inclui estados não visíveis); campos inativos e longa lista de expanders, altura 4253 D/5892 M. V/M | Agrupar hipóteses em consumo, câmbio, moradia, Itália, passeios e adicionais; exibir controles dependentes somente quando aplicáveis; resumo das hipóteses ativas. Não remover capacidade de ajuste nem perder rascunhos. |
| F07 | P1 | D/simulations/002–003; M/simulations/003–005 | Diferença aritmética R$0,00 com cobertura incompleta exige ler aviso abaixo; risco de interpretação como equivalência. V | Mostrar escopo comparável, lacunas e diferença lado a lado; se incompleto, rótulo explícito sem afirmar economia. Manter memória de cálculo, origem/substituição e conciliação. |
| F08 | P2 | D/simulations-custom/005–006; D/finance/003 | Composição, pendências e fontes repetidas em vários contextos. V | Reusar renderizadores, uma seção contextual por função; ações de revisão de categoria preservam alternativa e confirmação FIN06B1. |

## Cobertura por cenário desktop (todos os 44 estados)
| Estado | Achados aplicáveis / observação |
|---|---|
| discover | A01,A03,A08,B01,B02 |
| discover-italy | A01,A03,A08,B01,B02,B03 |
| discover-filtered | B03,B08 |
| discover-no-results | B03,B08; estado vazio explícito existente |
| discover-details | B03,B08; fonte e atrações acessíveis |
| wishlist | A05,B04 |
| wishlist-empty | A05,B04,B08 |
| compare | A01,C01 |
| compare-catalog | C01,C02 |
| compare-suggestions | C01,C02 |
| comparison-summary | A03,C03,C08 |
| comparison-three | C03,C08 |
| comparison-five | A04,C03,C08 |
| comparison-logistics | C04 |
| comparison-costs | A06,C05 |
| comparison-routine | C06 |
| comparison-partial | C07 |
| coverage | B05,B06,A07 |
| coverage-transport | B05,B06 |
| coverage-attractions | B05,B06 |
| coverage-pending | B05,B06 |
| map | B07,A08 |
| overview | A01,A05,A09,D01 |
| destinations | A08,D02,D08 |
| research-tasks | D07 |
| research-decisions | D07 |
| destinations-empty | D02 |
| italy-route | E01,E03,E06 |
| italy-generated | E01,E03,E05,E06 |
| italy-fifteen | E02,E03,E06 |
| italy-housing | E04,A08 |
| italy-costs | E05 |
| organize | A01,D03,D08 |
| organize-europe | D03,D08 |
| organize-calendar-week | D04 |
| organize-calendar-full | D05 |
| organize-groups | D06 |
| organize-groups-filled | D06 |
| finance | F01,F02,F03,F08 |
| quotes | F04 |
| quotes-private | F04; sem auth, não avaliar persistência privada |
| simulations | F05,F07 |
| simulations-alternative | F05,F07; mesma aparência do cenário inicial, ver QA-B2 |
| simulations-custom | F06,F07,F08 |

## Qualidade da auditoria — correções mínimas de QA
- QA-B1: pipeline verde apesar de M/discover e M/finance ilegíveis. Verificar integridade de texto/botão/KPI e largura de cards em testes do módulo, não só scrollWidth. Registrar warning/erro de layout com seletor específico e screenshot. Integrar na infraestrutura apenas depois de reproduzir.
- QA-B2: `simulations` e `simulations-alternative` têm 5 tiles, altura 3572 e mesmos valores/controles D; checkbox já ativo na entrada. Não são dois estados visualmente distintos comprovados. Adicionar cenário oficial explícito, alternativa efetivamente diferente (duração/base via controle), e reset. Verificar oráculo semântico, não contar cliques.
- QA-B3: `organize-calendar-full` mostra workspace/recomendações. U: geometria inicial height 1440 e 3 tiles; captura pode crescer após diagnóstico. Não tratar altura inicial como altura final; guardar medida final e identificar mudança de layout. Verificar marcador de calendário completo e seleção semântica, sem mascarar conteúdo.
- QA-B4: em PR de módulo, capturar casos focados antes/depois no mesmo SHA de base/dados/viewport, comparar com baseline atualizada após UX137A; preservar QA01. Não exigir reexecutar todos os 82 em cada pequeno PR; executar conjunto impactado + smoke público, global na integração.
- QA-B5: cenário visual verde não certifica acessibilidade, contraste sobre imagens, teclado, auth ou links externos. Inspecionar em ambiente autorizado somente quando pertinente; nunca liberar rede/credenciais do QA isolado. Retenção de artefatos 14 dias: preservar resultados de baseline e refs, não versionar centenas de PNGs.

## Sequência proposta (seis PRs; sem implementação neste QA02B)
1. UX137A: fundação compartilhada A01–A10. Não mexer na lógica de domínios. Entregar contrato visual e smoke.
2. UX137B: exploração B01–B08. 3. UX137C: comparação C01–C08. 4. UX137D: planejamento D01–D08. 5. UX137E: Itália E01–E06. 6. UX137F: orçamento F01–F08.
A antes dos módulos; B/C/D/E/F podem ser sequenciais ou em paralelo apenas em arquivos disjuntos, com atualização da main e revisão de dependências. Evitar cinco branches concorrentes alterando app.py ou componentes compartilhados. Priorizar B/C/F após A pelos problemas de legibilidade/decisão; D/E conforme dependências. Revisão integrada final no último PR, sem novo PR por tela. Não abrir seis PRs vazios antes de validar este plano; prompts detalhados versionados separadamente para revisão.
## Não objetivos
Não alterar modelos, datas, fontes, regras de transporte, orçamento, ranking, adoção, persistência, navegação canônica, escopo oficial, cálculo ou evidências sem necessidade comprovada e autorização separada. Não usar cor como objetivo principal. Não remover ressalvas essenciais para reduzir scroll. Não considerar a auditoria prova de ausência de outros bugs.
