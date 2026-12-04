# UX133A — Cobertura de dados: proposta revisada (03/12/2026)

**Registro histórico da proposta de 03/12/2026.** Na main `12f3fa4`, a implementação UX133A já está presente em `ux132_coverage_page.py` e `ux133a_coverage_model.py`; os detalhes abaixo descrevem a proposta original, não o estado vigente. Substitui o plano inicial do PR #334. A branch será sincronizada com main após o merge da DATA47B (#333, 744228a). O redesign não altera dados, regras de negócio ou decisões da viagem.

## 1. Objetivo e diagnóstico verificado

Responder a quatro perguntas: o que sabemos, quão confiável é, o que falta pesquisar e quais lacunas podem impactar a decisão. O produto atende a dois adultos em estadia de aproximadamente 60 noites com trabalho remoto. Cobertura é diagnóstico, não ranking, orçamento nem roteiro.

| Constatação | Evidência no código | Consequência |
|---|---|---|
| A visão geral usa três blocos com indicadores e botões para as áreas | ux132_coverage_page.py, _render_overview e render_research_coverage | Repetição de sínteses e navegação em dois níveis |
| DATA24 enumera pares dirigidos do catálogo de bases e destinos; local excluído do denominador | data24_coverage_model.py, rail_coverage e coverage_counts | Um filtro de base deve restringir origens, nunca inferir destinos; tempos de ida não são viabilidade |
| Os filtros ferroviários de busca/recorte não mudam os indicadores globais | ux132_research_coverage_ui.py, render_rail_coverage | Totais globais explícitos hoje; redesign deve distinguir filtro de população e filtro visual |
| Atrações possuem unidades de destino e atração, com gaps próprios | ux132c1_attraction_coverage_model.py, INDICATORS, attraction_gaps, gap_count | Não ligar atração à origem artificialmente; ingresso desconhecido não é não aplicável |
| D-004 limita a auditoria a descriptive_ids e separa prioridade histórica, named_candidates, five_base_study_ids e shortlist | data24_d004_audit_model.py, scope_for_d004, project_living_evidence | Ausência de linha auditada não implica ausência de evidência contemporânea; official_finalist_ids e priority_assignment são None |
| Cinco bases DATA25 são recorte aprovado em 25/11/2026 | data25_priority_rail_model.py, RESEARCH_BASE_IDS, RESEARCH_SCOPE_APPROVED_AT | Não representa interesse atual nem conjunto finalista |
| Morar/trabalhar escolhe recorte auditado, porém os renderizadores de mensal, AirDNA e alimentação recebem a visão completa | ux132c2_living_coverage_ui.py, render_living_coverage, _render_monthly_housing_offers, _render_housing_market_indicators, _render_dining_coverage | Denominadores diferentes coexistem sem hierarquia adequada; seleção de cinco não limita todas as tabelas |
| D-004 já classifica lacunas decisórias/complementares e preserva contexto | data24_d004_audit_model.py, living_research_gaps, research_gaps | Reutilizar; não ranquear por número de lacunas. Classificação legada de cotações precisa ser contextualizada com documentação atual |
| Presença e utilidade ferroviária são distintas | rec06_base_research_model.py, source_crosscheck_pending, complete_nonrail_reference; rec10_recommendation_policy.py, _usable_time, select_integral_option, qualify | Referências disputadas, não reproduzidas, pendentes e opções parciais não ganham utilidade; opções integrais não ferroviárias podem ser válidas sem tempo ferroviário. REC11 refletida nos campos de revisão/conciliação consumidos pela política; rastrear seus produtores antes da implementação |
| DATA47B já separa registros e grupos qualificados | data26a_housing_evidence_model.py, project_housing_evidence, _project_monthly_offers, _project_quotes; ux132c2_living_coverage_model.py, build_living_view | Usar records_by_base e by_base; nunca requalificar pela UI |
| Existe seleção de destinos do usuário, não uma lista confirmada de cidades-base favoritas | ux502_destination_interests_model.py, selected_destinations_for_comparison; recommendation_scope_model.py, _snapshot e reconcile_scope; app.py, scenario_base_selected | Wishlist/recomendação e base exploratória têm semânticas distintas; não tratar shortlist histórica, base atual ou sugestões como interesse atual em bases |

Limites do diagnóstico: inspeção estática da main, dos renderizadores e modelos principais; não renderizei o app autenticado/mobile nem executei suíte. Preferência atual por bases não foi localizada nas fontes examinadas; não afirmar inexistência em todo o projeto. Antes de implementação, localizar entrada real da página, produtores REC11, consumidores/testes e API pública de ComparisonDestinations; não duplicar lógica privada de REC10.

## 2. Decisões sobre as sugestões

- **Aceitar** filtro por domínio e distinguir população documental da visual. A ideia inicial de um único filtro universal é rejeitada: causa perda semântica em atrações.
- **Aceitar parcialmente** recorte de interesse: destinos de interesse têm contrato existente; cidades-base de interesse não têm fonte confirmada. No MVP oferecer Todas, Personalizada e Recorte histórico auditado (no detalhe/metodologia). Não inserir "Prioritárias" como escolha padrão. Se futuramente houver fonte explícita de preferências de base, oferecer opção rotulada e somente leitura.
- **Aceitar** separar presença, qualificação e utilidade, sem construir taxonomia universal. Usar textos de apresentação sobre estados canônicos; preservar coexistência e limitações.
- **Aceitar com limites** pendências acionáveis; não adotar exemplos como novas regras. Usar classificações canônicas onde existem, outras sem prioridade atribuída. Não recalcular recomendação nem concluir que lacuna impede a viagem.
- **Simplificar** a arquitetura visual: dois modos principais, Diagnóstico (padrão, matriz e detalhe por cidade ou destino) e Pendências. O resumo fica no Diagnóstico; detalhe por assunto via seletor contextual, não terceira página concorrente. Um seletor compacto Cidades-base / Transporte / Destinos e atrações permite consulta por unidade sem duplicar resumos. Metodologia em um expander. Evitar st.tabs que executam todos os conteúdos; renderizar apenas modo/detalhe escolhido.
- **Aceitar** integrar DATA47B sem duplicar qualificação e preservar HOUSING01 privada. Nenhuma alteração semântica em orçamento, ranking ou planejamento.

## 3. Semântica dos recortes

| Domínio | Unidade / população | Regra |
|---|---|---|
| Bases / moradia | IDs do catálogo ampliado de bases | Filtro de bases direto; anúncios e grupos por ID, referências e cotações em séries separadas |
| Alimentação | cidades do catálogo de base; cardápios em detalhe | dining_coverage por IDs e critérios de city_research_round2, não confundir pacote histórico com referência atual |
| Clima, cotidiano histórico, coworking, internet | subconjunto D-004 descriptive_ids | Interseção explícita com bases selecionadas; exibir auditadas N de M e não auditadas M-N; não inventar linha D-004 |
| Transporte | par dirigido base → destino, elegíveis não locais | restringir origem pelo filtro de bases; recorte de destino independente (todos por padrão, de interesse ou personalizado); coverage_counts sobre células canônicas do recorte; mostrar local separadamente |
| Atrações | destinos e atrações únicas | mesmo recorte de destinos quando escolhido; filtro de bases não se aplica. Usar IDs do catálogo e relações existentes, jamais deduzir atrações de uma origem |
| Tarifas, retornos e produtos regionais | pares, pesquisas datadas, produtos com geografia e universo próprio | filtrar pares por interseção quando aplicável; preservar denominador original do lote com rótulo; produtos não mapeados ficam em contexto independente |
| Pesquisa privada | observações autorizadas do plano/janela | seção privada separada, não integra numeradores públicos; nunca salva ou publica a partir de Cobertura |

Estado local da página: seleção de bases, seleção independente de destinos, modo, foco de detalhe e busca/ordenação visual. Buscar não muda população, mostrar visíveis de selecionados; recortes sim. Personalizada vazia permanece vazia, sem fallback silencioso. Destinos de interesse: consumir projeção canônica atual de interesses/ComparisonDestinations após conferir integração real; descartados não entram; lista vazia mostra mensagem e não muda automaticamente para todos. Seleção de interesse não confirma roteiro. Manter preferência de recorte ao alternar visões; reconciliar IDs removidos, sem alterar wishlist/plano ou widgets de recomendação.

## 4. Mapa de indicadores e qualidade

| Indicador | Fonte canônica | Unidade / interpretação |
|---|---|---|
| Tempos de ida documentados | DATA24 coverage_counts / rail_coverage | pares não locais com histórico ou indicativo; não inclui retorno nem atesta operação |
| Opção utilizável para análise | REC10 qualificação, REC06 opções integrais e revisões REC11/REC07 | usar resultado/predicado canônico extraído/reutilizado após verificar semântica exata (locais e denominador podem diferir de DATA24). Não executar ranking para obter indicador; se não houver projeção segura na primeira etapa, mostrar apenas estados existentes e adiar agregado |
| Tarifas/retornos | DATA26B/B1, render_fare_evidence e projeções atuais | referências de ida, retorno independente, cotação completa e lote de calendário separados |
| Catálogo e qualidade das atrações | DATA24 attraction_inventory/attraction_counts, UX132C1, revisões documentais | destino com atrações, foto contextual; por atração descrição, duração editorial, ingresso publicado/desconhecido/não aplicável, foto e acesso; horários não medidos |
| Moradia histórica | D-004 living_counts, housing.summary/overview | somente auditadas; contador legado não prova cotação |
| Mercado de temporada | DATA47A housing_market_indicators | cidades com indicador agregado ADR, não preço mensal nem disponibilidade |
| Mensal documentado / qualificado | DATA47B housing_monthly_offers.records_by_base/by_base | cidades com ≥1 registro / ≥1 qualificado; quantidade de anúncios e grupos com ≥3 separados; preço e condições desconhecidas permanecem |
| Cotações 2027 | DATA26A quotes.by_base, groups | cotações individuais datadas; grupos comparáveis por janela/moeda, documentação completa distinta de independently_verified |
| Alimentação | city_research_round2.dining_references / dining_reference_usable / dinner_menu_sample | cidades com referência mínima, cardápios qualificados e fonte; não média de mercado |
| Cesta, passe, clima, coworking e internet | D-004 living_counts e referências contemporâneas urban_pass_reference/pack_reference | denominadores auditados; histórico e contemporâneo lado a lado quando necessário, nunca somados; internet 2027 true/false/None distintos |

Main inspecionada após merge DATA47B: 28 registros em 19 cidades, 18 qualificados em 12 cidades, 10 preliminares, 25 indicadores AirDNA, 0 cotações individuais. São baseline do inventário lido, não constantes da interface. A contagem de grupos e recortes virá da projeção já validada. Não se declara execução local da projeção Python nesta revisão documental.

## 5. Arquitetura visual — wireframe (não screenshot)

    COBERTURA DE DADOS
    O que sabemos e o que ainda precisamos confirmar.

    Cidades-base: [Todas | Personalizada ▾]     34 selecionadas
    Destinos:     [Todos | De interesse | Personalizada ▾]
    Destinos e atrações têm recorte próprio; bases são origens de transporte.

    [ Diagnóstico ] [ Pendências ]

    DIAGNÓSTICO — síntese (até 4 indicadores, cada qual com unidade)
    Moradia mensal      12/34 bases qualificadas | 19/34 documentadas
    Transporte         N/M pares não locais com referência de ida
    Atrações           N/M destinos com atrações catalogadas
    Trabalho remoto    N/M bases auditadas com internet 2027 confirmada
    * valores N/M ilustrativos; população e status dinâmicos *

    Explorar: [ Cidades-base | Transporte | Destinos e atrações ]
    [Pesquisar] [Ordenar por nome]          X visíveis de Y no recorte

    Base       Hospedagem          Alimentação       Remoto       Clima
    Metz       2 qual. / 3 doc.    ...               ...          ...
    Arlon      1 preliminar       ...               Não auditado* ...
    * apenas se não houver linha na auditoria; não implica ausência de outras fontes *

    Detalhar [cidade selecionada ▾]   Assunto [Hospedagem ▾]
    Anúncios qualificados e preliminares | cotações datadas
    [Consultar registros, taxas, fontes e ressalvas]
    Contexto histórico e mercado agregado [expandir se necessário]

    PENDÊNCIAS — (modo alternativo, não exibido simultaneamente)
    [Assunto ▾] [Estado ▾] [Cidade/destino ▾]
    Para decidir — quando modelo canônico classifica
    Local / informação faltante / situação / próxima confirmação / fonte existente
    Complementares — classificação canônica
    Relevância não classificada — quando não há regra confiável
    [Consultar detalhe] (somente navegação de leitura)

    [Metodologia e limites dos indicadores ▾]

No recorte Transporte a matriz é por origem com contagens de pares e detalhe por par; no recorte Destinos e atrações a matriz é por destino, com detalhe de atração. Assim a visão por assunto permanece disponível sem uma terceira navegação paralela. Cada detalhe tem um seletor de assunto pertinente à unidade. Em mobile, tabelas compactas e detalhes abaixo, sem dependência de cor ou hover. A ideia anterior de seis cards iguais e quatro blocos de moradia no topo é rejeitada: moradia é importante mas não domina todas as unidades.

## 6. Estados de evidência e pendências

Não criar enum universal persistido. Mostrar badges/texto de apresentação conforme o campo e seu contrato:
- Qualificado e preliminar coexistem, com contagens e ressalvas do DATA47B; cotação datada é outra dimensão.
- Histórico/contextual, indicativo e utilizável não são sinônimos; manter a classificação original e data.
- Não auditado = fora da população D-004, não ausência de dado público.
- Não pesquisado/sem registro, desconhecido (null), negativo (false), conflitante/pendente de confirmação: não colapsar.
- Local/fora do escopo e não aplicável têm semânticas distintas. Mostrar traço apenas com legenda inequívoca.
- Sem população elegível = N/A, não 0%; falha de carregamento = indisponível, não lacuna.

Pendências: usar living_research_gaps do D-004 para decisões e complementos, mas não reproduzir cegamente o contador legado; conciliar em apresentação com documentação DATA26A no mesmo requisito/janela. Se não houver equivalência comprovada manter a ressalva histórica. Para bases não auditadas, mostrar necessidade de auditoria quando pertinente e lacunas contemporâneas reais da projeção mensal/cotações; não fabricar lista de requisitos ausentes. Transporte usa no_time, conflitos e revisões das células e retorno/última milha explícitos; relevância decisória de destino pode ser contextualizada por interesse confirmado, não por novo peso. Atrações usa attraction_gaps/gap_count; fotos só entram em complementares se classificação existente for confirmada, caso contrário ficam sem relevância classificada. Não transformar todo campo null em ação. Quando existente, linha indica informação, entidade, motivo canônico, evidência atual, o que confirmar e referência. Agrupar por requisito/entidade, não duplicar a mesma lacuna em todas as tabelas. Ordem por grupo/assunto/nome, sem score. Não ocultar pendências decisórias por volume de fotos.

## 7. Reutilização / remoção

- ux132_coverage_page.py: substituir composição, manter ponto de entrada e navegação externa.
- ux132_research_coverage_model.py: build_coverage_view, project_coverage_view, connection_rows, _documentary_detail; adaptar recorte na fronteira das projeções, reutilizar coverage_counts. Preservar detalhes de tarifa/retorno/produtos e REC06 de ux132_research_coverage_ui.py.
- ux132c1_attraction_coverage_model.py: inventory/view, indicator_rows, attraction_gaps, gap_count, detail_rows, filtros; reaproveitar _render_source_detail e fontes no UI.
- ux132c2_living_coverage_model.py: build_living_view, scope_membership, complementary_coworking, documented_housing_counts e living_counts; manter acesso a projeções públicas por ID fora D-004. Reaproveitar renderizadores de detalhes de moradia, mercado, alimentação, clima e remoto; preservar pesquisa privada contextual.
- ux132_coverage_shared.py, ux_widget_state.py, section_heading e componentes nativos: usar onde já adequado.
- Candidatos a remoção após teste de consumidores: _render_overview e botões _open_domain redundantes, cards/indicadores repetidos de render_living_summary, selects de recorte por domínio substituídos por contexto global, resumo histórico repetido e tabelas completas simultâneas. Não remover funções ainda usadas por outras telas/testes; verificar referências. Manter metodologia, evidências e detalhes. Evitar camada genérica/adaptadores, novos caches e múltiplas construções das mesmas projeções por rerun.

## 8. Plano incremental após aprovação

1. Sincronizar main e inventariar chamadas/testes, inclusive produtores REC11 e fonte de interesses; fechar mapa de equivalência e baseline com testes. Projeções canônicas como fonte de verdade. Não alterar regras.
2. Implementar pequenos seletores/projeção pura de recorte por domínio, preservando validação pública integral antes de filtrar. Testar população, IDs e não mutação.
3. Implementar Diagnóstico: cabeçalho, resumo compacto, matriz de bases e detalhe; manter caminho antigo até preservar informações.
4. Migrar Transporte e Destinos e atrações para unidades próprias, com detalhe por assunto e destino independente.
5. Implementar Pendências a partir de regras existentes, sem ranking. Resolver links internos por estado de leitura.
6. Remover redundâncias comprovadas após paridade de fontes/indicadores, preservar componentes úteis e privados. Revisar performance, teclado, mobile e estados vazios/falhas.
7. Executar suíte, comparar denominadores e dados com baseline dinâmica, screenshots reais quando possível, revisar diff e CI. Manter draft até revisão e autorização.

## 9. Critérios de aceite

- [ ] Catálogo dinâmico por padrão; cinco bases DATA25 apenas históricas; seleção personalizada não altera plano.
- [ ] Selecionar Mulhouse como origem não elimina Colmar, Strasbourg, Basel ou outros destinos; atrações não filtradas pela base. Recorte de destinos explícito e independente, sem associação artificial.
- [ ] Busca/ordenação apenas visuais; recorte altera numerador/denominador coerentes. Zero elegível = N/A. Cidades não auditadas identificadas sem esconder DATA47B/dining existentes.
- [ ] Paridade DATA24 por pares não locais, REC10/REC06 por semântica canônica de utilidade quando exposta, nenhum falso agregado. Tarifas/retorno e atrações preservam unidades próprias.
- [ ] Paridade de DATA47B: registros qualificados/preliminares e grupos da projeção, AirDNA e histórico independentes, cotação datada/confirmada distinta, taxas sazonais, conflitos, datas e fontes acessíveis. Não inferir disponibilidade/total 2027.
- [ ] False, null, conflito, ausência, não aplicável, não auditado e histórico diferenciados onde o contrato permite.
- [ ] Pendências decisórias, complementares e sem classificação visíveis, acionáveis e sem pontuação; não promover fotografia a blocker sem evidência.
- [ ] Um resumo por modo, detalhes sob demanda; não renderizar blocos extensos simultaneamente. Sem depender apenas de cor. Testar teclado, largura estreita, erros e filtros vazios.
- [ ] Pesquisa privada isolada, leitura apenas; nenhuma mudança em dados públicos, recomendação, orçamento, roteiro, comparação, planos ou armazenamento.
- [ ] Testes de recorte, seleção reconciliada, troca de modo, paridade de projeções, preservação de fontes, isolamento, contratos e navegação; evitar asserções de contagem de produção fixa.
- [ ] Revisão visual em ambiente real quando disponível; documentar se não for possível. CI e review final, sem merge automático.

## 10. Riscos e decisões pendentes

- Recortes diferentes não podem ser apresentados como denominador comum; detalhe de tarifa/lote pode permanecer com escopo independente identificado.
- Exibir utilidade REC10 sem reutilizar regra arrisca divergência; não copiar _usable_time nem executar ranking; decidir extração mínima após inspeção dos consumidores e testes.
- Preferências de destinos podem depender de estado privado/autenticação; ler apenas a projeção existente; se não houver integração segura no MVP, manter Todos/Personalizada com limitação clara.
- Auditoria histórica não abrange todas as bases; não ampliar artificialmente D-004. Novos dados entram pelo modelo contemporâneo.
- Streamlit reruns podem repetir trabalho; construir cada projeção no máximo uma vez por execução quando necessária, sem novo cache até medição.
- Não foi feita revisão visual em execução nesta fase nem auditoria exaustiva dos produtores REC11/testes. Aprovação desta proposta é condição para implementar; nenhum código funcional foi alterado.
