# UX152 — Redesign visual da comparação de cidades-base (benchmark Tripbase)

## Papel e objetivo
Atue como Staff Software Engineer especialista em Python, Streamlit, UX/UI de produtos de planejamento, acessibilidade e Playwright. Transforme a comparação de cidades-base do europe-trip em uma ferramenta de decisão visual, clara e compacta. A entrega é **de apresentação**, não uma nova metodologia de seleção de cidades nem um novo motor financeiro.

O usuário se sente perdido ao interpretar a quantidade de dados e quer identificar rapidamente por que uma cidade é melhor em determinado aspecto e quais são os trade-offs. O benchmark é a comparação de cidades do [Tripbase](https://www.tripbase.com/compare/mulhouse-france-vs-strasbourg-france-vs-freiburg-germany/) e, como referência secundária de hierarquia visual, seu [True Cost Calculator](https://www.tripbase.com/tools/true-cost-calculator/): cabeçalhos por cidade, categorias de métricas alinhadas, destaques por critério, cores discretas, informação progressiva. Não importar scores, preços, rankings, textos, imagens, widgets ou metodologia do Tripbase. Não copiar identidade visual literalmente; adaptar aos tokens atuais do app.

**Estado inicial: proposta documental em draft; não implementar antes do aceite explícito do mantenedor.** Depois do aceite do prompt, executar diagnóstico inicial e registrar o layout real e o plano refinado antes de editar código produtivo. Se o diagnóstico revelar alteração material de escopo ou comportamento, solicitar novo aceite; decisões menores de apresentação ficam a cargo da implementação.

## 1. Escopo e fronteiras
Priorizar a **comparação principal de cidades-base** no fluxo Explorar/Comparar bases, após a seleção de cidades e do conjunto de destinos. Não redesenhar catálogo, recomendações, Meu roteiro, Orçamento, Simulações, Cotações, perfil individual da cidade ou navegação global. Não criar uma tela paralela ou uma segunda comparação concorrente.
- Preservar o comportamento de UX138A/B (cards, destaque logístico e semânticas), UX149 (identidade compartilhada), REC10/REC13, BASE04B/BASE04C e FIN15B (#479, merge 74e3a5d). A pesquisa das candidatas permanece opt-in, separada do ranking e orçamento oficial.
- PRs concorrentes: UX150 (#480), simplificação financeira; UX151 (#481), integração da jornada Explorar → Planejar. Não alterar seus fluxos, labels/contratos de estado, stores ou componentes financeiros compartilhados sem necessidade demonstrada. Revisar estado de ambos antes de iniciar; se houver alterações concorrentes na main, integrar com cuidado e refazer baseline relevante. Se uma ideia depender de UX151, propor follow-up, não bloquear ou duplicar a jornada.
- Manter seleção, ordenação, recomendações, cobertura, destinos ativos, prioridades, limites de tempo, filtros, revisão explícita de escopo, origem oficial/hipotética, navegação, ações e persistência. Nenhum dado privado acessado implicitamente. Nenhuma pesquisa adicional de preços ou rotas, API paga ou TinyFish.
- Não mexer em critérios financeiros, taxa de câmbio, ledger, valores manuais/adotados, cenários, ranking, catálogo, plano privado ou elegibilidade. Sem criar novos scores/ratings, índices compostos ou vencedores gerais.

## 2. Diagnóstico obrigatório (A)
Leia AGENTS.md, política de conectividade habitual e os prompts/auditorias relevantes. Rastreie o renderizador realmente ativo e seus consumidores. Pontos de partida conferidos estaticamente na main:
- **Prioridade P1 — `ux87_inline_base_comparison_ui.py`**: `render_inline_comparison` é o orquestrador existente de 2–5 bases, e `project_inline_comparison` valida escopo e produz a projeção canônica. Investigar primeiro este fluxo e `ux113_comparison_panorama_ui.py` (`render_comparison_panorama`) e `ux97_comparison_visual_ui.py` (`selected_matrix_html`, `summary_panel_html`). Preservar a navegação por assunto Resumo/Logística/Custos/Rotina, `ux135_area` e shadow, reconciliação DATA47E em todas as áreas, slot de revisão UX114 preenchido exatamente uma vez, fallback documental e fontes quando projeção/renderização prática falha. Não substituir a navegação por uma cadeia de expanders nem montar todos os produtores simultaneamente para preencher o esboço. Reorganizar a área Resumo e os renderizadores existentes antes de propor matriz nova; só criar adaptador/componente mínimo se diagnóstico mostrar lacuna real. Não mover lógica de projeção para HTML/CSS nem duplicar matriz/dados/consultas. Revisar consumidores de UX87/UX113, inclusive UX151.
- `rec03a_suggestions_ui.py` (_render_quick_comparison, comparison_overview_rows, render_suggestions; delimitar catálogo/sugestões versus comparação);
- `practical_trip_comparison_ui.py` (render_practical_logistics, practical_matrix_html, distribution/proximity_counts, highlight_cards/highlights_html, fontes e composição);
- `rec08_economic_comparison_ui.py` (render_from_comparison, project_comparison_economics, render_rent_transport_tradeoff, render_stay_scenarios); identificar dados disponíveis sem executar consultas extras nem reimplementar cálculos;
- `base04b_research_comparison_ui.py` (consulta opt-in, amostras e evidências por janela);
- `ux96_comparison_visual_ui.py`, `ux_shared_ui_presentation.py` e `assets/styles.css` (contratos e componentes atuais; inspecionar consumidores);
- harness `tools/visual_qa/global_qa/` e testes existentes UX138A/B, BASE04B, REC08, FIN08/FIN13. Identificar outros arquivos efetivamente envolvidos antes de decidir onde alterar.

Reproduzir com fixtures públicas em 2, 3 e, quando suportado, 4/5 cidades, escopo curto e denso, dados completos/parciais e candidatos de pesquisa. Capturar desktop, notebook, ultrawide e mobile, claro/escuro representativos. Mapear: posição e repetição de métricas, título, ações, seções, navegação, distância vertical até a comparação útil, largura real e excesso de branco. Identificar valores canônicos e unidades de cada métrica; registrar se não há indicador equivalente ou se a referência é parcial. Não pressupor que toda ideia do esboço é necessária. Produzir diagnóstico e layout refinado, com decisões manter/reorganizar/recolher/descartar e motivos. Preservar como baseline todas as evidências úteis. Se execução inviável, registrar bloqueio e não alegar inspeção visual.

## 3. Layout de referência (B1)
Hierarquia proposta, da esquerda para a direita no desktop, com ordem estável das cidades:
1. Cabeçalho compacto: "Comparar cidades-base", contexto do mesmo escopo de destinos, duração de hospedagem/viagem e número de viajantes quando disponíveis. Manter seletores e ação de revisão existentes, sem mudar seus fluxos.
2. Cards por cidade, alinhados na mesma linha: nome e país, distinção clara da base atual (se realmente escolhida) versus alternativa; qualificação/elegibilidade e pendências críticas. Até 2–3 indicadores principais de decisão, preferencialmente custo de moradia, proximidade de destinos e/ou reserva/caixa **somente se o produtor atual fornece valores equivalentes no mesmo cenário**. Não preencher cards a partir dos valores ilustrativos do chat. Evitar repetir métricas logo abaixo: resumo para orientar, matriz para analisar.
3. Matriz única de comparação, alinhada por critério e cidade. Categorias recolhíveis, com cabeçalho inequívoco, resumo e detalhamento na mesma ordem. Financeiro e logística visíveis de início quando existem dados relevantes; evidências e detalhes secundários organizados sob demanda. A ordem final deve refletir uso real e não obrigar rolagem desnecessária.
4. Trade-offs curtos, derivados de comparações válidas já disponíveis. Reutilizar highlights e contrastes existentes, com identidade de base/destino/sentido e evidência intactas. Não somar diferenças, generalizar um exemplo ou gerar justificativas subjetivas.
5. Fontes, rotas, amostras, composição, tabelas extensas e demais detalhes continuam acessíveis pelos controles existentes ou agrupamento equivalente. Não ocultar avisos materiais para ganhar espaço.

Esboço conceitual (sem números inventados):
```text
COMPARAR CIDADES-BASE       [escopo atual / destinos / duração]
 [seleção e ações atuais]
        Colmar          Sélestat         Mulhouse
        Base atual      Alternativa      Alternativa
        Moradia         Moradia          Moradia
        [proximidade]   [proximidade]    [proximidade]

 Financeiro                                    [recolher]
 Indicador                 Colmar   Sélestat   Mulhouse
 Moradia                    ...        ...        ...
 Caução (fora despesa)      ...        ...        ...
 Reserva recomendada*       ...        ...        ...
 Caixa necessário*          ...        ...        ...

 Logística                                     [recolher]
 Destinos até 30 min        ...        ...        ...
 Destinos até 60 min        ...        ...        ...
 Destinos até 90 min        ...        ...        ...
 Bate-voltas / Paris        ...        ...        ...

 Qualidade da evidência                         [expandir]
 Preferências / destinos                         [expandir]
 Trade-offs com escopo explícito
 Detalhes e fontes existentes
```
* Somente se disponíveis de forma canônica e comparável. Se não forem, apresentar a métrica realmente produzida com seu escopo, ou omitir a linha com justificativa. Não calcular nova reserva/caixa apenas para completar o esboço.

## 4. Matriz e semântica (B2)
Criar apresentação pura/adaptador mínimo quando necessário. Reutilizar projeções e evitar recalcular. Um mapeamento de indicadores deve documentar ID, fonte, unidade, escopo, direção de preferência, condição de comparabilidade e status de ausência. Métricas candidatas:
- Financeiro: moradia provisionada, encargos, caução reembolsável (não despesa), transporte e custo conjunto quando o produtor atual os disponibilizar; reserva recomendada e caixa somente se comparáveis. Diferenciar total observado de hipótese, valor confirmado de provisão, mensal de estadia, faixa de mercado de amostra descritiva. Mostrar duração, ocupação, moeda/FX e abrangência. Respeitar FIN15B: nenhuma nova adoção; não usar preços mínimos observados como substituto do ledger.
- Logística: distribuição acumulada até 30/60/90/120/180 minutos conforme escopo e semântica existentes; mesmo universo e denominador. Preservar ida/retorno, mínimo/amostra/opção, integralidade, pernoite, Paris, tempo local, cobertura e pendências. Não inferir volta nem transformar ausência de amostra em ausência de serviço. Bate-volta somente na definição já suportada. Não alterar highlights_html nem seleção editorial além do necessário à composição visual; preservar UX138B.
- Qualidade: quantidade efetiva de evidências e cobertura, amostra central versus referências contextuais; mostrar limitações. Não colorir maior número de anúncios como melhor confiabilidade por si só.
- Experiência/preferências: destinos selecionados, prioridades, características já documentadas. Não criar notas subjetivas, categorias fictícias ou ratings de natureza/gastronomia sem modelo existente. Se não houver métrica útil, manter apenas contexto/links existentes.

### Regra de destaque
Realçar com fundo discreto e texto/ícone "Menor custo" ou "Mais destinos" **somente quando o critério é direcional, a comparação é quantitativamente válida e o universo é equivalente**. Usar a decisão de comparabilidade do modelo existente, não inferir só porque valores são numéricos. Empate explícito e sem desempate artificial; aplicar o mesmo tratamento a empates verdadeiramente comparáveis. Para números arredondados, comparar valores originais e não criar diferença visual enganosa. Dados ausentes, locais, parciais incompatíveis, denominadores distintos, amostras conflitantes e modalidades distintas: neutro, motivo acessível. Não esconder célula nem tratá-la como zero. Se comparação total não é válida, não destacar vencedor global da linha entre todas as cidades. Não alterar ordenação da seleção. Destaque de base atual é identidade, não mérito.

### P2 — Comparabilidade e cobertura: contraexemplos obrigatórios
A mera quantidade de evidências não mede a qualidade da cidade. A condição de comparação é por critério, em relação ao mesmo universo/escopo, e deve respeitar a semântica e a decisão do produtor existente. Se o produtor não comprovar equivalência, não destacar vantagem nem gerar delta. Não ampliar o modelo para forçar destaques neste PR.

| Caso de teste | Comportamento esperado |
|---|---|
| Cobertura documental desigual, inclusive denominadores iguais mas destinos documentados diferentes | Exibir cobertura e pendências com neutralidade; não destacar total bruto de destinos/tempos. Se existir comparação válida em subconjunto comum já produzido, identificar explicitamente subconjunto e denominador, sem estender conclusão ao conjunto completo. |
| Custos com composição distinta (aluguel versus aluguel + taxas/contas, ou cenários com cobertura desigual) | Preservar valor e composição; sem menor custo ou diferença líquida entre escopos incompatíveis. |
| Mensal anunciado versus total da estadia, durações/ocupações distintas | Unidade e janela explícitas; não converter/extrapolar no renderizador, não destacar. |
| Retorno não pesquisado ou semânticas ida/retorno incompatíveis | Manter ida quando válida com rótulo próprio; não inferir retorno, duração integral ou bate-volta; não premiar falta de dados. |
| Caução desconhecida versus zero documentado ou valor conhecido | Mostrar desconhecido como pendência, zero apenas com evidência; não comparar caixa integral nem realçar menor caução quando incomparável. |
| Destino imperdível com informação pendente, acesso local ou conflito | Aviso material visível no resumo/critério afetado, sem tratar como zero, rota impossível ou cobertura completa; não sugerir vencedora geral. |
| Mais anúncios/amostras por esforço de pesquisa, aliases ou categorias do mesmo imóvel | Não atribuir mérito à contagem; mostrar identidades e qualidade conforme dados existentes. |

Testar cada contraexemplo com fixtures determinísticas, incluindo 3+ cidades e pelo menos uma célula incompatível, inversão da ordem de seleção, empates reais e controles positivos equivalentes. Verificar tanto matriz quanto cards, rótulos, realces e textos de trade-off: ausência de cor não basta se o texto ainda proclama vantagem. Testar que valores e ressalvas permanecem visíveis e acessíveis, sem mutação de modelos ou escolhas. Em caso de cobertura parcial, comparações explicitamente válidas podem continuar aparecendo no escopo limitado que as sustenta, sem transformar pendência em desvantagem comercial.

## 5. Design e responsividade (B3)
Reutilizar identidade do app: fundo neutro, superfícies com contraste/bordas discretas, cabeçalho azul-petróleo, cor de realce suave (teal/verde para vantagem comprovada), âmbar discreto para pendência; tokens existentes e equivalentes dark mode. Tipografia hierárquica, valores alinhados e rótulos curtos com unidades. Não introduzir gradientes, excesso de badges, imagens novas, grandes cards vazios ou novos estilos globais.
- Desktop/ultrawide: cabeçalhos e células no mesmo eixo, evitar dispersão; largura útil da área com sidebar real, não apenas viewport. Até o máximo de cidades suportado pelos controles existentes.
- Notebook: preservar legibilidade e densidade. Se precisar de rolagem horizontal da matriz, manter contexto de critérios/cidades visível, com alternativa acessível e controles fora da rolagem; não gerar overflow da página.
- Mobile: layout nativo responsivo que preserve comparação por critério (por exemplo blocos com cidades rotuladas na mesma ordem). Não empilhar matrizes inteiras por cidade de forma a tornar comparação impossível. Evitar miniaturizar texto; não esconder dados ou ações. Definir e testar estratégia de 2 a 5 cidades quando suportadas. Não impor sticky se wrappers do Streamlit inviabilizarem; justificar alternativa.
- Acessibilidade: contraste adequado claro/escuro, nomes de controles, navegação teclado, foco visível, cabeçalhos e relações linha/coluna semanticamente acessíveis. Não depender apenas de cor ou tooltip.
- CSS escopado a containers com keys estáveis, sem seletor global, sem novo framework, JS de medição/equalização ou componente customizado invasivo. Preferir widgets nativos para expansão, filtros, seleção e ações. HTML read-only escapado se realmente necessário; não criar botões HTML sem callback nativo. Reutilizar helpers e tokens sem mudar defaults dos consumidores. Testar tema/viewport reais. Escolher solução menor após inspeção do DOM.

## 6. Consulta de candidatas BASE04B
A pesquisa das cidades menores mantém sua seção opt-in e significado documental. Pode alinhar visualmente cabeçalhos, linhas e agrupamentos à comparação principal se houver ganho claro, sem incorporar candidatas aos cards oficiais, ranking, orçamento ou elegibilidade. Manter amostra de data, A/B, tipos de evidência, flags de conexão, cobertura, lista de moradia e acesso às fontes. Não converter amostra incompleta em comparável oficial. Se essa seção precisar de refatoração relevante, propor PR posterior em vez de expandir UX152.

## 7. Validação e critérios de aceite (B4)
- Capturas antes/depois realmente comparáveis com mesma fixture pública, seleção, ordem, datas, moeda/FX, tema, viewport, sidebar e versão de harness; documentar SHA do código e fixture. Reusar global QA quando viável; separar baseline de critérios novos, sem falsificar versão ou alterar código produtivo por overlay.
- Cenários: 2/3 e máximo de cidades atualmente permitido; seleção oficial e hipotética; cidades com métricas empatadas, ausentes, incompletas e incompatíveis; escopo vazio/denso, filtros, destinos locais, ida sem retorno, Paris, limites de tempo; consulta opt-in de candidata; expandir/recolher, trocar seleção e voltar à comparação. Estados e ordem permanecem. Capturar desktop 1440x900, notebook 1280x800, ultrawide 3440x1440 e mobile 390x844, temas claro/escuro em cenários representativos, com inspeção real das imagens em resolução adequada.
- Testar adaptador/markup por identidade de critério, base, unidade, valor e comparabilidade; destaque válido, empate, desconhecido, diferentes denominadores, moedas/escopos e zero legítimo. Confirmar ausência de alterações nos produtores e valores. AppTest/Playwright para interação, acessibilidade, geometria real, fontes e teclado, sem sobreposição, clipping, overflow de página, quebra de associação ou regressão das ações. Não depender apenas de screenshots ou contagens de classes.
- Paridade: mesmas projeções, ranking e seleção; comparar snapshots/logística/financeiro com main e fixtures FIN08/FIN13 quando afetadas; conservar ledger por rubrica, reserva, caixa, caução, fontes e estados manuais/adotados. Sem alteração de plano persistido ou leitura privada implícita. Não repetir consulta custosa no rerun apenas para alimentar novo card; medir tempo de renderização em fixture representativa antes/depois.
- Smoke nas telas adjacentes Explorar/catálogo/sugestões, Planejar e Orçamento, claro/escuro; navegação e handoffs preservados. Revisar possíveis conflitos UX150/151.
- CI completa no HEAD final, revisão formal, correções, inspeção visual e relatório com evidências, desvios justificados e riscos restantes. Não relaxar testes para passar. Não declarar aceite só pela CI verde.
- Aceite qualitativo: ao abrir a comparação, fica evidente quais cidades estão sendo comparadas, por quais critérios, e como interpretar vantagens e limitações; menor redundância e melhor hierarquia, sem perda de informação. Comparar a altura até primeira informação útil e densidade antes/depois, sem meta numérica arbitrária.

## 8. Sequência e entregáveis
A — Diagnóstico e baseline, mapa de produtores/consumidores, esboço refinado e decisões críticas.
B1 — Cabeçalho e cards compactos, fundação visual isolada, integrados primeiro ao fluxo UX87/UX113; preservar navegação por assunto e slot UX114.
B2 — Reorganização das matrizes existentes por categoria e destaques semanticamente corretos, integração com trade-offs existentes; executar contraexemplos P2 antes de aceitar.
B3 — Detalhamento progressivo, responsividade, acessibilidade e, se justificado, alinhamento visual mínimo da pesquisa opt-in.
B4 — Testes de paridade e interação, QA visual comparável, performance, revisão formal e CI. Commitar incrementalmente e documentar o resultado em docs/qa/implementation/UX152.md ou convenção existente.

## 9. Autonomia crítica
A IA implementadora deve questionar nossas sugestões, observar o app real e optar por soluções mais simples se justificadas. O benchmark é inspiração, não obrigação de copiar pixels. Evitar novos componentes se os atuais resolvem; omitir métricas que não tenham base, não inventá-las. Se o diagnóstico apontar que a comparação atual já resolve alguma parte, manter a parte satisfatória. Registrar divergências e por quê. Mudanças relevantes de comportamento, dados, arquitetura, navegação, critérios ou escopo exigem aprovação separada. **Sem merge automático.**

Proposta baseada em inspeção estática dos arquivos citados e nos esboços discutidos com o mantenedor. Não houve execução do app ou QA nesta abertura; isso integra A. Nenhuma implementação funcional neste commit.
