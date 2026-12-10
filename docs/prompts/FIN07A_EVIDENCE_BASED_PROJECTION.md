# FIN07A — Projeção financeira fundamentada no roteiro (revisão 2)

Atue como Staff Software Engineer, especialista em Python, Streamlit, planejamento financeiro, qualidade de evidências e arquitetura pragmática.

PR #429. Base conferida: main `7db52ec14fa9edb5a53710905fc9c7168eed1b03`; proposta anterior `3ed3071`. Antes de implementar, reconferir main e PRs concorrentes.

**Estado: proposta revisada, aguardando aprovação. Não iniciar código produtivo, pesquisa externa, mutação de dados privados ou merge sem autorização explícita.**

## 1. Objetivo e reaproveitamento

Gerar automaticamente a melhor estimativa que as evidências existentes permitem para o roteiro ativo, com possibilidade de personalização. Automatizar estimativa não significa automatizar decisão. Não perseguir um total predefinido. O caso observado Metz, 70 dias, 10 Itália/60 temporada, dois adultos, R$66.609,06 (Itália R$14.636,20; moradia R$10.936,94; passeios R$425,88) é uma captura privada não reproduzida, não meta de aceite.

Reutilizar FIN06A (auditoria já realizada), FIN06B/B1, FIN06C1/C2/C3, ITA03, FIN02, DATA47E, FIN03A/B, FIN04A, FIN05C/D, REC08, LOG01D, DATA26B1. Fazer somente inventário dirigido de entradas elegíveis e lacunas, não repetir FIN06A nem pesquisa externa. Preservar o histórico UX127.

## 2. Etapa A — contratos de origem, cobertura e composição (gate P1)

Achados confirmados na main: route_budget_model.py:308 infere adoção da existência de italy_override_brl; budget_composition_model.py:134–148 exige eligible/replacement_brl e rotula override como adoção; financial_dashboard_model.py:28–61 classifica em parte por rótulos; housing_finance_model.py:347–370 permite prorrateio. Corrigir essas semânticas no modo fundamentado sem quebrar os contratos legados.

Uma autoridade de cálculo: estender scenario_total(), compose_budget(), itinerary_cost_basis(), itinerary_cost_composition(), itinerary_projection_inputs(), current_itinerary_projection(), route_budget_projection() e produtores de passeios onde necessário. Resolução de evidências pura separada da aritmética; não duplicar cálculo, criar ledger paralelo ou sintetizar registros FIN06B. Projeção derivada, determinística, read-only, sem novos schemas de persistência. Evitar abstrações preventivas: adaptar os contratos reais e só introduzir campos necessários.

Separar eixos independentes:
- Origem da decisão: histórica, automática fundamentada, simulação manual, explicitamente adotada. Cotação específica é natureza da evidência e pode ou não estar adotada; não confundir os eixos.
- Natureza da evidência: preço publicado, hipótese editorial calculada, cotação específica, provisão ou ausência de evidência. Gratuidade documentada é diferente de ausência e de não aplicabilidade.
- Cobertura: completa para o escopo definido (não significa confirmação 2027), parcial, desconhecida ou não aplicável. Escopo por categoria/componente, janela, pessoas e itens; fonte, data, moeda, unidade, quantidade, FX, condições e motivo de escolha/fallback quando disponíveis.

Precedência por componente compatível: decisão explícita válida > evidência/hipótese automática compatível > provisão histórica de escopo compatível > desconhecido. Uma simulação explícita tem prioridade apenas no modo simulado. Cotação disponível mas não selecionada não sobrescreve adoção. Reutilizar resolve_adoptions() e resolve_fares(); incompatível permanece para revisão, remoção volta à projeção automática, atualização de fonte revalida conforme contrato existente. Preservar FX de adoções; converter novas referências uma vez. Não alterar adoções persistidas para preencher lacunas.

### 2.1 Representação parcial e reconciliação

Estender o ledger existente com identidade de categoria/componente, estado de origem/cobertura e escopo comparável. Linhas quantificadas somam ao subtotal considerado com arredondamento em centavos pelo mecanismo atual; despesas desconhecidas têm amount_brl nulo e motivo, nunca zero. Sem itens aplicáveis, distinguir não selecionado/não aplicável. Não acrescentar linhas de ajuste artificiais para esconder lacunas. Manter ajustes históricos identificados existentes sem reinterpretá-los como despesas.

Uma rubrica histórica agregada indivisível não pode coexistir no subtotal com parcelas sobrepostas. Exemplo Itália R$14.636 históricos; hospedagem R$9.000 + alimentação R$3.000; transporte/taxas/experiências desconhecidos. Projeção automática registra R$12.000 considerados + componentes nulos, histórico separado. Delta comparável nulo; sem alegação de R$2.636 de economia, sem margem/viabilidade positiva garantida. Não usar max(histórico,pesquisado), nem fabricar residual por diferença. Residual só quando origem, unidade e escopo independente estiverem identificados. Se nenhuma substituição defensável existir, manter provisão histórica explicitamente compatível; se incompatível, manter apenas como contexto e pendência no modo automático. A UI deve tornar visível perda de cobertura mesmo quando subtotal cai. Não inventar limite inferior garantido.

Usar os mesmos campos semânticos no dashboard e memória, com adaptador de compatibilidade para consumidores legados; agrupamento não depende de texto traduzido. Não usar score de confiança nem percentuais monetários sem denominador conhecido. Preços conhecidos de 2026 não são confirmação 2027.

## 3. Política concreta de seleção — definir antes de implementar

Perfil editorial inicial proposto: equilibrado, casal adulto, hospedagem exclusiva e banheiro privativo, sem luxo obrigatório; temporada com cozinha e condições de trabalho remoto a validar; transporte regular de adulto, sem descontos não comprovados. É hipótese declarada, não preferência privada. Preferências/decisões válidas prevalecem e controles atuais servem para revisão.

Filtrar incompatibilidades antes de ordenar. Preferir correspondência exata de escopo/janela/ocupação/serviço e condições, depois maior decomposição de custos obrigatórios e qualidade/atualidade documental (fonte primária e observação mais pertinente ao período, sem supor que a mais recente é sempre melhor). Deduplicar a mesma oferta/serviço e preservar precedências documentadas REC06/DATA47. Desempate por ID estável somente entre referências financeiramente equivalentes e com escopo/condições equivalentes. Se alternativas materialmente diferentes permanecerem sem critério defensável, exibir faixa observada de escopo comum ou alternativas, e manter componente não selecionado como pendência. Faixa observada não vira ponto médio, preço escolhido, previsão 2027 ou soma automática de mínimos/máximos incompatíveis. Não escolher menor preço, média/mediana indiscriminada nem aplicar score.

| Categoria | Política operacional |
|---|---|
| Itália | Cidade e noites efetivas, quarto exclusivo casal e banheiro, classe/perfil compatível, período e inclusões; aplicar perfil alimentar balanced existente, condicionado ao café incluído, se nenhum perfil explícito; não inferir café nem usar quarto de outra cidade. |
| Moradia | Unidade inteira para dois, base e janela, mínimo/máximo de permanência, forma de cobrança, taxas e utilidades; condições de trabalho remoto, internet e disponibilidade desconhecidas ficam explícitas. Referência mensal só quantifica aluguel quando número de mensalidades é justificável pela condição conhecida; prorrateio apenas quando permitido. |
| Alimentação | Cesta FIN06C1 de consumo comum, quantidades e dias; frequência de refeições fora a partir de escolha válida ou hipótese editorial inicial explícita (proposta: duas saídas/semana para o casal, sem preço central se não houver cardápio equivalente); não inferir substituição integral da cesta histórica. |
| Transporte | Trecho, sentido, modalidade, classe, adultos, janela e condições; serviço compatível com roteiro (não inferir horário 2027), tarifa regular ou condição comprovada; referência calendário pertinente precede ilustração genérica se escopo equivalente. Passe só quando aplicabilidade/quantidade justificadas. |
| Atrações | Experiência efetivamente selecionada, unidade pessoa/casal/barco e número de adultos, condição de acesso, preço publicado pertinente; alternativas mutuamente exclusivas não cumulativas. |
| Complementos | Necessidade demonstrada pelo roteiro, frequência e unidade; pernoite só quando previsto/necessário no plano compatível; opcional não selecionado não vira despesa obrigatória. |

Registrar regra e justificativa por escolha, e motivos de rejeição materiais. Não exigir escolha manual para casos unívocos; não forçar escolha automática arbitrária para casos ambíguos. Não utilizar exemplos fixos FIN06C3 como defaults. Validar na etapa A com fixtures de candidatos equivalentes, conflitantes e dados incompletos; refinamentos de critérios baseados nos campos realmente disponíveis devem ser documentados.

## 4. Etapa B — Itália (primeira integração produtiva)

Usar ITA03/FIN06C3/FIN03B: italy_budget_preview(), prepare_fin03b_inputs(), stay_reference(), ticket_sample(), researched_duration_examples() como fixture/contexto apenas. Obter distribuição efetiva das noites e visitas da etapa italiana ativa, não aplicar cenário editorial fixo Roma/Maiori. Se não há distribuição efetiva, não inventá-la. Calcular por cidade/noite, alimentação por dia, cafés incluídos, bilhetes e experiências selecionadas, taxas, transporte local/entre hospedagens e transição. Distinguir referência parcial de hipótese elegível: usar componentes fundamentados sem forçar eligible=true, replacement_brl adotável ou preencher remaining_allowance com zero. Preservar gate FIN03B.

O preview inclui bilhetes aeroportuários ilustrativos quando atribuição é desconhecida; antes de integrar, retirar do subtotal fundamentado itens com atribuição incerta e marcar pendência, evitando duplicidade com aéreo. Preservar atribuição explícita e evitar duplicar atrações já cobertas por tickets/complementos. Não extrapolar linearmente provisão histórica. Testar 10/12/15 dias, mudança de distribuição, alteração de visitas, taxas desconhecidas e decisões explícitas. Não avançar sem reconciliação e separação entre projeção e adoção.

## 5. Etapa C — Moradia, alimentação e rotina

Usar housing_finance_options() e housing_finance_hypothesis() quando compatíveis, sem promover oferta incompleta a contrato. Mensalidades inteiras ou proporcionais conforme condições; taxas, utilidades, caução e limpeza separadas. Não deduzir taxas históricas sem comprovar sobreposição; se houver potencial conflito sem atribuição, preservar como pendência não somada duas vezes. Exemplo Metz €990/mês x dois meses é apenas hipótese sob condição conhecida, não preço completo. Caução reembolsável fora das despesas, exposição de caixa adicional quando conhecida.

FIN06C1: cesta de 27 produtos €103,10/semana de consumo hipotético do casal; €111,83 compra inicial sem estoque, não cumulativa. Derivar dos dados, não hardcodear; distinguir REC08 €137,06 histórico. Cesta comum não local, sem refeições fora, álcool, higiene, entrega; respeitar dias de consumo e limitações. Só substituir componentes de escopo comprovadamente equivalente; se a cesta histórica não decompõe o restante, não somar ambas nem inventar residual. Perfil editorial acima ajustável via mecanismos existentes; cafés, lanches, higiene/limpeza e refeições de passeio conforme escopo identificado. Não duplicar alimentação da Itália/temporada/passeio. Urbano conforme meses civis ou modalidade aplicável, quantidade e adultos; opcionais como coworking/lavanderia somente quando pertinentes e quantificados. Aéreo, seguro, instalação: reusar FIN06C3, manter fallback compatível e lacunas quando sem cotação ou hipótese adequada. Reserva uma vez, sem novo percentual arbitrário.

## 6. Etapa D — Passeios

Usar planned_outing_costs(), package_cost(), FIN06C2, LOG01D, DATA26B1 e outing_cost_evidence.py. Resolver por destino, trecho e sentido independente; duas pessoas, modalidades, condições, atrações selecionadas e última milha/pernoites aplicáveis. Se resolve_fares() retorna escolha válida para apenas um sentido, preservar essa escolha e completar o outro com referência automática compatível no cálculo transitório, sem modificar choices persistidas nem chamar adoção. Ausência de referência de retorno não autoriza duplicar ida. Não usar tarifa condicional como universal.

Em agrupamentos, excluir bate-voltas independentes sobrepostos do subtotal fundamentado; mostrar referências independentes somente como contexto. Precificar apenas trechos compatíveis efetivamente definidos, manter restante pendente. Não construir roteador ou otimizador. Reconciliar cada destino ao agregado com arredondamento acumulado existente. Não restaurar provisão agregada de passeios por cima de itens sobrepostos.

## 7. Etapa E — Consumidores e validação

Visão financeira prioriza a projeção fundamentada: subtotal considerado, origem, cobertura e ações de revisão; destacar lacunas materiais sem concorrer com múltiplos totais mal rotulados. Acesso à referência histórica anterior com escopo explícito; diferença econômica somente em cobertura e escopo comparáveis. Se cobertura insuficiente, subtotal parcial, não custo final. Planejar, Visão e Memória reconciliam no mesmo modo e contexto. Simulações partem explicitamente da projeção escolhida, mantendo premissas compatíveis e sem mutar decisões. Cotações mantêm escopo de categoria. Não redesenhar telas; FIN07C tratará cenários, sensibilidade avançada e UX ampla.

## 8. Gates, testes e entregáveis

Um PR, commits independentes por etapa A–E. Gate após cada etapa: contratos e testes focados, reconciliação e ausência de regressão conhecida; não avançar com inconsistência financeira. Usar infraestrutura existente; não criar suíte paralela. Validação integral ao final (unitários, AppTest, CI, benchmark, Visual QA desktop/estreito quando disponível). Não afirmar execução ou aprovação sem resultado real.

Fixtures públicas/sintéticas: Metz 70 dias/10+60/59 noites, cinco destinos públicos; baseline FIN06A e antes/depois por rubrica sem assumir igualdade com captura privada. Testar:
- origens histórica, automática, manual, adotada, cotação e desconhecida; adoção válida, incompatível, removida, fonte atualizada; não mutação de TripPlan/archive/Drive, isolamento e round-trip;
- Itália 10/12/15, noites/cidades/visitas/café/taxas e atribuição aeroportuária; FIN06C3 cenário A €3119,80 como regressão do exemplo, não alvo da projeção;
- moradia integral/proporcional, taxas e utilidades, troca de base (Metz/Strasbourg/Mulhouse/Colmar e base sem dados), cesta parcial e frequência;
- ida/retorno, adoção unilateral + automática, gratuito documentado vs desconhecido, adicionar/remover atrações/destinos, grupo sem trechos compatíveis, pernoites e ausência/corrupção de catálogo;
- perda de cobertura ao adicionar despesa ou ampliar duração não vira economia; se Itália cresce e temporada diminui, deltas de ambas; somente meta 60/70k não altera custo (troca de cenário histórico é distinta);
- conversões EUR/CHF/BRL sem duplicidade, reserva única, caução separada, arredondamento, não sobreposição e reconciliação de linhas/destinos/totais; paridade dos consumidores, manutenção de contratos legados, regressões FIN02/03A/03B/04A/05/06, ITA03 e UX127.

Após autorização e implementação produzir docs/audits/FIN07A_EVIDENCE_BASED_PROJECTION.md: decisões e justificativas, resultado real dos gates e testes, fontes aproveitadas e contextualizadas, tabela categoria | referência anterior | projeção fundamentada | origem | cobertura/pendências, delta apenas comparável, limitação de dados privados/2027. Backlog FIN07B só lacunas materiais remanescentes priorizadas por impacto na decisão e esforço. Não coletar dados novos nesta etapa.

## 9. Decisões de revisão e limites

Adotar os ajustes P1 da revisão. Não criar enum/objeto gigante, score, motor, ledger, catálogo central, schema ou serviço genérico de seleção: eixos semânticos mínimos são suficientes. Não obrigar decompor a planilha inteira nem certificar cada preço histórico. Não exigir monotonicidade absoluta do subtotal: mudanças reais podem reduzir custos; exigir evidência/escopo comparável antes de interpretar redução como economia. Não converter todo catálogo em escolha automática: alternativas conflitantes continuam visíveis. Perfil equilibrado e frequência editorial acima são propostas revisáveis, não dados do usuário. Se os controles existentes não suportarem ajuste sem alteração persistida, manter hipótese derivada claramente identificada e documentar lacuna, sem criar persistência.

Manter PR draft. A aprovação deste plano deve preceder implementação produtiva; nenhum merge sem autorização.
