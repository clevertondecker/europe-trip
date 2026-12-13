# UX146 — Consulta compacta de passeios e cotações

Atue como Staff Software Engineer, especialista em UX de produtos financeiros, Streamlit e arquitetura pragmática.

## 1. Objetivo e contexto

Base de referência: main `2c6d241`, após UX145 (#468) e FIN12A (#465). Antes de implementar, revisar o HEAD vigente, as dependências e os PRs concorrentes. A UX145 reorganizou a hierarquia externa de Simulações, mas as capturas reais da seção "Origem, substituição e referências dos passeios" mostram listas de parágrafos repetidos para cada destino, tabelas duplicadas, avisos técnicos, IDs e URLs extensas. A consulta parece um documento de auditoria. O usuário precisa descobrir rapidamente quanto custa cada passeio, quais parcelas já foram consideradas e o que falta pesquisar.

Não se limitar a colocar o conteúdo existente dentro de mais um expander. Reestruturar a informação: visão geral compacta → seleção de uma viagem/destino/referência → detalhes acionáveis → fontes e auditoria sob demanda. Aplicar o mesmo princípio em Cotações, sem transformar as duas telas em cópias da mesma página.

### Coordenação com FIN12B — revisão técnica de 13/12/2026

Proposta conceitualmente aprovada, revisada após [review 6322076730](https://github.com/clevertondecker/europe-trip/pull/469#pullrequestreview-6322076730) e alinhada à FIN12B (#466, HEAD `1a98689` ou posterior).

- UX146 é responsável pela consulta compacta em Despesas/Simulações e Cotações: preços, viagens/passeios, referências, condições, cobertura, pendências, estados e ações financeiras já existentes.
- FIN12B é responsável pela preparação de candidato, prévia antes/depois, confirmação/cancelamento da alteração do roteiro, delta financeiro, custos que permanecem e consequências sobre adoções. Sua consulta contextual no editor existente não recria catálogo ou tela de consulta UX146. Não implementar prévia de alteração do roteiro nem modificar editores de planejamento na UX146.
- Ambos consomem os produtores e contratos canônicos FIN12A. B1 da FIN12B pode avançar em paralelo em arquivos distintos; UX146 não é dependência técnica obrigatória de B1. Coordenar previamente qualquer interface compartilhada indispensável, sem abstrações antecipadas; sincronizar com main antes de implementar e no review integrado. Preservar UX144/145.

## 2. Diagnóstico verificado no código atual

- `route_budget_ui.py:303–420`: conciliação, tabela geral, todos os grupos, tabela de destinos, todos os detalhes por destino, referências complementares, tarifas direcionais, detalhes de outras rubricas e pendências globais são renderizados em sequência. As mesmas pendências aparecem em mais de um lugar. A função `_render_directional_choice` (~464–539) exibe alternativas e condições em sequência e mostra a soma indicativa €0–0 se `two_direction_eur=(0,0)`, mesmo quando não existem referências monetárias qualificadas (confirmar semântica no produtor, sem confundir gratuidade documentada com falta de preço).
- `financial_quotes_ui.py:130–244`: catálogo de moradia com cartões por observação, tabela comparativa, tabela de fontes, seleção e detalhes da referência; observações da mesma identidade podem ocupar várias linhas/cartões. Reaproveitar o agrupamento comprovado da UX145 em `housing_finance_ui.py`.
- `financial_quotes_ui.py:286–349`: passagens, seguro e instalação usam listas de referências e condições extensas; separar preço/contexto e fontes sob demanda. Preservar a hipótese de instalação, sem tratá-la como cotação integral.
- `quote_research_ui.py:355–451`: tabela de todas as cotações privadas, formulários de criação e pesquisa vinculada, seleção, adoção, edição, exclusão, comparação equivalente. Organizar o fluxo em torno da cotação selecionada; preservar autoridade, revisão da coleção e confirmação.
- `italy_financial_status_ui.py`: composição por categoria e fonte/memória da Itália. Revisar o consumidor em Cotações; alterar apenas se houver duplicação ou falta de legibilidade comprovada, preservando a UX144/145.
- Conferir demais consumidores de `render_route_budget`, `render_trip_expense_references`, `render_quotes_details` e dos componentes compartilhados, inclusive Visão financeira. Não duplicar implementações por tela.

## 3. Passeios: experiência desejada

### 3.1 Visão geral e unidade correta de leitura

Usar o relatório financeiro existente e exibir, junto ao subtotal, base, período/contexto oficial ou alternativa, quantidade de passeios/viagens e o estado da cobertura. Uma lista/tabela compacta com linhas por viagem agrupada ou passeio independente: nome legível, valor considerado para o casal (BRL), estado de cobertura e principal pendência/ação. Distinguir seleção, valor conhecido (inclusive gratuidade documentada), cobertura/pendência, origem, incidência e adoção em dimensões independentes; não prometer cotação final. Uma parcela pode ser parcial e ter origem estimada ou manual com adoção explícita. A lista inicial deve ser uma única representação compacta, não cartões e tabelas equivalentes lado a lado. Priorizar leitura rápida de preço, cobertura e próxima ação; evitar excesso de indicadores, controles, expanders e saltos de rolagem. Seleção inicial determinística e estável, ações próximas ao item; manter identidade UX144/145, alinhamento ultrawide e quebra natural no mobile. Valores em moeda original ficam junto à respectiva referência; manter o câmbio efetivamente utilizado quando houver conversão.

Em agrupamentos, usar a viagem como unidade de leitura e custos compartilhados como parcelas da viagem. Mostrar os destinos associados, o total conhecido e a composição (compartilhado vs. parcelas dos destinos), sem somar novamente o total da viagem a seus destinos. Para viagens sem trechos definidos, mostrar uma única pendência clara e encaminhar à organização do percurso existente; não propor ida e volta individual como custo do grupo. Se uma cidade aparece em mais de uma ocorrência, preservar identidade/escopo da ocorrência; não fundir por nome nem replicar valores agregados de um destino em vários grupos. Quando não for possível atribuir parcela por ocorrência, apresentar a parcela no nível comprovado e explicitar limitação. Não criar rateio. Consumir `group_details.total_known_brl`, `group_details.known_brl` (compartilhado), `group_details.destination_known_brl`, `destination_details` e `breakdown` reconciliados. Não usar soma de linhas visuais como novo total, nem repetir parcela agregada em ocorrências sem atribuição comprovada. Garantir conciliação em centavos; ausência de valor e cobertura parcial continuam explícitas. A provisão residual FIN09D, inclusive para escolhas futuras, não é preço de passeio e permanece separada.

### 3.2 Consulta de detalhe selecionado

Um seletor contextual (com opções legíveis e seleção estável) permite consultar apenas uma viagem ou um destino de cada vez. Não renderizar uma enciclopédia de todos os destinos; não usar um expander por item como solução principal. Mostrar primeiro:
- total conhecido e cobertura; transporte de ida/retorno ou trechos do grupo, ingressos/atividades, deslocamento local e pernoite conforme dados existentes;
- valor de cada componente, cobertura e pendências, origem (automática, pesquisada ou manual), incidência efetiva (considerada ou não somada) e adoção (explícita, incompatível, a revisar ou não aplicável) conforme dados canônicos; não colapsar essas dimensões em um único estado;
- pendências acionáveis em linguagem natural, agregadas apenas quando semanticamente equivalentes, sem eliminar distinções relevantes (ida vs. retorno, data, estação, quantidade);
- ações existentes de revisar percurso, pesquisar preço, selecionar/confirmar/remover adoção e editar faixa de adicionais, conforme contexto e permissões. Se não houver handoff compatível, orientar honestamente ao fluxo existente; não criar deep link ou contrato novo.

Exemplo de leitura (captura real, ilustrativo; não hardcode): Haut-Koenigsbourg — R$ 151,20 em parcelas conhecidas; ingresso considerado; transporte a pesquisar. Basel — sem valor conhecido; percurso agrupado a definir; atrações selecionadas sem ingresso aplicável. Alimentação CHF 56/casal e passe local CHF 19,80/casal/dia são referências contextuais não somadas. Freiburg — transporte e ingresso pendentes. Nenhuma dessas etiquetas autoriza adoção ou implica custo final.

### 3.3 Preparação global dos adicionais — P1

Preservar integralmente `_prepare_complementary_range()` em `route_budget_ui.py`: a preparação dos adicionais é global, independente da viagem/destino selecionado. Manter ação global próxima ao resumo financeiro; pode apresentar resumo compacto das escolhas, sem recriar a função por destino. Seleções, quantidades e referências de todos os destinos, substituições de almoço, limites de consumo, exclusão de alternativas duplicadas, confirmação de não duplicação e confirmação de substituir a faixa manual anterior continuam no mesmo contrato. Não filtrar o cálculo pelo detalhe visível, não somar novamente a faixa anterior, não transferir parcialmente por acidente. A seleção visual pode desmontar widgets de detalhe, mas não deve descartar rascunho global válido. Usar chaves e contratos existentes ou escopo de apresentação mínimo. Teste obrigatório: selecionar quantidades e referências em A, alternar para B, retornar A e conferir ambas as escolhas; confirmar transferência conjunta A+B e verificar equivalência em centavos com o comportamento anterior, inclusive substituição de refeição e rejeição ao exceder limite.

### 3.4 Referências e auditoria

Mostrar referências comparáveis em linhas com serviço, preço/unidade/moeda, status (considerado ou não somado), data/período e ação de consulta da fonte. Usar nomes de serviço legíveis (não `basel_zone_day`, `inbound`, `operator_published`). Quando não houver nome confiável, utilizar categoria e contexto; manter ID no detalhe técnico. Não fabricar nomes, interpretar código como preço ou ocultar a origem.

Fontes, data de consulta, validade, condições, elegibilidade, estação, descontos, cancelamento, limitações, memória de cálculo e conciliação ficam acessíveis sob demanda da referência selecionada. Links com rótulos humanos, sem URLs longas no fluxo principal. Mover o texto das demais rubricas para a auditoria financeira já existente, sem perder campos. Não repetir listas globais de pendências em cada destino quando a mesma informação já está representada; manter visão global resumida e detalhes completos auditáveis. Preservar referências opcionais, alimentação contextual (somente diferencial de refeição substituída quando comprovado), passes regionais e alternativas incompatíveis; nunca somar automaticamente.

Corrigir a apresentação €0–0 quando ambas as direções não têm preço qualificado. Ausência de dado não é zero; zero só é apresentado como gratuidade/valor explícito comprovado. Não exibir soma indicativa de dois sentidos quando o relatório não sustentar ambos; se houver uma única direção, identificá-la separadamente. Verificar EUR/CHF, quantidades por pessoa/casal/grupo, valores parciais e referências "desde". Se houver erro no produtor e não apenas na UI, documentar e encaminhar separadamente; não corrigir silenciosamente o ledger.

### 3.5 Incidência financeira, origem e adoção — P1

Pesquisa salva, vínculo ou favorito não prova incidência. Para marcar cotação privada como considerada, exigir correspondência entre identidade e revisão da evidência autoritativa e parcela efetivamente incluída no relatório canônico do mesmo contexto/render. A coleção de sessão pode servir à consulta, não à comprovação de incidência. `quote_research_ui.py:75–126` distingue leitura autoritativa e coleção em sessão; `financial_quotes_ui.py` obtém snapshot da projeção antes da atualização da coleção da tela. Se as revisões divergirem, não apresentar o preço em cache como considerado; mostrar estado de revisão/indisponibilidade de acordo com o produtor, preservando valor canônico e alternativa automática quando aplicável. Não inferir adoção pela presença do registro ou inventar estado de domínio. Testar atualização concorrente entre snapshot e lista, revisão divergente, cotação editada/excluída e indisponibilidade de armazenamento, inclusive ausência de evidência atual. Preservar limites FIN12A de elegibilidade e leitura autoritativa, sem ampliar vínculo para serviços não suportados.

## 4. Cotações: mesma organização, tarefa diferente

Cotações é o local principal de pesquisa e comparação; Simulações consulta os custos já considerados e prepara hipóteses. Reutilizar a apresentação compacta quando compatível, sem um novo motor de comparação, catálogo ou armazenamento.

- **Moradia pública:** primeiro contexto da janela e valor atual; agrupamento por identidade comprovada, observações distintas selecionáveis, preço/unidade/período/cobertura, referência útil e sem preço separadas. Não confundir mensal anunciado, hipótese parcial ou total integral. Reusar a lógica UX145; preservar filtros, numeração/identidade de observação, outras cidades, pesquisa assistida/privada, caução, condições e handoff para Simulações. Não triplicar cartões/tabelas/fontes; tabela completa como recurso de auditoria.
- **Minhas cotações:** lista compacta, seleção inequívoca por ID (nomes repetidos não confundem), informação de serviço, período, valor, moeda/unidade, cobertura, origem, incidência efetiva e estado da pesquisa/adoção, conforme seção 3.5, sem transformar todos os estados em badges. Selecionar uma cotação para ver detalhes, comparar equivalentes ou editar/excluir/adotar/remover adoção; fontes, condições comerciais, elegibilidade e informações técnicas sob demanda. Ações próximas da cotação, formulários sob demanda. Preservar criação de cotação avulsa ou vinculada, leitura privada autoritativa, revisão, falhas de armazenamento, recuperação, confirmação de exclusão escopada e concorrência. Nunca persistir dados privados em GitHub nem fazer gravação ou adoção por simples consulta.
- **Passagens e seguro:** revisar e, somente onde houver redundância ou dificuldade de consulta comprovada, substituir enumeração longa por visão compacta de opções/serviços e seleção de referência. Diferenciar anúncio em outra data, preço inicial, por pessoa, casal, itinerário não precificado integralmente, e hipóteses de planejamento. Expor fontes e condições selecionadas; preservar atribuição Itália/passagens e controles existentes.
- **Instalação:** preservar tabela compacta de referências existente se adequada; separar exemplo exploratório e itens recorrentes/opcionais quando necessário; preservar quantidades e semântica não adotada.
- **Lua de mel:** conferir duplicações; manter a composição de despesas por etapa aprovada na UX144/145, reduzir apenas repetição de evidência técnica e condições.
- Se o fluxo de pesquisa já for compacto, não reescrever por estética. Registrar o mapa antes/depois e o que foi mantido.

## 5. Contratos técnicos e limites

Preferir mudanças localizadas em `route_budget_ui.py`, `financial_quotes_ui.py`, `quote_research_ui.py` e componentes de apresentação realmente compartilháveis; `housing_finance_ui.py` e `italy_financial_status_ui.py` somente se houver necessidade comprovada. `app.py` apenas para conexão/posicionamento indispensável. Evitar camada genérica de cards ou framework paralelo. Produzir view-models puros mínimos se necessários para agrupamento visual e linguagem de estados; os valores vêm do report/ledger canônico. Não recalcular totais pela UI, alterar preços/fontes, projeções, pesos, reservas, margens, câmbio, política de adoção ou contratos de persistência. Não antecipar FIN12B (#466, impacto das decisões), REC12 ou UX134 (#287). Coordenar sobreposições e sincronizar com main antes do review.

Preservar:
- escopo de plano, conta, modo oficial/alternativa, base, datas, grupo/ocorrência, referência e revisão; limpar seleção incompatível e não herdar entre contas;
- chaves/namespace dos widgets existentes, rascunhos, revogação e restauração de aprovações, handoffs, retorno, remoção de adoção, permissão de edição e leitura canônica privada da FIN12A;
- no Streamlit, widgets condicionais podem ser limpos quando desmontados. Não perder rascunho ao trocar a seleção do detalhe; usar contratos de estado existentes e teste de retorno, ou manter editor relevante montado quando indispensável. Não presumir que expander recolhido evita execução. Não duplicar widgets, fazer manipulação artificial de DOM ou introduzir reset implícito. Nenhuma mutação financeira por seleção visual.
- faixa adicional existente, substituição de almoço, transferências de valores com confirmação, ajustes manuais e avisos essenciais de incompatibilidade. Não esconder advertência relevante para uma decisão ou controles de confirmação dentro de auditoria.

### 5.1 Recuperação, edição e adoção independentes da seleção — P1

Manter caminhos existentes de recuperação e remoção de decisões órfãs/incompatíveis, inclusive quando o destino sai do roteiro, a cotação é excluída, o relatório está indisponível ou os filtros ocultam uma referência. Revisar `render_recovery_controls`, `render_orphans` e revogação de ponteiros privados; não condicioná-los exclusivamente à lista de itens válidos ou ao detalhe selecionado. Preservar guarda de edição oficial/alternativa, datas, grupos, revisão, permissões e CAS. Se uma referência válida for ocultada pelo filtro, oferecer recuperação/consulta compatível com o fluxo existente, sem selecioná-la ou adotá-la automaticamente. Ao trocar seleção, manter rascunhos válidos escopados à identidade da cotação e plano, mas invalidar confirmações de exclusão ou adoção que perderam contexto/revisão; não reutilizar confirmação de outro item ou geração. Nenhuma mutação financeira por consulta. Testar remoção de órfão com relatório indisponível, exclusão de cotação vinculada, filtro ocultando referência, troca de seleção/geração, cancelamento, conflito CAS e recuperação após falha.

### 5.2 Desempenho e simplicidade

Reutilizar o relatório canônico e a leitura autoritativa compartilhada no mesmo contexto de renderização; não projetar ou ler armazenamento privado por linha, destino ou referência. Atualização/revalidação explícita e guardas de autoridade permanecem conforme FIN12A; compartilhar snapshot não autoriza cache obsoleto nem dispensa revalidação no ato de confirmar. Expander recolhido não impede execução Streamlit: preferir detalhe efetivamente selecionado; preservar editores e preparação global dos adicionais. Medir baseline e candidato com fixtures idênticas: renderização inicial, troca de seleção, abertura de detalhes, número de projeções e leituras privadas por render/tarefa, tempo representativo e comportamento sob indisponibilidade. Não alegar SLA do GCS real a partir de fixture. Reutilizar benchmarks/gates pertinentes; adicionar apenas medição necessária. Não introduzir caches complexos, infraestrutura, motores, catálogos, persistência ou frameworks genéricos.

## 6. Sequência de implementação (um PR, commits pequenos)

Antes de codar: inventariar os blocos e mapear decisão, edição, pesquisa e auditoria. Registrar baseline visual e desempenho nas mesmas fixtures/resoluções; sincronizar main.

1. **Passeios:** resumo consolidado e seleção contextual por viagem/destino, detalhe, referências e pendências. Corrigir apresentação de ausência de preço, preservar agrupamentos e faixa global de adicionais, adoções e recuperação.
2. **Minhas cotações:** consulta compacta, incidência comprovada, ações próximas à seleção, continuidade e recuperação; validar concorrência e autoridade.
3. **Moradia:** reutilizar agrupamento e componentes UX145, manter seleção da observação específica, filtros e handoff.
4. **Demais referências:** ajustes pontuais justificados em passagens, seguro, instalação e Itália; não redesenhar áreas adequadas.
5. **Validação integrada:** testes, replays, desempenho, comparação visual, continuidade Simulações ↔ Cotações, review formal e correções. Validar a integração futura com FIN12B sem antecipar seu escopo. Não realizar merge automaticamente.

Priorizar as duas primeiras etapas. Não dividir em novos PRs apenas por incremento.

## 7. Critérios de aceite verificáveis

- [ ] Consulta inicial mostra visão consolidada sem detalhes extensos de todos os destinos, mesmo com muitos passeios; no máximo um detalhe de viagem/destino selecionado por fluxo.
- [ ] Identificar rapidamente custo conhecido, principal pendência e próxima ação. Demonstrar percurso de consulta de um passeio, referência complementar e cotação privada; não exigir leitura de texto corrido.
- [ ] Grupo com trechos, grupo incompleto, passeio independente, repetição de destino e pernoite: mesmos valores e escopos do ledger; nenhuma dupla contagem, rateio ou ida/volta implícita.
- [ ] Preço desconhecido, zero documentado, uma direção, duas direções, CHF, EUR, "desde", unidade por pessoa/casal/grupo e fonte/validade: apresentação correta. Teste específico que €0–0 não aparece por falta de evidência.
- [ ] Preservar todas as fontes e condições técnicas acessíveis por consulta; IDs não aparecem como títulos públicos; nomes técnicos traduzidos sem alterar IDs canônicos.
- [ ] Testar troca de seleção, data/base, conta/restauração, retorno e cancelamento; rascunho e estado de adoção preservados/revogados corretamente. Consulta sem mudança de plano/ledger. Testar cotações privadas com armazenamento indisponível, revisão antiga, exclusão/adoção explícitas e comparação somente equivalente.
- [ ] Preservar testes FIN04A, FIN05D, FIN06B/FIN06C, FIN11, FIN12A e UX137F–145. Acrescentar AppTest e cenários browser representativos, sem enfraquecer oráculos.
- [ ] Comparar baseline/main atualizada e HEAD usando mesmos replays financeiros, incluindo os 45 registros já auditados na UX145 quando disponíveis. Verificar ledger, cobertura, valores, proveniência, grupos, reserva, caução e pendências. Normalizar apenas IDs aleatórios comprovados, preservando vínculos; nenhuma diferença financeira para entradas equivalentes.
- [ ] Capturas reais antes/depois em 1440×900, 390×844, 3440×1440, com fixtures públicas/sintéticas: grupos incompletos, vários destinos, moradia com múltiplas observações, cotação privada vinculada. Inspecionar PNGs manualmente; medir quantidade de blocos/linhas inicialmente visíveis, altura de scroll e cliques para tarefas reais (preço, pendência, fonte, adoção, retorno). Não inventar métricas nem alegar inspeção se indisponível. Relatar redução de poluição e acessibilidade, overflow e contraste; QA automatizada verde sozinha não é aceite visual.
- [ ] Cobertura, origem, incidência e adoção independentes: despesa parcial/adotada, preço em cache divergente, alteração concorrente e indisponibilidade; nunca marcar cotação antiga como considerada sem correspondência autoritativa e ledger.
- [ ] Adicionais globais: teste A → B → A, quantidades, referências e substituições de almoço preservadas, limite de consumo e confirmações de não duplicação/substituição; transferência A+B equivalente em centavos.
- [ ] Recuperação de decisões órfãs/incompatíveis mesmo sem relatório, sem destino/cotação ou com filtro ativo; rascunhos válidos preservados, confirmações inválidas descartadas; CAS e permissões preservados.
- [ ] Conciliação de group_details/destination_details/breakdown, sem repetir agregado em várias ocorrências; residual FIN09D separado do preço por passeio.
- [ ] Medir renderização inicial, seleção e abertura de detalhe, número de projeções e leituras privadas; nenhum aumento injustificado, nenhuma leitura/projeção por linha. Registrar resultados e limitações reais.
- [ ] Compatibilidade FIN12A e UX144/145, divisão com FIN12B sem prévia antes/depois ou edição concorrente do roteiro; validar integração quando disponível.
- [ ] CI completa, QA global e comparativa, review formal, registro de limitações. Manter draft até implementação/review; merge somente após autorização.

## Estado
Proposta conceitualmente aprovada e ajustada após review técnico; implementação não iniciada. Esta revisão altera somente documentação. Nenhum código de produção, teste ou modelo foi modificado; nenhuma validação de implementação é alegada. A execução começa mediante autorização para implementar. Não realizar merge automático.
