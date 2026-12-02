# DATA45B — Evidence Index & Research Intelligence

Atue como Staff Software Engineer, especialista em arquitetura Python, engenharia de dados, planejamento logístico e qualidade de evidências.

Analise e implemente o DATA45B no repositório https://github.com/clevertondecker/europe-trip, utilizando como referência a main no commit `328bec1f24f1b727692875c07f71d8195fb98c85` ou posterior.

Antes de implementar, examine o código atual, os contratos existentes, os testes e as decisões arquiteturais dos DATA39A, DATA40A, DATA43D, DATA44A, DATA44B e DATA44C.

O objetivo é reduzir o esforço necessário para pesquisar novos trajetos, transformando as evidências já coletadas em um índice reutilizável capaz de direcionar futuras pesquisas.

Não crie abstrações especulativas, motores paralelos, frameworks internos, duplicações de contratos ou funcionalidades sem consumidor real.

**Estado deste PR:** proposta de implementação em draft para revisão do escopo. Não iniciar a implementação antes de autorização do usuário. Os comandos abaixo são interfaces propostas, não funcionalidades já entregues.

## 1. Contexto e baseline

Após o merge do DATA44C, o projeto possui:

- 300/374 pares prioritários utilizáveis (80,21%).
- 891/2006 pares globais utilizáveis (44,42%).
- 74 lacunas prioritárias: 56 unknown, 9 disputed, 8 inconclusive, 1 partial.
- 255 referências no catálogo REC06.
- 26 identidades de estações ferroviárias revisadas.
- 67 capturas ferroviárias e 34 composições ferroviárias.
- 98 utilizações de capturas nas composições.
- 65 capturas distintas efetivamente utilizadas.
- 19 capturas utilizadas em mais de uma composição.
- 33 reutilizações adicionais de capturas.

Esses números são referências iniciais, não constantes de negócio. Recalcule todos os indicadores a partir da versão atual do repositório.

Não inferir lacunas pela simples ausência de registros no REC06. O DATA44B demonstrou que um par ausente do catálogo pode já possuir uma referência utilizável selecionada pelo motor.

## 2. Arquitetura existente a preservar

Analise especialmente:

- `rec06_composed_rail.py`
- `rec06_base_research_model.py`
- `data/rec06_composed_rail_evidence_2026_12.json`
- `data/rec06_reviewed_annual_rail_2026_12.json`
- `data/rec06_base_research_2026_11.json`
- `tools/audit_data40a_catalog.py`
- `tools/audit_rec11_evidence.py`
- `tools/route_research_evidence_model.py`
- `tools/audit_transitous_quality.py`
- `evidence_validation.py`
- `rec10_recommendation_policy.py`
- `rec11_evidence_model.py`
- Testes DATA43D, DATA44A, DATA44B e DATA44C.

Reutilize `load_rec06()`, `validate_composed_rail()`, os validadores existentes de capturas ferroviárias, as identidades de estações revisadas, `measure(include_diagnostics=True)`, `priority_gap_inventory()` e os utilitários existentes de data, horário, identidade e proveniência, quando semanticamente compatíveis.

Examine `journey_identity()`, `observation_id()` e `validate_observations()` em `tools/route_research_evidence_model.py` antes de definir novas chaves de equivalência. Esses contratos foram concebidos para observações de trajetos. Não force capturas ferroviárias a esse schema mediante adaptação artificial ou preenchimento de campos inexistentes. Caso uma identidade específica de captura seja necessária, implemente somente a função mínima correspondente e documente a diferença semântica.

Não replique validadores existentes. Se for necessário expor uma função privada de validação ou carregamento, faça uma pequena extração ou crie uma interface pública restrita, compartilhada pelo consumidor original e pelo novo índice. Preserve integralmente o comportamento fail-closed atual.

## 3. Arquitetura proposta

Implemente inicialmente uma solução pequena e de leitura:

1. Um módulo de indexação e análise de evidências.
2. Um CLI de auditoria.
3. Testes unitários e de integração.
4. Documentação da implementação e relatório de resultados.

Sugestão inicial de arquivos:

- `tools/evidence_index.py`
- `tools/audit_evidence_index.py`
- `tests/test_evidence_index.py`
- `docs/audits/DATA45B_EVIDENCE_INDEX.md`

A estrutura final deve seguir as convenções existentes no projeto. Não criar módulos adicionais apenas para separar funções pequenas.

Utilize estruturas nativas do Python, como dict, tuple, set, defaultdict e Counter.

Não introduzir banco de dados, ORM, NetworkX, Pandas, framework de indexação, serviço HTTP, repositórios abstratos, factories genéricas, sistema de plugins, filas distribuídas, dependências externas ou infraestrutura permanente de coleta.

O índice deve ser construído em memória, sob demanda, a partir das fontes existentes. Não persistir uma segunda cópia do catálogo.

## 4. Evidence Index — índice reutilizável

Indexar inicialmente as capturas ferroviárias revisadas do contrato REC06 composto.

Preservar para cada observação:

- ID da captura, data de serviço e data da observação.
- Identidade da estação de origem, identidade da estação de destino, identidade do serviço e direção.
- Horário de partida, horário de chegada e duração publicada.
- URL da fonte, localizador documental, natureza e relação da fonte e método de acesso.
- Composições que referenciam a captura.
- Ressalvas documentais e operacionais existentes.

Preservar o operador quando explicitamente identificado pela evidência. Não inferir operador apenas pelo número ou prefixo do serviço.

Criar mecanismos simples de consulta por ID, estação de origem, estação de destino, data, serviço, direção, fonte e utilização nas composições.

Evitar criar índices separados para todos os campos se uma filtragem simples sobre o conjunto atual for suficiente.

O índice deve:

- Incluir capturas utilizadas e não utilizadas.
- Detectar IDs duplicados e referências órfãs.
- Verificar consistência das identidades de estação.
- Preservar a distinção entre fontes abertas, indexadas e tabelas anuais.
- Utilizar o contrato de validação existente.
- Não modificar os objetos originais.
- Produzir resultados determinísticos.

Não considerar qualquer observação histórica automaticamente válida para outra data.

### Delimitação das fontes

O índice de trechos reutilizáveis deve começar pelas capturas ferroviárias efetivamente validadas. Referências secundárias, resumos de rotas, resultados Transitous e evidências multimodais podem ser apresentados como contexto ou inventário separado, caso sejam necessários para explicar uma lacuna.

Não convertê-los artificialmente em trechos ferroviários datados. Não implementar uma normalização universal de todas as fontes neste PR.

## 5. Equivalência e deduplicação semântica

Diferenciar três conceitos:

### Identidade documental

Identifica uma captura específica, com sua proveniência. O ID original permanece a referência canônica.

### Equivalência de serviço observado

Identifica observações que descrevem potencialmente o mesmo trecho de um serviço na mesma data.

Considerar data de serviço, estação de origem revisada, estação de destino revisada, direção, identificador completo do serviço, partida e chegada.

Não utilizar apenas o número numérico de um trem. Não remover nomes de operadores ou famílias de serviço de maneira que produza colisões.

### Equivalência de evidência

Diferentes capturas podem descrever o mesmo horário e serviço sem serem confirmações independentes.

Agrupar observações equivalentes mantendo IDs originais, URLs, métodos de acesso, localizadores e relação entre as fontes.

Não excluir registros originais, alterar IDs ou modificar as composições existentes. A deduplicação deve ocorrer exclusivamente na visão derivada do índice.

Capturas de trajetos sobrepostos não são automaticamente duplicatas. Por exemplo, Luxembourg–Mulhouse e Thionville–Mulhouse no mesmo serviço representam extremos distintos.

## 6. Detecção de conflitos documentais

Identificar possíveis divergências entre observações comparáveis:

- Mesmo serviço, data, estações e direção, mas horários diferentes.
- Mesma partida com chegada divergente.
- Duração incompatível com os horários.
- Identidades de estação conflitantes.
- Identidade de serviço ambígua.
- Referências de composição inconsistentes.
- Observações que não respeitam o calendário documentado.

Diferenciar erro estrutural, inconsistência interna, possível conflito documental, diferença legítima de escopo, observações equivalentes e evidência insuficiente para comparação.

Horários diferentes não devem ser automaticamente classificados como contradição comprovada quando a identidade do serviço não puder ser estabelecida de forma inequívoca. Não considerar datas distintas um conflito por si só.

Não utilizar URLs diferentes como prova de independência. Não escolher automaticamente uma evidência vencedora. Não promover, reconciliar, remover ou substituir dados do catálogo.

Produzir diagnósticos contendo as capturas envolvidas, campos divergentes e justificativa.

Capturas estruturalmente inválidas devem ser explicitamente sinalizadas e excluídas das oportunidades de reutilização. Conflitos materiais não resolvidos devem ser apresentados para revisão, sem serem tratados como conectividade documental inequívoca.

## 7. Conectividade documental

Construir uma representação simples e direcionada dos corredores ferroviários documentados.

Utilizar como vértices as identidades de estações revisadas, não apenas os nomes das cidades. Utilizar como conexões as capturas validadas.

Preservar direção, data, estações, IDs das capturas, serviços disponíveis e horários observados.

Não utilizar uma conexão no sentido inverso sem evidência explícita. Não criar conexões entre estações distintas da mesma cidade.

Exemplos importantes:

- Belfort-Ville não é Belfort-Montbéliard TGV.
- Basel SBB não é Basel Bad Bf.
- Interlaken West não é Interlaken Ost.
- Reims central não é Champagne-Ardenne TGV.

Não transformar paradas intermediárias com papel `intermediate_clock_unspecified` em pontos de embarque ou desembarque comprovados. Não decompor automaticamente uma captura longa em novos serviços elegíveis.

As tabelas anuais devem respeitar as datas efetivamente revisadas pelo contrato atual. Não expandir o calendário para dias não validados.

### Limite de escopo

Neste PR, analisar conectividade documental e disponibilidade de trechos, não calcular itinerários completos.

Permitir identificar corredores diretos, interseções simples e possíveis conexões documentais por estações compartilhadas na mesma data.

Não implementar Dijkstra, A*, busca exaustiva de caminhos, otimização temporal ou outro algoritmo de roteamento.

Conectividade documental não implica uma viagem executável.

## 8. Análise das lacunas prioritárias

Reutilizar exclusivamente `measure(include_diagnostics=True)` e `priority_gap_inventory()`.

O inventário deve continuar representando as lacunas efetivas de REC10 e REC11.

Para cada lacuna, identificar evidências relevantes de origem e destino, estações intermediárias já documentadas, corredores potencialmente reaproveitáveis, trechos possivelmente faltantes, datas das observações disponíveis, diagnósticos existentes do REC11 e conflitos que exigem revisão.

Distinguir situações como:

- Sem evidências relevantes.
- Evidência disponível apenas na origem.
- Evidência disponível apenas no destino.
- Corredor direto documentado.
- Interseção documental entre trechos.
- Necessidade de investigar um trecho adicional.
- Evidências conflitantes.
- Identidade de estação não estabelecida.

Essas classificações são diagnósticos de pesquisa, não novos estados de qualificação REC10/REC11.

Não transformar lacunas parcialmente documentadas em pares utilizáveis.

Para as interseções documentais, considerar somente a mesma data e a mesma identidade de estação. Se não houver compatibilidade temporal analisada, deixar isso explícito.

Preservar todas as lacunas, inclusive destinos que não possuem identidade ferroviária revisada ou dependem de ônibus e última milha. Não inventar estações para atrações.

## 9. Research Opportunities — oportunidades de pesquisa

Esta é a funcionalidade de maior valor do DATA45B.

Utilizar o índice para identificar pesquisas direcionadas que possam beneficiar mais de um par atualmente não utilizável.

Exemplo conceitual: se já existem evidências de Strasbourg–Basel e Basel–Interlaken, investigar um novo corredor até Strasbourg pode permitir reaproveitar os trechos existentes em várias pesquisas. Não afirmar que uma nova ligação até Strasbourg necessariamente completará esses trajetos.

### Critérios

Gerar oportunidades apenas quando houver vínculo concreto com evidências existentes e lacunas reais.

Cada oportunidade deve informar:

- Corredor ou trecho a investigar e direção.
- Identidades de estações conhecidas.
- Lacunas potencialmente beneficiadas.
- Capturas que poderiam ser reaproveitadas.
- Datas disponíveis.
- Evidências ainda necessárias.
- Motivo da oportunidade e limitações da análise.

Começar com padrões simples:

- Uma origem conhecida com destinos ligados a uma estação intermediária documentada.
- Um destino conhecido com origens ligadas a uma estação intermediária documentada.
- Interseções de corredores existentes.
- Trechos que aparecem repetidamente como lacunas em diferentes pesquisas.

Evitar gerar o produto cartesiano de todas as estações como sugestões de pesquisa. Não sugerir ligações arbitrárias apenas porque duas estações existem no índice.

Quando não houver informação suficiente para fundamentar um corredor, apresentar a necessidade de investigação sem inventar uma conexão.

### Priorização

Ordenar oportunidades de pesquisa de forma determinística, considerando preferências explícitas de cidades-base e destinos, quantidade de lacunas distintas potencialmente beneficiadas, quantidade de evidências reaproveitáveis e necessidade de revisão documental.

Reutilizar as preferências do DATA44C. Mulhouse, Colmar, Freiburg e Belfort podem ser utilizadas como preferências explícitas na auditoria do projeto, sem codificar essas cidades no motor.

Não criar pontuação composta, pesos arbitrários ou ranking turístico.

Exibir as chaves exatas dos pares beneficiados. Não somar oportunidades sobrepostas como ganhos independentes. Diferenciar soma das ocorrências de oportunidades e quantidade de pares únicos potencialmente beneficiados.

Não declarar ganho de cobertura antes da admissão efetiva e da medição pelo motor.

## 10. Research Analytics — métricas de reutilização

Calcular dinamicamente:

### Inventário

- Total de capturas, capturas válidas e inválidas, utilizadas e não utilizadas.
- Estações distintas, serviços distintos por identidade contextual, datas disponíveis e corredores direcionais distintos.

### Reutilização

- Total de referências a capturas nas composições.
- Capturas distintas efetivamente utilizadas.
- Capturas utilizadas mais de uma vez.
- Reutilizações adicionais.
- Taxa de reutilização.
- Capturas e corredores mais reutilizados.

Reutilizações adicionais = total de referências a capturas menos capturas distintas utilizadas.

Taxa de reutilização = reutilizações adicionais divididas pelo total de referências.

Com a baseline conhecida: 98 referências, 65 capturas distintas utilizadas, 33 reutilizações adicionais, 33,67% de reutilização.

Recalcular a partir dos dados atuais. Não interpretar essa taxa como economia comprovada de tempo ou dinheiro.

### Qualidade documental

- Grupos de observações equivalentes.
- Possíveis conflitos e referências órfãs.
- Capturas por método de acesso e por data.
- Limitações documentais existentes.

### Oportunidades

- Total de lacunas efetivas.
- Lacunas com alguma evidência relacionada.
- Lacunas com interseção documental.
- Lacunas sem suporte ferroviário identificado.
- Oportunidades de pesquisa encontradas.
- Pares únicos potencialmente beneficiados.

Definir claramente o significado e o denominador de cada indicador. Não misturar contagens de capturas, serviços, corredores, oportunidades e pares.

## 11. CLI de consulta e auditoria

Criar um CLI simples, consistente com as ferramentas existentes.

Interface proposta:

```bash
python -m tools.audit_evidence_index --summary
python -m tools.audit_evidence_index --station ch:basel-sbb
python -m tools.audit_evidence_index --date 2026-12-03
python -m tools.audit_evidence_index --service "TER 96221"
python -m tools.audit_evidence_index --conflicts
python -m tools.audit_evidence_index --gaps
python -m tools.audit_evidence_index --opportunities
```

Permitir preferências explícitas:

```bash
python -m tools.audit_evidence_index \
  --opportunities \
  --prefer-base mulhouse \
  --prefer-base colmar \
  --prefer-base freiburg \
  --prefer-base belfort
```

Permitir exportação JSON mediante argumento `--output`.

Definir comportamento previsível para consultas sem resultados, identificadores inválidos e combinações de argumentos. Não utilizar correspondência aproximada para vincular estações ambíguas.

Os comandos de inventário e consulta simples não devem executar a medição completa do catálogo desnecessariamente. Calcular `measure()` apenas quando necessário para as análises de lacunas e oportunidades. Evitar executar `measure()` repetidamente dentro de loops.

Não criar outro CLI para cada funcionalidade. Nenhum comando deve executar HTTP, modificar o catálogo ou promover evidências.

## 12. Testes obrigatórios

### Testes unitários

Cobrir:

- Indexação de capturas e consultas por estação, serviço, data e direção.
- IDs duplicados e referências órfãs.
- Equivalências semânticas, preservação da proveniência e divergência de horários.
- Datas diferentes e serviços distintos com números semelhantes.
- Estações diferentes na mesma cidade e direção inversa sem evidência.
- Capturas não utilizadas, inválidas e calendários incompatíveis.
- Paradas intermediárias não qualificadas.
- Métricas com conjuntos vazios e ordenação determinística.
- Deduplicação de oportunidades sobrepostas.

Utilizar fixtures pequenas e específicas. Não copiar grandes arquivos de produção para fixtures. Não gerar testes redundantes para funções triviais.

### Testes de oportunidades

Validar cenários em que:

1. Um corredor existente beneficia múltiplas lacunas.
2. Duas oportunidades beneficiam o mesmo par.
3. Uma oportunidade possui evidências de datas diferentes.
4. A estação intermediária não é a mesma.
5. Um par já é utilizável pelo motor.
6. O destino não possui identidade ferroviária validada.
7. Existe conflito documental não resolvido.
8. Não existem evidências suficientes para sugerir um corredor.

Nenhum cenário deve ser contado automaticamente como ganho de cobertura.

### Testes de integração

Executar o índice sobre as evidências reais.

Verificar integridade das referências, consistência com o contrato REC06, contagens e denominadores, correspondência com as lacunas reais de REC10/REC11, preservação das evidências originais, ausência de mutação dos objetos recebidos, paridade dos resultados do catálogo antes e depois e ausência de novas admissões.

Evitar fixar números históricos de capturas ou lacunas como invariantes permanentes. Utilizar a baseline conhecida no relatório da rodada e testes de integração que derivem suas expectativas dos dados correspondentes.

Não multiplicar chamadas custosas ao motor para cada cenário de teste. Reutilizar fixtures de integração ou resultados calculados quando isso não comprometer o isolamento.

## 13. Preservação dos contratos produtivos

O DATA45B deve ser uma etapa de auditoria e planejamento de pesquisa.

Não alterar regras REC10, níveis REC11, critérios de qualificação, comparabilidade de mínimos, cálculos econômicos, precedência de referências, classificação das cidades-base, dados históricos, catálogo ativo, interface Streamlit, contratos Transitous ou políticas de acesso externo.

Não introduzir o índice no caminho de execução do aplicativo.

Pequenas extrações compartilhadas de carregamento ou validação são permitidas somente se eliminarem duplicação e preservarem integralmente o comportamento existente.

Não migrar os registros editoriais de estações e serviços para outro formato neste PR. Essa refatoração deve ser avaliada separadamente.

## 14. Controle de overengineering e qualidade

Antes de implementar cada componente, responder internamente:

1. Existe uma função equivalente no projeto?
2. Podemos reutilizar o contrato atual?
3. Essa abstração possui um consumidor real?
4. Uma estrutura de dados simples resolveria o problema?
5. Estamos duplicando uma fonte de verdade?
6. Estamos antecipando funcionalidades do DATA45C?
7. É possível reduzir o código mantendo a mesma segurança?

Preferir funções puras, parâmetros explícitos, estruturas pequenas, nomes claros, tipagem onde agregar valor, validações reutilizadas, erros acionáveis, ordenação determinística e testes de comportamento.

Evitar classes sem necessidade, herança, protocolos sem múltiplas implementações reais, configuração genérica, camadas de serviço artificiais, abstrações para provedores futuros, modelos de dados duplicados, comentários que apenas repetem o código, tratamento genérico de exceções que oculta falhas e grandes refatorações não relacionadas ao objetivo.

Não criar um novo contrato produtivo para armazenar o índice. A quantidade de código adicionada deve ser proporcional ao problema.

## 15. Critérios de aceite

O PR será considerado concluído quando:

1. Todas as capturas ferroviárias existentes forem inventariadas.
2. For possível consultar evidências por estação, data, serviço e direção.
3. Equivalências e possíveis conflitos forem identificados sem perda de proveniência.
4. Lacunas prioritárias forem obtidas a partir do motor existente.
5. Oportunidades de pesquisa forem geradas com justificativas e referências concretas.
6. Sobreposições entre oportunidades forem contabilizadas corretamente.
7. Métricas de reutilização forem calculadas dinamicamente.
8. O CLI estiver funcional e documentado.
9. Nenhum dado histórico tiver sido alterado.
10. Nenhuma nova admissão tiver sido realizada.
11. A cobertura e as recomendações permanecerem inalteradas.
12. Os testes unitários e de integração passarem.
13. Não houver duplicação relevante de contratos ou validadores.

Não estabelecer como critério de aceite uma quantidade mínima de oportunidades encontradas. Se os dados reais oferecerem poucas oportunidades, documentar esse resultado. Não fabricar oportunidades para demonstrar valor.

## 16. Relatório final obrigatório

Executar a ferramenta sobre o catálogo real e apresentar:

### Inventário atual

Capturas distintas, reutilizadas e não utilizadas; corredores e datas disponíveis; equivalências e conflitos encontrados.

### Oportunidades reais

Apresentar os corredores mais promissores para novas pesquisas, incluindo trecho a investigar, pares potencialmente beneficiados, evidências reaproveitáveis, data, limitações e motivo da priorização.

### Impacto na arquitetura

Apresentar arquivos criados e modificados, componentes reutilizados, eventuais extrações de funções existentes, decisões tomadas para evitar duplicações, limitações e dívida técnica remanescente.

### Validação

Apresentar cobertura antes e depois, quantidade de testes, resultado da CI, ausência de alterações nas recomendações e ausência de novas admissões.

A baseline esperada é 300/374 prioritários e 891/2006 globais, salvo alterações legítimas na main que devem ser registradas.

## 17. Fora do escopo

Reservar para etapas posteriores:

- Composição automática de itinerários, busca de caminhos completos e otimização de horários.
- Coleta automatizada via Transitous e validação externa de fontes.
- Cache persistente de consultas.
- Admissão automática e geração automática de alterações no catálogo.
- Banco de dados.
- Nova interface visual.

O DATA45C poderá consumir os resultados deste índice, mas o DATA45B não deve implementar antecipadamente suas responsabilidades.

## 18. Execução

Após aprovação do escopo:

1. Analisar a main atual.
2. Identificar oportunidades de reutilização de código.
3. Documentar a estratégia de implementação.
4. Continuar a implementação na branch e no PR DATA45B já criados, evitando PR duplicado.
5. Implementar o índice.
6. Implementar diagnósticos e oportunidades.
7. Implementar métricas e CLI.
8. Adicionar os testes necessários.
9. Executar a auditoria sobre os dados reais.
10. Realizar um review crítico do próprio PR.
11. Corrigir problemas encontrados.
12. Verificar a CI.
13. Apresentar os resultados e limitações.

Não realizar merge sem autorização explícita.

O objetivo não é adicionar mais infraestrutura de pesquisa.

O objetivo é tornar a pesquisa existente mais produtiva, permitindo identificar o que já sabemos, o que pode ser reaproveitado e quais novas pesquisas possuem maior potencial de beneficiar o planejamento da viagem.
