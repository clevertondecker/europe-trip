# DATA45B — Pesquisa direcionada por evidências (escopo revisado)

**Status:** escopo reduzido aprovado; implementação offline iniciada, CI pendente. Nenhuma coleta externa ou admissão.

## 1. Decisão do review

O produto é uma ferramenta pessoal para escolher a hospedagem e planejar a viagem. O objetivo é apontar próximas pesquisas de alto valor; um índice é apenas um detalhe de implementação. Não construir uma plataforma de pesquisa ferroviária, um segundo mecanismo de priorização ou um novo roteador.

A proposta original é desproporcional: a maior parte das capturas já está utilizada, poucos pares pendentes têm ambas as estações identificadas, e grande parte das lacunas requer última milha ou transporte multimodal. Reduzir DATA45B a uma extensão pequena, offline e consultiva da auditoria DATA40A/DATA44C; abandonar o índice independente como produto.

## 2. Prova de conceito executada em 02/12/2026

Baseline main `328bec1f24f1b727692875c07f71d8195fb98c85`, mesmo conteúdo produtivo do HEAD DATA44C `91261b9696ce1941ed3569e8dd68f9ecf20490f5`. Entradas: [CI validate](https://github.com/clevertondecker/europe-trip/actions/runs/46942849582/job/143682119778), linhas DATA44C_PRIORITY_GAPS e DATA44C_COVERAGE, e arquivos [capturas](../../data/rec06_composed_rail_evidence_2026_12.json) e [REC06](../../data/rec06_base_research_2026_11.json) da main. A prova foi um cruzamento temporário em memória dos JSON reais obtidos via GitHub com o inventário produzido pelo motor na CI; não foi nova execução local do Python nem validação externa de horários. Não foram alterados arquivos produtivos. Não presumir que as duas capturas não referenciadas tenham sido verificadas pelo teste das composições.

| Indicador | Medido |
|---|---:|
| Cobertura prioritária utilizável | 300/374 (80,21%) |
| Global utilizável | 891/2006 (44,42%) |
| Lacunas | 74 (56 unknown, 9 disputed, 8 inconclusive, 1 partial) |
| Estações / capturas / composições | 26 / 67 / 34 |
| Corredores direcionais distintos (sem distinguir data) | 30 |
| Capturas referenciadas / não referenciadas | 65 / 2 |
| Referências / capturas utilizadas mais de uma vez | 98 / 19 |
| Reutilizações adicionais | 33 (33,67% das referências) |
| Datas | 02/12/2026: 30 capturas; 03/12/2026: 37 |
| Duplicatas exatas por data, extremos, serviço completo e relógios | 0 |
| Grupos com relógios divergentes por data, extremos, serviço completo | 0 |

65/67 = 97,01% já referenciadas. As duas não referenciadas são str-ob-31608 e str-col-96213 (02/12). Zero duplicatas/conflitos no recorte não prova ausência de conflitos em outras fontes, entre datas ou serviços parcialmente sobrepostos. Não justifica um subsistema de deduplicação.

### Método reproduzível do experimento (sem implementação definitiva)

1. Usar a lista de gaps da CI, não a ausência de REC06. Mapeamento conservador de place_id para estação revisada: usar a central Reims para extremos, Champagne-Ardenne TGV somente como transferência; manter atrações sem identidade ferroviária.
2. Para cada gap, contar capturas com partida na estação de origem e chegada na estação de destino, separadamente. Não converter paradas intermediárias em embarque/desembarque. Interseções diretas: duas capturas com mesma data e estação intermediária, serviços completos distintos; espera = partida seguinte menos chegada anterior, >= MINIMUM_EDITORIAL_WAIT (15 min). Nenhuma garantia operacional.
3. Como sensibilidade, reutilizar somente capturas e subsequências contíguas de 2–3 pernas das 34 composições registradas, deduplicadas por sequência de IDs (147 blocos incluindo as 67 capturas). Testar uma única junção entre dois blocos, máximo quatro pernas, mesma data, identidade de estação e serviços distintos. Não buscar caminhos recursivamente. Considerar extremos explícitos; preservar escopo de estação, não inferir acesso urbano. Estes são diagnósticos, não validação/admissão de novas composições.
4. Investigar uma perna faltante apenas se uma extremidade do bloco conhecido coincidir com o extremo do gap e a outra perna tiver âncora direcional no corpus de capturas (mesmo corredor, talvez outra data/horário) ou em REC06 ferroviário não composto com nomes de estações exatos (49 referências de contexto, não convertidas em serviço direto). Excluir se existir captura da perna na mesma data que satisfaça a espera editorial e serviço distinto. Agrupar por direção e data; deduplicar pares, separar alternativas de melhoria de lacunas sem combinação conhecida. A perna faltante continua hipótese, não há como comprovar compatibilidade temporal dela antes da pesquisa.
5. Para última milha, cruzar apenas referências REC06 de origem até hub e do hub ao destino; contar contextos, não somar durações, não afirmar que a ligação é possível nem que a evidência é selecionada pelo motor. A análise não cobre todas as fontes históricas de transporte.

### Resultado: conectividade

- 57/74 gaps com pelo menos uma captura relevante de extremo (51 somente um extremo, 6 ambos). 17 sem suporte no recorte. Apenas 7/74 com ambas as identidades de estação revisadas; nenhuma captura direta para um gap.
- 3/74 com interseção de duas capturas na mesma data e estação; os 3 têm ao menos uma espera >=15 min. Uma alternativa Dijon–Obernai tem espera negativa de -73 min, descartada.
- Com blocos já registrados: 5/74 com combinação de até 4 pernas e espera editorial plausível, das quais 4 disputed. Melhor combinação observada por par (não mínimo publicado):

| Par | Data | Duração / junção | IDs em ordem |
|---|---|---|---|
| Angers–Freiburg (unknown) | 03/12 | 698 min / 366 min | data44b-ang-str; data44c-str-frei-9531 |
| Dijon–Interlaken (disputed) | 03/12 | 435 min / 87 min | data44c-dij-str-9898; data44b-str-bas-96221; data44b-ic61-627 |
| Dijon–Obernai (disputed) | 03/12 | 196 min / 29 min | data44c-dij-str-9898; data44c-str-ob-31620 |
| Thionville–Freiburg (disputed) | 03/12 | 765 min / 621 min | data44b-thi-str; data44c-str-frei-9531 |
| Reims–Obernai (disputed) | 03/12 | 219 min / 72 min | data44c-rei-tgv-39708; data44c-tgv-str-2407; data44b-str-ob |

As esperas de 366/621 min mostram por que compatibilidade aritmética não equivale a representatividade. O resultado ampliado exclui a necessidade de inventar um algoritmo de caminhos. Não resolver conflitos automaticamente, não confundir amostra com mínimo.

### Resultado: uma perna adicional ou alternativa melhor

7 grupos direção/data, 6 pares distintos; apenas 1 par (Baden-Baden–Interlaken) ainda sem combinação plausível na análise ampliada. Os outros cinco são oportunidades de revisão/melhoria, não novos pares recuperáveis automaticamente. Três grupos têm dois pares beneficiados, com sobreposição.

| Pesquisa (hipótese, não serviço comprovado) | Data | Pares |
|---|---|---|
| Strasbourg–Freiburg Hbf | 02/12 | Angers–Freiburg, Thionville–Freiburg |
| Belfort-Ville–Freiburg Hbf | 02/12 | Angers–Freiburg, Thionville–Freiburg |
| Dijon–Strasbourg | 03/12 | Dijon–Interlaken, Dijon–Obernai |
| Dijon–Strasbourg | 02/12 | Dijon–Obernai |
| Baden-Baden–Strasbourg | 03/12 | Baden-Baden–Interlaken |
| Baden-Baden–Lyon Part Dieu | 03/12 | Baden-Baden–Interlaken (detour; baixa prioridade) |
| Strasbourg–Obernai | 03/12 | Reims–Obernai |

Exemplos de restrições temporais: Strasbourg–Freiburg em 02/12, após 13:27 para Angers e após 09:12 para Thionville; A captura data44c-str-frei-9531 pertence a 03/12, não a 02/12. Baden-Baden–Strasbourg em 03/12, chegada até 09:36 permite testar TER 96215 09:51 e IC61 619 11:30 (data44b-str-bas-96215; data44b-ic61-619). Strasbourg–Obernai após 13:27 para a chegada do TGV de Reims às 13:12. Nenhuma perna adicional foi consultada. Nenhum desses grupos envolve uma lacuna das quatro bases preferidas. Não afirmar economia de tempo; máximo teórico de dois pares por pesquisa nesses grupos e nenhuma admissão comprovada.

### Resultado: estratégias multimodais

47/74 lacunas terminam em Haut-Koenigsbourg (21), Vianden (17) ou Riquewihr (9); as demais: Interlaken 13, Freiburg 6, Obernai 5, Belfort 3. Não tratar os três primeiros como destinos ferroviários. DATA44C: 13 referências secundárias integrais e 6 composições oficiais, sem comparabilidade de produtividade medida.

- Colmar–Riquewihr: referência oficial Fluo 816, 28 min, sem amostra datada, Colmar Gare SNCF–Riquewihr Poste. Cinco gaps com referência de origem a Colmar no REC06: Esch, Angers, Le Mans, Reims, Rennes. Esch chega a Colmar em escopo urbano indefinido; outros quatro têm datas distintas. É um grupo de pesquisa de calendário, extremos e conexões, não cinco ganhos.
- Colmar–Haut-Koenigsbourg: referência secundária integral 101 min, sem data, e oito gaps com referência de origem a Colmar: Esch, Angers, Le Mans, Reims, Rennes, Annecy, Trier, Saarbrücken. Sélestat–castelo tem referência oficial Fluo 500 de 30 min, mas nenhum prefixo REC06 origem–Sélestat para os 21 gaps neste recorte; validar calendário sazonal e pesquisar itinerários integrais, sem inventar conexão.
- Luxembourg–Vianden: referência secundária integral de 67 min, sem data; zero prefixos REC06 origem–Luxembourg para os 17 gaps nesta consulta. Pesquisar integralmente, ou usar roteador multimodal quando permitido; não declarar reutilização ainda.
- Namur/Esch–Basel já têm referências secundárias que chegam a Brausebad, não Basel SBB; não ligar automaticamente ao IC61.

### Valor para a viagem: cinco próximas pesquisas (ordem editorial sugerida)

Usar preferências já aceitas e preservar a fila de gaps existente; isto não é ranking algorítmico nem promessa de cobertura.

1. Belfort–Interlaken: gap inconclusive. REC06 contém resumo de 184 min/ média 242, origem Belfort central/TGV não resolvida e chegada West. Buscar opção integral de Belfort-Ville até estação definida, horários e retorno; consultar fonte oficial/roteador, antes de compor. Pode afetar decisão sobre Belfort.
2. Belfort–Vianden: gap unknown. Buscar opção multimodal integral, incluindo acesso ao ponto final e volta. Prioridade pela base, não pelo número de pares.
3. Fluo 816 Colmar–Riquewihr: verificar serviço, calendário de fim de semana, ida/volta, parada e horários; confirmar quatro prefixos ferroviários e um urbano na mesma data antes de reaproveitar. Benefício direto adicional: aprofundar referência já utilizável de Colmar, sem contar novo gap.
4. Acesso ao Haut-Koenigsbourg via Sélestat/Colmar: confirmar calendário sazonal e última milha, depois selecionar amostras integrais de bases preferidas. Oito contextos no REC06 via Colmar, zero prefixos Sélestat; não prometer oito ganhos. Comparar qualidade das referências Colmar 101 min, Belfort 218 min, Freiburg 199 min (escopos distintos, não mínimos comparáveis).
5. Baden-Baden–Strasbourg: controle limitado do reaproveitamento em 03/12, com chegada alvo até 09:36 conforme acima; revisar o conflito Baden-Baden–Interlaken e comparar com consulta integral. Se a base não for relevante para a decisão, adiar e usar o esforço em retorno/representatividade de Mulhouse, Colmar ou Freiburg.

Mulhouse, Colmar e Freiburg têm 11/11 utilizáveis; Belfort 9/11. Não perseguir apenas lacunas: retorno, horários de fim de semana, extremos e representatividade podem melhorar a escolha mesmo sem aumento de cobertura. A fila de gaps permanece íntegra; melhorias de qualidade em pares utilizáveis são uma lista editorial separada, não alteração da política.

## 3. Achados de arquitetura

- P1: proposta original trata índice como produto; apenas 7 gaps têm os dois extremos ferroviários vinculados. Resolver primeiro a pergunta de pesquisa, não construir APIs genéricas.
- P1: conectividade sem tempo gera falso potencial; mesmo tempo plausível pode gerar viagem desproporcional. Reportar esperas e duração de amostras existentes, nenhuma promoção automática.
- P1: `_validate_capture(capture, day, checked_at)` recebe o dia e a data de revisão DA LINHA REC06 em `validate_composed_rail()`. A chamada com datas da própria captura torna a comparação checked_at tautológica e não verifica o vínculo com a composição, estações ou revisão de contexto. `_validate_context()` também limita recheck.checked_at ao contexto externo; as tabelas anuais fixam reviewed_service_date e referências curadas. Não substituir isso por uma validação isolada superficial.
- P2: `load_rec06()` valida as linhas referenciadas e retorna cópia; `composed_rail_detail()` valida a composição e agrega proveniência. Reutilizar as capturas referenciadas por composições validadas. Capturas não referenciadas ficam em inventário, não em oportunidades elegíveis sem validação explícita de contexto. Se uma pequena extração de validador for indispensável, preservar contextos e testes negativos existentes; não usar a data atual como substituto para revisão.
- P2: `tools/route_research_evidence_model.py` já possui journey_identity, observation_id e validate_observations para outro contrato (trajetos); não forçar adaptação nem criar modelo universal. A prova encontrou zero equivalências exatas e zero divergências no recorte; adiar taxonomia e deduplicação sofisticadas. Basta detectar IDs duplicados/referências inválidas pelo contrato e agrupar IDs nas oportunidades.
- P2: `measure(include_diagnostics=True)` e `priority_gap_inventory()` já fornecem lacunas e prioridades explícitas. Não criar um segundo ranking, pesos ou score. Reutilizar a ordem original; agrupar pesquisas por corredor/data, informar pares distintos e sobreposição; mostrar quantidade de pares como metadado.
- P3: nenhum consumidor real de API geral de busca por serviço/fonte, banco/cache, dashboard ou dezenas de métricas. Não implementar.

## 4. Comparação de alternativas e decisão

| Alternativa | Valor demonstrado | Decisão |
|---|---|---|
| Índice independente completo | Baixo no corpus de 67 capturas; zero duplicatas no recorte | Descartar agora |
| Extensão leve da auditoria DATA40A | 5 combinações plausíveis, 7 hipóteses estreitas, 47 gaps de última milha | Manter reduzida, se aprovada |
| Pesquisa integral direta (oficial/segundária) | 13/19 admissões DATA44C secundárias; mais útil para Belfort e gaps sem estações | Priorizar quando valor decisório alto |
| Transitous | Descoberta em lote promissora, mas escala/acesso e confirmação pendentes | Usar somente nos limites permitidos, não bloqueia este PR |
| Composição ferroviária | Útil quando trecho conhecido é representativo e data/estação compatíveis | Manter abordagem atual, sem novo roteador |
| Pesquisa última milha/retorno | 47 gaps de destinos sem estação revisada; valor mesmo sem ganho de cobertura | Priorizar pesquisa editorial, não plataforma |

O experimento não mediu minutos por pesquisa ou admissões; não é possível afirmar que pesquisar uma perna é mais rápido que consultar o par integral. Em especial, o benefício de uma consulta para dois pares é apenas teórico e pode exigir mais validação que duas consultas diretas. Usar comparação de esforço real em uma rodada pequena, não benchmark de infraestrutura.

## 5. Prompt revisado para implementação (após aprovação)

Atue como Staff Software Engineer. Implemente somente uma extensão consultiva da auditoria existente que devolva próxima pesquisa fundamentada em evidências e lacunas reais. Não executar coleta externa ou alterar os dados. Antes de escrever código, confirme se o relatório é suficiente para orientar a próxima rodada; se não justificar manutenção de código, preserve apenas a prova e proponha pesquisa direta.

1. Reutilizar `measure(include_diagnostics=True)` e `priority_gap_inventory()` (uma medição por execução). Preservar preferências explícitas e diagnóstico REC11. Não alterar output default ou consumidores antigos.
2. Carregar `load_rec06()` e evidências do contrato REC06 composto. Usar composição validada e contexto de revisão original; incluir não referenciadas apenas como inventário até validação adequada. Nenhuma duplicação de validadores. Estruturas nativas dict/set/Counter, sem persistência. Mapear estações por IDs revisados; não criar aliases implícitos, reversos, embarques intermediários ou expansão de calendário.
3. Identificar presença de extremos, interseções simples e compatibilidade temporal >= MINIMUM_EDITORIAL_WAIT; opcionalmente usar subsequências de composições existentes se o valor medido justificar. Limitar a uma junção, máximo quatro pernas, sem busca recursiva, novos itinerários ou admissão. Mostrar relógios, datas, IDs, espera e limitações. Separar conflito prévio do gap de referência candidata.
4. Identificar hipótese de uma perna adicional somente com âncora direcional concreta, janela editorial e pares reais. Separar melhoria de referência existente, combinações já disponíveis e falta de informação. Deduplicar pares e sobreposições. Não inventar serviços ou inferir que uma perna existe.
5. Incluir alternativas de pesquisa integral, multimodal/última milha ou adiar, com motivação baseada nos diagnósticos existentes. Contextos REC06 de prefixo/última milha podem aparecer separados sem normalização universal, sem soma de mínimos ou garantia. Prioridades do usuário em cima da fila existente, não novo ranking. Relatar qualidade/retorno de referências de bases preferidas separadamente quando pertinente, sem novo score.
6. Expor apenas uma opção do CLI existente (por exemplo `python -m tools.audit_data40a_catalog --research-opportunities`), com JSON acionável. Preferir funções pequenas no próprio módulo; no máximo um helper coeso se necessário por legibilidade ou testes. Não criar EvidenceIndex class, CLI geral independente, API de consulta, modelos, banco, dependências, cache ou novo workflow.
7. Testes focados: datas distintas, horários invertidos, espera abaixo de 15, estações homônimas/distintas, identidade central/periférica, captura não referenciada, conflito não promovido, direção e escopo, duplicação de pares, ausência de captura, lacunas reais e preferências preservadas. Fixtures pequenas e integração real sem repetir measure() por caso. Reutilizar testes existentes.
8. Executar auditoria real e comparar resultados com esta prova, explicando diferenças de escopo (ex.: não referenciadas excluídas, versão atual da main). Produzir uma fila pequena acionável com referências e limitações, não meta de quantidade. Medir esforço real somente se houver rodada comparativa autorizada.

### Aceite e limites

- Todas as lacunas reais continuam presentes; ordem de prioridades de DATA44C preservada; nenhuma lacuna inferida por ausência em REC06.
- Cada hipótese aponta IDs/datas/estação/âncora e condição temporal, ou explicita informação faltante. Nenhum trecho sem suporte é declarado válido.
- Não contar duas oportunidades do mesmo par como ganhos distintos. Distinguir conectividade, plausibilidade, pesquisa adicional e itinerário validado.
- Não alterar dados, catálogo, REC06/10/11, aplicação, comparabilidade, qualificação ou regras de recomendação. Cobertura esperada 300/374 e 891/2006 na mesma baseline; nenhuma nova admissão.
- Testes e CI verdes; paridade de projeções. Sem infraestrutura adicional ou função sem consumidor concreto.
- Relatório com decisão das cinco próximas pesquisas, evidências, esforço esperado qualitativo e limites; nenhuma economia de tempo inventada.
- Preservar o PR #325 em draft durante validação. Não mergear sem autorização explícita.

Postergar DATA45C (composição automática), taxonomia de conflitos, cache, migração de registros editoriais e coleta em escala até necessidade demonstrada. O próximo passo após aprovação é uma implementação mínima, ou uma rodada direta se o relatório já responder à decisão.

## 6. Implementação inicial

Um helper consultivo (`tools/research_opportunities.py`) e uma opção no CLI existente, sem alteração em módulos produtivos. O helper utiliza `composed_rail_detail()`, não `_validate_capture()` isoladamente; somente capturas referenciadas entram nas oportunidades. Blocos são fatias contíguas de composições, máximo três pernas; uma junção de até quatro, mesma estação/data, serviços distintos, sem ciclo e espera editorial. Uma hipótese de trecho adicional exige âncora direcional e janela de relógio, não é um serviço comprovado. Contextos multimodais mostram as duas referências sem somar durações ou identificar estações por nomes aproximados. A fila mantém a ordem DATA44C; conflitos sugerem reconciliação, preferências são explícitas, sem score. A lista de revisão das referências das bases preferidas é contexto, não uma afirmação da referência selecionada pelo motor.

```bash
python -m tools.audit_data40a_catalog --research-opportunities --prefer-base mulhouse --prefer-base colmar --prefer-base freiburg --prefer-base belfort
```

Saída adicional: `data45b-research-opportunities.json`. Relatório padrão e contrato de measure() preservados. Teste de integração imprime DATA45B_RESEARCH, DATA45B_OPPORTUNITIES e DATA45B_LOCAL_CONTEXT. A prova de conceito histórica acima inclui as duas capturas não referenciadas; a implementação não as usa. Resultados definitivos dependem da CI; sem alegar economia de tempo ou ganho de cobertura.

### Review estático do primeiro incremento

Hipóteses que voltariam a uma estação já percorrida foram bloqueadas. Motivos das estratégias estão explícitos por gap; referências com crosscheck pendente não servem de contexto de reutilização. Na primeira versão, a revisão de bases preferidas era limitada aos destinos com lacunas; corrigido abaixo. Testes adicionais exercitam uma hipótese partilhada por dois pares, direção, data, relógio, ciclos e deduplicação. CI ainda pendente.

### Correções do review do HEAD 21b3289

- A seleção de referências multimodais não depende mais das preferências; todas as referências integrais secundárias pertinentes e tabelas oficiais são contexto, sem sugerir transferência válida. Preservar integralmente a linha REC06, inclusive notas, datas, amostra, duração e revisões.
- Resolver estações de origem e destino separadamente; não transportar um vínculo de origem para o papel de destino em cidades com múltiplas estações.
- Contextos multimodais explicitam coincidência textual e data explícita, mas nenhuma conexão verificada; não somar tempos nem inferir equivalência física. Excluir referências com confirmação pendente.
- `next_actions` contém até cinco ações distintas na ordem do inventário existente. Pares preferidos/disputados recebem pesquisa individual; uma ação compartilhada pode apontar vários pares como contexto, nunca como fechamento de lacunas. Agrupar só quando houver referência oficial de ônibus compartilhada ou hipótese ferroviária compartilhada sem combinação conhecida. Não criar score nem reordenar prioridades. As ações de qualidade ficam separadas, para não substituir a fila de lacunas.
- A revisão de qualidade utiliza todos os pares prioritários utilizáveis medidos das bases preferidas, inclusive destinos totalmente cobertos e sem linha REC06. O campo existing_rec06 é contexto, não necessariamente referência selecionada.
- CLI extraído para main(argv=None), com teste de saída padrão, opt-in e uma chamada de measure. Novos testes para datas e extremos multimodais, preservação da proveniência, independência das preferências, ausência de crosscheck, estações por papel e destinos cobertos. CI final pendente.

A CI do HEAD 21b3289 executou 1812 testes, 3 skips e uma falha na fixture de agrupamento: esperava um corredor, mas o algoritmo corretamente encontra também dois prefixos faltantes na outra data. A asserção agora exige os três grupos exatos, quatro ocorrências e somente dois pares distintos. Foi adicionada a seção nonrail_destination_references para preservar referências de destino mesmo sem prefixo (Luxembourg–Vianden, por exemplo), com teste de independência das preferências. A CI do novo HEAD ainda precisa confirmar as correções.
