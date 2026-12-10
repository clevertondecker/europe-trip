# FIN07A — Projeção financeira fundamentada no roteiro

Atue como Staff Software Engineer, especialista em Python, Streamlit, qualidade de dados, planejamento financeiro de viagens e arquitetura pragmática.

Repositório: https://github.com/clevertondecker/europe-trip

Base inicial: main em `7db52ec14fa9edb5a53710905fc9c7168eed1b03`. Antes de implementar, verificar a main e os PRs concorrentes e atualizar a branch sem incorporar alterações não aprovadas.

**Estado: proposta para revisão. Não implementar código produtivo, iniciar pesquisa externa, alterar dados privados ou realizar merge antes de aprovação explícita.**

## 1. Objetivo e problema

A visão financeira atual apresenta R$66.609,06 para o cenário observado (Metz, dois adultos, 70 dias, 10 Itália e 60 temporada). R$14.636,20 de Itália e R$10.936,94 de moradia são provisões; somente R$425,88 de passeios estão considerados. O total é parcial e não representa necessariamente o dinheiro necessário para a viagem.

A FIN06A já auditou fórmulas, paridade e lacunas. FIN06B/B1 integraram e persistiram adoções explícitas; FIN06C1/C2/C3 e ITA03 coletaram referências. A tarefa é aproveitar o que existe para produzir **uma projeção de planejamento fundamentada, automaticamente derivada do roteiro**, sem promover pesquisa a cotação, sem substituir silenciosamente decisões manuais, sem criar segundo motor e sem repetir auditoria geral.

Não perseguir R$70 mil, R$97 mil, nem qualquer valor esperado. A projeção pode subir ou descer quando evidências comparáveis justificarem. Meta financeira só entra depois do cálculo. Distinguir referência histórica, subtotal considerado atual, projeção fundamentada (ainda parcial quando necessário) e custo contratado.

## 2. Reaproveitamento obrigatório e diagnóstico dirigido

Ler os documentos versionados de FIN06A, FIN06B, FIN06B1, FIN06C1, FIN06C2, FIN06C3, ITA03 e DATA47E. Reusar FIN02, FIN03A/B, FIN04A, FIN05C/D, REC08, LOG01D e DATA26B1.

Inspecionar especificamente:
- `route_budget_model.py`: itinerary_cost_basis, itinerary_cost_composition, itinerary_projection_inputs, current_itinerary_projection, route_budget_projection.
- `unified_budget.py`: resolve_french_budget e scenario_total; `budget_composition_model.py`: compose_budget e simulation_origins.
- `official_budget_model.py`: referência histórica e planned_outing_costs; `financial_adoption_model.py` e archive: validação de escopo, decisões e persistência.
- `italy_housing_model.py`, `italy_honeymoon_model.py`, `housing_finance_model.py`, `rec08_economic_comparison_model.py`, `outing_cost_evidence.py`, LOG01D e catálogos existentes.
- `financial_dashboard_model.py`, consumidores de Planejar, Visão financeira, Memória de cálculo, Cotações e Simulações.

Fazer inventário pequeno, por categoria, de campos monetários elegíveis, condições, unidade, escopo e destino do dado: reutilizável diretamente, utilizável sob hipótese explícita, apenas contextual ou ausente. Documentar lacunas reais sem reexecutar FIN06A como auditoria integral. Verificar o comportamento vigente antes da alteração.

## 3. Contrato da projeção

Estender a composição canônica existente com resolução de evidências e premissas de planejamento; não criar uma calculadora concorrente. Preferir helpers puros e adaptadores pequenos que alimentem scenario_total/compose_budget e package_cost. A projeção fundamentada deve ser derivada, read-only, determinística, sem gravar automaticamente no TripPlan, archive ou Drive.

Precedência por componente e escopo:
1. Decisão explícita válida do usuário (inclusive cotação específica já selecionada); uma cotação não escolhida não sobrescreve escolha válida.
2. Referência de mercado elegível e compatível, ou hipótese derivada de evidências com regra de seleção transparente e perfil de planejamento identificado.
3. Provisão histórica compatível, claramente marcada como fallback, nunca como preço de mercado.
4. Desconhecido explícito quando nenhuma base válida existir. Gratuidade somente documentada.

Uma evidência de 2026 não confirma preço/disponibilidade em 2027. Selecionar apenas observações com identidade, unidade, moeda, período, ocupação, condições e escopo conhecidos o suficiente; referências sazonais não confirmadas podem alimentar hipótese identificada, não cotação. Não escolher automaticamente a tarifa mínima, nem calcular média de ofertas incompatíveis. Se não houver política defensável para a escolha, manter alternativas/pendência, não inventar valor central. Não inventar preferências privadas: definir perfil editorial inicial explícito, configurável pelos controles existentes quando possível.

Cada componente deve permitir rastrear valor, unidade, quantidade, moeda, FX, fonte e data (quando disponíveis), período, nível de evidência, premissas, motivo da seleção/fallback e lacunas. Separar preço publicado, hipótese editorial, cotação e adoção. Se fonte faltar ou estiver inválida, degradar de forma segura e visível.

Não substituir uma rubrica integral por uma parcela de escopo inferior sem indicar componentes faltantes. Não somar a provisão integral a referências que cobrem a mesma despesa. Não usar max(histórico, pesquisado) como regra. Se não for possível reconciliar o restante, apresentar subtotal conhecido/estimado e restante não quantificado (ou provisão residual explicitamente não sobreposta e fundamentada). Não chamar de limite inferior garantido. Sem cobertura completa, não afirmar custo final nem economia confirmada.

## 4. Implementação por categoria

### 4.1 Itália — prioridade
Derivar noites e cidades de hospedagem, visitas e experiências da etapa italiana ativa; usar ITA03/FIN06C3/FIN03B, incluindo prepare_fin03b_inputs e a composição já validada. Não aplicar o exemplo fixo Roma/Maiori de researched_duration_examples ao roteiro privado sem compatibilidade: os exemplos A–D são ilustrativos e parciais. Usar hospedagem por cidade/noite, alimentação por dia e café incluído, bilhetes por trecho/pessoa, transporte local, taxas, experiências selecionadas e complementos. Preservar alocação dos traslados entre aéreo/Itália; não duplicar ingresso, refeição ou transfer. Se faltarem dados para uma cidade/noite, sinalizar essa lacuna. Não multiplicar linearmente a provisão agregada por dias nem exigir adoção FIN03B completa para exibir projeção parcial. Não relaxar o gate de adoção explícita existente.

### 4.2 Moradia
Reusar FIN02/DATA47E/REC08/FIN06C1. Base atual, casal, unidade inteira e janela/noites, custos de mensalidades conforme condição de cobrança, encargos obrigatórios, contas, condições de trabalho remoto e disponibilidade como pendência quando não confirmada. Não assumir prorrateio contratual nem escolher menor anúncio. Caução separada. Exemplo Metz €990/mês por dois meses = €1980 antes de taxas, somente hipótese se compatível; não cotação.

### 4.3 Alimentação e rotina
Reusar cesta FIN06C1, referências REC08 e hábitos explicitamente selecionados. Separar dias da temporada e Itália, frequência de refeições fora e consumo doméstico, evitando dupla contagem de alimentação nos passeios. Cesta parcial não representa toda alimentação; não usar restaurante isolado como média da cidade. Incluir transporte urbano somente quando frequência/período/tarifa forem compatíveis, incluindo meses civis; despesas recorrentes opcionais só com quantidade e escopo explícitos. Sem evidência adequada, fallback identificado.

### 4.4 Passeios
Reusar package_cost, FIN06C2, LOG01D, DATA26B1, catálogos de atrações e complementos. Precificar apenas destinos/experiências selecionados na etapa correta, referências direcionais independentes, ida/retorno, transporte local/última milha, atrações e pernoites compatíveis. Respeitar agrupamento e evitar repetir bilhetes em viagens multicíades; se percurso não estiver qualificado, manter pendência. Não dobrar ida como retorno confirmado; preservar diferenças de tarifa/condições e escolhas explícitas. Mostrar subtotal de despesas consideradas e lacunas de cada destino; uma tarifa desconhecida não vira zero. Não restaurar a antiga provisão de passeios sobre itens sobrepostos.

### 4.5 Aéreo, seguro, instalação e reserva
Reusar FIN06C3 e escolhas existentes. Se não houver cotação multidestinos com datas, bagagens, casal e trechos compatíveis, manter provisão histórica e listar lacunas; não fabricar cotação. Não aplicar automaticamente referências opcionais de coworking, lavanderia etc. Reserva não é despesa contratada, permanece uma vez e explicitamente separada; caução reembolsável integra necessidade de caixa quando conhecida, não despesa. Não definir reserva como percentual arbitrário novo.

## 5. Integração e experiência mínima

Aproveitar a mesma projeção e mesmas premissas nos consumidores que representam a projeção fundamentada. Preservar a referência histórica oficial UX127, arquivo de adoções e comparação/alternativas. Identificar claramente os modos para não comparar ou reconciliar escopos diferentes. Na Visão financeira, tornar a projeção fundamentada a referência de planejamento em destaque, com subtotal parcial claramente identificado quando não houver cobertura; preservar acesso ao subtotal anterior e à planilha histórica. Expor origem e lacuna por categoria e reutilizar CTAs/editores atuais. Simulações devem partir da projeção selecionada explicitamente, sem alterar adoções; memória e detalhamento devem reconciliar com a projeção apresentada. Cotações continuam específicas de sua categoria, sem representar todas as despesas. Evitar redesign amplo: FIN07C cuidará de cenários, sensibilidade e UX refinada.

Não expor pontuação de confiança artificial, percentual monetário de cobertura sem denominador válido, nem precisão visual falsa. Centavos internos para reconciliação; valores de planejamento podem ser arredondados na síntese com detalhamento exato acessível. Não criar três cenários completos nesta entrega.

## 6. Testes e critérios de aceite

- Fixture sintética Metz, dois adultos, 70 dias, 10 Itália, 60 temporada/59 noites, cinco destinos públicos de teste. Reproduzir baseline FIN06A/estado atual com fontes versionadas, não afirmar igualdade com R$66.609,06 da planilha privada. Mostrar antes/depois por categoria, evidência, fórmula, pendência e delta; exemplos de FIN06C3 (€3119,80 no cenário fixo A a R$6,30) servem para regressão ilustrativa, não alvo de produção.
- Alterar distribuição Itália de 10 para 12 e 15 dias; trocar Roma/costa/noites e experiências; reprecificar somente componentes compatíveis e não reduzir custo por omissão silenciosa. Se aumentar Itália reduz temporada, demonstrar deltas de ambas.
- Trocar Metz por outras bases com evidência (Strasbourg/Mulhouse/Colmar) e uma com dados insuficientes; validar que diferenças decorrem dos dados, não de teto. Não inferir valores locais para bases sem fontes.
- Adicionar/remover destino, atração paga/gratuita, retorno ausente, pernoite e grupo; diferenciar zero documentado de desconhecido; reconciliar cada destino.
- Precedência das adoções, alteração de fonte/escopo, ausência/corrupção de catálogo, datas, conversão EUR/CHF/BRL sem dupla conversão, arredondamento, reserva única, caução, taxas e prevenção de duplicidade.
- Meta de R$60/70 mil alterada isoladamente não muda a projeção; distinguir troca de cenário histórico de mudança de meta. Sem mutação de decisões e round-trip do archive existente.
- Paridade entre consumidores sob mesmas premissas, fallback e referência histórica preservados; regressões FIN02/03A/03B/04A/05/06, ITA03 e UX127, AppTest e Visual QA desktop/viewport estreito quando disponível. CI integral e benchmark do projeto. Não enfraquecer testes ou declarar aprovação sem evidência real.
- Resultado verificável: para cada rubrica material, demonstrar se foi fundamentada, permaneceu provisória ou segue desconhecida, com motivo. É aceitável que o total permaneça parcial; não é aceitável ocultar lacunas para cumprir um valor.

## 7. Escopo negativo e entrega

Não pesquisar novos preços nesta task; gerar backlog FIN07B somente com lacunas materiais após medir a integração, ordenado por impacto e esforço. Não criar outro catálogo, calculadora, schema de persistência, planilha ou tela independente sem necessidade comprovada e aprovação. Não acessar dados privados para fixtures. Não realizar compras, adoções automáticas ou merge.

Entregar implementação incremental após aprovação do prompt; relatório `docs/audits/FIN07A_EVIDENCE_BASED_PROJECTION.md` com decisões, fontes reutilizadas, comparação reproduzível, critérios de elegibilidade, pendências para FIN07B, testes efetivamente executados e limitações. Se houver conflito de contrato ou necessidade de pesquisa nova, documentar e preservar estado anterior até decisão específica. Manter PR draft até review e autorização.
