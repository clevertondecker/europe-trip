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

## Roadmap revisado — foco em concluir o planejamento (08/12/2026)

**Status: revisão documental para aprovação.** Não executa Fase 0, refatoração, testes novos nem merge. Os 48 achados, prioridades, evidências, 44 estados, 82 combinações e 338 screenshots históricos (SHA 36a2cf5) acima estão preservados. As propostas da auditoria são hipóteses de solução, não ordens de implementação. O objetivo é utilizar o Europe Trip para planejar a viagem, não entregar seis refatorações por obrigação.

### Autoridades documentais
- Este QA02B: autoridade dos achados, evidência histórica, triagem atual, dependências, gates e protocolo comum.
- [Prompts UX137A–F](../prompts/): escopo residual, critérios de aceite e testes por ID. Referenciam os achados; não repetem histórico ou protocolo comum.
- Descrições dos PRs: resumo, status, dependências/gate e links para documentos vigentes; sem reproduzir contrato ou checklist por ID.
- Registros `docs/qa/implementation/UX137*.md`: resultado individual, testes, causa e evidências antes/depois quando executados. Registro vazio não comprova execução. Uma linha por ID; não duplicar A06 nem outros IDs. O fechamento integrado referencia esses registros, sem criar outro backlog.
- Rastreabilidade: achado neste documento → comportamento esperado/critério/teste no prompt → evidência/resultado no registro. Não copiar toda a matriz a cada PR.

### Estado real e análise crítica
Main verificada `697734383641d32c6e556cf9905b63277367a5e9`. QA02A #413 merged nesse SHA, HEAD 1979349 com três pipelines aprovadas e nove jobs de QA global verdes; QA02B #414 draft ainda não sincronizado com main. #415–420 em Draft, base temporária QA02B. Sincronizar/retarget somente no momento autorizado, verificar diff. Nenhuma alteração produtiva nesta revisão.
- **Integração não comprovada pela captura isolada:** `tools/visual_qa/global_qa/capture.py` cria `browser.new_context` e página para cada cenário; fixtures/rotas são reinicializadas. Usar a mesma infraestrutura e funções nativas em uma sessão coerente para a jornada inicial/final. Não adicionar framework de QA, serviço de telemetria, gravação indiscriminada, ou aumentar indiscriminadamente a matriz.
- **QA-B1 confirmado como lacuna de oráculo:** `diagnostics.py` mede geometria main, palette, contagens e posição; não identifica quebra de texto/valor/CTA por componente. Não considerar todos os casos de wrap como erro.
- **QA-B2 confirmado como lacuna de cenário:** `scenarios.py` ativa apenas `ux127_custom_simulation` e checa container fin05c_comparison; `app.py` 1417–1456 alterna modos, 1480–1535 já permite `unified_stay`, `ux94_simulation_city`, dias Itália e reset FIN06B1. Não é prova de falha do motor. Reusar controles reais, não criar outro editor.
- **QA-B3 hipótese semântica, não defeito de calendário confirmado:** `scenarios.py` usa mesmo marcador genérico e seletor para semanal/completo. `ux120_organizer_navigation.py` mapeia FULL para Calendário completo; `app.py` 423–461 e 739–759 distingue semanal (render_smart_calendar), grupos (render_weekend_planner) e fluxo genérico (render_planning_journey); investigar roteamento completo/propósito e produtor antes de concluir. Um rótulo preciso pode bastar. Não criar calendário para satisfazer um teste.
- `ux_shared_ui_presentation.py` já contém page_header, kpi_cards, next_action, section_heading e status_indicator. A deve aproveitar o que existe, não definir novo design system nem recoloração global.
- REC12D1 #364 e D3 #366 merged; D2 #365 e D4 #367 abertos. UX136BC #405, D #408 e E #411 integrados. C confronta REC12B/C, DATA51C3, REC08/09, DATA47E, UX136/136A/136BC/136D/136E, FIN06C2 e #367. D investiga #365 junto dos contratos UX48/REC12. Não são dependências automáticas; limitar/dispensar propostas redundantes mediante evidência e decisão explícita, sem fechar PRs nem alterar ranking.
- FIN04A #387, FIN06B #402, B1 #404, B2 #406, C1 #407, C3 #410, C2 #412 merged. B2 já entrega subtotal/KPIs, distribuição/revisão em linhas e detalhes recolhidos. C2 agrega referências direcionais/complementares, transferência explícita de faixa adicional e proteções. E reusa ITA03, FIN03B e FIN06C3; F não reconstrói dashboard, ledger ou adoção. Status real do PR prevalece sobre corpo/relatório histórico desatualizado.
- UX134 #287 permanece adiado. Não ampliar escopo para múltiplos roteiros privados, pesquisa massiva, novo comparador, calendário, persistência ou cálculo.

### Fase 0 — preparação e revalidação (gate de escopo aprovado; CI/merge pendentes)

[Registro de execução da Fase 0 — tarefa 1](QA02B_PHASE0_PREPARATION.md): baseline sincronizada, pacote de evidências gerado. [Revalidação individual dirigida — 48 IDs](QA02B_PHASE0_REVALIDATION.md): triagem visual dos 48 IDs concluída. Jornada completa e armazenamento durável externo não confirmados; consultar decisão de encerramento abaixo.

1. Após aprovação do roadmap, sincronizar QA02B com main e validar dependências. Gate de escopo 0 aprovado conforme decisão abaixo; preparar UX137A sobre a branch QA02B sincronizada, sem merge automático. Integrar QA02B antes da integração de UX137A. Revalidar os 48 IDs contra main atualizada, usando primeiro evidências existentes e captura pontual para os que mudaram/estão inconclusivos; não repetir auditoria abrangente. Registrar por ID: reproduzido, resolvido com prova, sobreposto (quem resolve), não confirmado ou bloqueado pelo ambiente; evidência, causa quando conhecida e dono. Não marcar resolvido só porque CI passou. Revalidar no início de cada fase.
2. Preservar evidência representativa da [execução original](https://github.com/clevertondecker/europe-trip/actions/runs/48184803383) e [integração](https://github.com/clevertondecker/europe-trip/actions/runs/48188809082). Artefatos integração: D/M/U Explorar 16230981259/16230227012/16229694938; Planejar 16230017471/16231530331/16231286505; Orçamento 16229977350/16229174919/16229749782. Retenção 14 dias; links não são preservação. Guardar conjunto pequeno deduplicado (um screenshot pode cobrir vários achados), manifestos/resumos e índice SHA/run/cenário/viewport/tile/caminho/checksum em armazenamento durável autorizado; nunca dados privados/credenciais ou centenas de PNGs. Se expirar, reexecutar no SHA exato e identificar nova captura. Não baixar toda a matriz se amostra já cobre o objetivo.
3. Protocolo da jornada integrada, agora experimental e postergada para a Fase 7 por decisão abaixo: executar em um contexto/sessão, fixture sintética coerente, sem seed/reset entre tarefas, usando controles nativos e helpers de QA02A (isolamento mantido). Selecionar destinos/priorizar, confirmar escopo, comparar 2–5 bases, revisar e confirmar uma base, organizar visitas/deslocamentos e grupo, configurar Itália (rascunho/revisão), consultar orçamento, alterar alternativa e reset, salvar/recuperar quando possível. Cancelar uma proposta e comprovar ausência de mutação antes da confirmação; registrar snapshot seguro de plano/read model e estado por fronteira usando contratos existentes/testes complementares, sem expor estado privado. Persistência: backup/export/import local comprovado separadamente de autenticação/Drive/GCS real; se indisponível, marcar bloqueado e não simular sucesso. Priorizar desktop e reproduzir apenas bloqueios mobile relevantes. Anotar passos/interações reais (cliques, selects, confirmação, backtrack), primeira ação encontrada, retorno desnecessário, perda de contexto, ambiguidades e impacto percebido; medir mesmas tarefas e premissas na fase final. Não exigir redução numérica de interações se confirmação protege plano. Se bloqueado, documentar etapa, causa, alternativa segura; não mascarar nem prosseguir com fixture nova fingindo continuidade.
4. Avaliar QA-B1/B2/B3 antes dessa jornada. Antecipar na Fase 0 somente correção pequena, independente, comprovadamente necessária para confiança da jornada, com diff QA-only, casos positivos/negativos e autorização específica; caso contrário manter na fase dona, registrar limitação e não declarar evidência forte onde não há oráculo. Nenhuma correção antecipada autorizada por esta revisão. Priorizar QA-B2 se necessário para provar alternativa/reset; QA-B1 se bloquear leitura/verificação; QA-B3 somente se necessário para provar etapa de organização. Não condicionar a jornada inicial a redesenhos de produção.
5. **Gate 0 revisado e aprovado pelo usuário:** 48 IDs revalidados/classificados, amostra indexada entregue, limitações explícitas, QA-B1/B2/B3 nas fases donas e escopo residual priorizado. Piloto integrado parcial não bloqueia; armazenamento externo não confirmado (ZIP entregue, checksum registrado); merge somente após CI obrigatória verde e autorização.


### Decisão de encerramento proporcional — aprovada em 08/12/2026
O usuário aprovou explicitamente reduzir a Fase 0 e iniciar UX137A. A auditoria visual e a triagem dirigida permanecem válidas: 25 reproduzidos, 6 resolvidos visualmente (regressão funcional pendente), 4 sobrepostos, 11 não confirmados e 2 limitados pelo ambiente. A última execução do piloto (`67fd24e`, run 48203562405) comprovou descoberta, inclusão, prioridade, confirmação de escopo e seleção manual de Mulhouse/Strasbourg, sem mutação oficial nesses passos. Falhou na localização do valor Strasbourg no controle de revisão; revisão, cancelamento, adoção e handoff não confirmados nessa execução. Organização, Itália, orçamento e recuperação não executados. Não declarar jornada aprovada nem inferir defeito de negócio. O piloto fica preservado como execução manual `mode=journey` no workflow Visual QA — global, isolado e com falhas reais (sem continue-on-error), não mais requisito de PR. Capturas PR permanecem 82 combinações, relatório, QA01 e testes convencionais obrigatórios, sem enfraquecimento. Retomar jornada ao final, dentro #420, com evidência honesta da cobertura parcial. Foco imediato UX137A: QA-B1 e problemas compartilhados de leitura/responsividade/hierarquia; sem redesign, sem mudanças de negócio. #414 permanece aberto até validar o novo HEAD e obter autorização de merge. #415 pode iniciar preparação/QA-B1 em branch empilhada sobre #414, conforme aprovação, sem depender de piloto completo. Nenhuma outra fase automaticamente aprovada.

### Contratos de QA (reusar QA01/QA02A)
| ID | Oráculo mínimo e teste | Prazo se não antecipado |
|---|---|---|
| QA-B1 | Inspecionar elementos críticos reais (KPI dinheiro íntegro, texto/CTA visível, largura suficiente da coluna, clipping, overflow global indevido). Medir caixa/renderização e scroll local intencional; tolerância documentada, não penalizar wrap normal. Negativos controlados (valor partido, label cortado, botão parcial, coluna estreita e overflow global) e positivos (texto íntegro, wrap normal, tabela com scroll local). Registrar seletor, esperado/observado, imagem; sem zoom/fonte artificial/CSS QA-only. | Fase 1, antes de mudar UI compartilhada. |
| QA-B2 | Inicial oficial explícito; alterar base ou duração por controle; verificar hipótese e projeção (escopo/valor/read model conforme aplicável), TripPlan invariável, reset e retorno/restauração de contexto conforme FIN06B1. Negativo: checkbox sem mudança real não satisfaz alternativa; positivo: hipótese realmente diferente mesmo se total coincidir. Não exigir diferença monetária artificial. | Fase 6, antes de refatorar simulações. |
| QA-B3 | Investigar modo→rota→produtor/conteúdo e finalidade, verificar elemento específico da visão real, geometria após estabilização; negativo marcador seletor sem conteúdo; positivo rota correta e conteúdo correspondente. Se intencional, propor rótulo preciso em vez de reconstrução, mediante aprovação. | Fase 4, antes de refatorar organização. |
QA-B4/B5: baseline e candidato com fixture, dados, viewport, estado e premissas equivalentes; registrar SHA/run/tile, inspecionar imagens e interação. Não confundir DOM count/altura/scroll com usabilidade; QA verde não certifica auth, teclado, contraste sobre imagem ou mapa externo. Sem nova infraestrutura, credenciais, rede externa ou alterações de dados no sandbox.

### Reconciliação preliminar — 48 IDs (triagem estática, não inspeção atual)
| IDs | Responsabilidade e hipótese a revalidar |
|---|---|
| A01,A02,A04,A05,A07,A08,A09 | A somente causa compartilhada demonstrada; A05/A08 estado privado/mídia externa limitados pelo ambiente. |
| A03,A10 | QA-B1 e padrão compartilhado; B01/C04/F01 defeitos locais residuais. |
| A06 | Uma linha; sobreposto B05/C05/E04/F02/F06/F08. Regra mínima em A, migração contextual no dono; não duplicar renderer. |
| B01,B02,B03,B04,B05,B06,B07,B08 | Revalidar após A; B04/B08 handoff real; B07 mapa externo não confirmado. Cobertura/mapa somente falhas comprovadas, sem redesenho. |
| C01,C02,C03,C04,C05,C06,C07,C08 | UX136/REC12/FIN06 já entregaram parte substancial; C03/C04/C05 sobreposição #367; C07 degradação parcial existente pode exigir só teste; C08 adoção existente. Sem redesign abrangente. |
| D01,D02,D03,D04,D05,D06,D07,D08 | Prioridade funcional principal; D01/D03 sobreposição A; D05 hipótese semântica; D06 UX48/REC12D3 e avaliar necessidade #365; D08 jornada inicial deve evidenciar handoff. |
| E01,E02,E03,E04,E05,E06 | ITA03/FIN03B/FIN06C3 e projeção existente; 15 mobile/editor/revisão ausentes da amostra anterior. Sem nova calculadora. |
| F01,F02,F03,F04,F05,F06,F07,F08 | F01/A03; F02/F03/F08 forte sobreposição FIN06B2 e C2; F04 privado limitado; F05/F07 QA-B2 não prova falha de motor; F06 DOM/altura não bastam. Não reconstruir dashboard. |
Todos os 48 IDs permanecem no universo. Não declarar resolvidos sem nova prova.

### Gate de necessidade e execução — aplicável a cada PR
Antes de iniciar fase produtiva, com gate anterior aprovado e branch atualizada, revalidar seus IDs, identificar sobreposição/código existente, confirmar problema e causa, comparar alternativas e propor **escopo residual mínimo**. Apresentar evidência e recomendação para aprovação: implementar como planejado, reduzir, converter em regressão ou dispensar. Nenhuma fase obrigatória por constar do roadmap; não abrir PR adicional. Se dispensada, registrar IDs/evidência, decidir destino do PR separadamente com usuário; fase 7 permanece em #420. A fundação e B/C podem ser muito menores se jornada inicial comprovar utilidade. 
Após gate de necessidade aprovado: diagnosticar/reproduzir → evidência anterior e causa → menor solução suficiente/reuso → testes funcionais → captura posterior e comparação → revisar/remover redundâncias → apresentar limitações/evidência e solicitar gate de aceite. Não iniciar automaticamente próxima fase nem merge sem autorização explícita. Alteração crítica antecipada pequena e independente exige decisão específica e rastreabilidade.
Critérios comuns: ação principal encontrável, próxima etapa e consequência compreensíveis, preservação de contexto/estado, interações necessárias e regressões. Comparar mesmas entradas/viewport/fixture (D 1440×900, M 390×844, U 3440×1440 quando útil; notebook somente denso). Testes convencionais, QA01, QA02A focado e smoke 11 atividades quando transversal. Sem métricas isoladas de scroll/altura/cor/contagem DOM. Uma fonte de verdade, callbacks/keys/handoffs preservados; não remover ressalva essencial, informação útil, confirmação ou opção legítima para reduzir interações. Sem novo ranking, score, produtor financeiro/logístico, armazenamento, calendário, design system, wrappers ou abstrações preventivas. Não usar CSS para mascarar QA. Registrar por ID evidência/resultado no registro, sem duplicar histórico ou contrato.
**Gate de aceite:** testes e evidência visual, paridade funcional, resultados/resíduos com justificativa; aprovação explícita. Regressão crítica aberta bloqueia. Decisão de merge é independente e requer autorização.

### Roadmap e prioridade funcional
Manter IDs e fases originais por rastreabilidade. **D é a prioridade funcional principal**, não a última refatoração pesada depois de redesenhos. Sequência recomendada: 0 → A mínimo necessário → gates B/C (corrigir só bloqueios reais da jornada) → D → E → F → 7. Se B/C estiverem funcionais e não forem necessários para D, aprovar dispensa/redução ou reordenamento explícito para antecipar D; não saltar gates por conta própria. Não criar seis redesenhos obrigatórios nem paralelizar alterações de app.py. 
| Fase | PR | Entregável residual / gate de aceite |
|---|---|---|
| 0 | #414 | Backlog revalidado, evidência entregue, piloto parcial documentado; CI obrigatória e merge |
| 1 | #415 A | QA-B1, fundação mínima, 11 atividades sem regressão |
| 2 | #416 B | Descobrir→selecionar→priorizar→comparar, estado íntegro; reduzir/dispensar se comprovado |
| 3 | #417 C | Comparar 2–5, vantagens/perdas/lacunas e confirmação oficial, paridade; decisão #367 |
| 4 | #418 D | Prioridade funcional: organizar visitas/deslocamentos/agrupamentos/conflitos/compromissos; QA-B3 e decisão #365 |
| 5 | #419 E | Itália oficial/rascunho, 10/15 dias D/M, efeitos no restante e projeção consistente |
| 6 | #420 F | QA-B2, orçamento/simulações distintos e legíveis, sem dupla contabilização; pode reduzir escopo financeiro |
| 7 | #420 | Após gate 6 e autorização: repetir jornada inicial e fechar 48 IDs; mesmo PR, mesmo se F reduzido |
Decisões do usuário: aprovar roadmap e execução Fase 0; aprovar eventual antecipação de QA pequena (se necessária); aprovar escopo residual/dispensa/reordenação antes de cada fase, destino #365/#367 se redundantes, eventual mudança de rótulo Completo, tratamento de auth/persistência bloqueada, cada gate e merge. UX134 adiado.

### Fase 7 — validação integrada e encerramento
Retomar e completar a jornada integrada em sessão coerente, mesmas premissas onde houver baseline, comparando as etapas iniciais comprovadas e registrando separadamente a primeira validação das etapas antes não executadas. Não inventar comparação antes/depois de percurso não executado. Validar tarefas, interações, dificuldades, retornos, clareza, contexto e consequências. Confirmar escolha da base, organização de visitas/grupos, Itália 10/15 e projeção, consulta financeira, simulação/reset, recuperação quando autorizada. Rodar QA01, testes e matriz global QA02A existente (só ampliar focadamente por QA-B2/B3 e Itália 15 mobile se necessário). Demonstrar problemas eliminados, simplificação real, funções preservadas, regressões ausentes e pendências. Consolidar todos os 48 IDs individualmente com referência aos registros: resolvido, parcialmente resolvido, não confirmado ou postergado com justificativa e responsável. Não declarar tudo resolvido pela CI. Gate final: sem regressão crítica, evidência suficiente de jornada/persistência ou bloqueio explicitamente deliberado, aprovação humana. Fase 7 dentro de #420 mesmo se F reduzido; nenhum novo PR.

## Não objetivos
Não alterar modelos, datas, fontes, regras de transporte, orçamento, ranking, adoção, persistência, navegação canônica, escopo oficial, cálculo ou evidências sem necessidade comprovada e autorização separada. Não usar cor como objetivo principal. Não remover ressalvas essenciais para reduzir scroll. Não considerar a auditoria prova de ausência de outros bugs. O sucesso é concluir o planejamento, não acumular refatorações.
