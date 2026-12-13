# FIN09C — Flexibilização da duração da viagem

## Estado
Proposta para revisão, sem implementação funcional. Base: main após FIN09A (#451, squash 18a6af7). Ordem: FIN09A → FIN09C → FIN09B → FIN09D.

## Objetivo
Permitir planejar, comparar, simular, salvar e recuperar viagens de 45 a 75 dias, inclusive 15 dias Itália + 30–50 dias temporada europeia, preservando planos de 65–75 dias, escolhas e arquitetura. Não recalibrar preços nem impor orçamento de R$80 mil. As férias iniciais são um subconjunto da viagem; dias de instalação pertencem às férias francesas. A redução de duração total, com os demais campos mantidos, reduz exclusivamente o período remoto. Não tornar 15 dias de férias francesas regra universal: é a premissa do cenário principal (30 férias totais, 15 Itália), não uma nova restrição.

## A. Auditoria e contrato único
- Confirmado em trip_plan_model.validate_plan: 65–75 total, 8–15 Itália, 20–30 férias, 1–5 instalação, férias > Itália + instalação. Em calendar_model.calendar_plan: 50–100 total, 5–20 Itália, contrato genérico distinto. Em planning_workflow_model.compare_alternative: 65–75; em planning_context_ui._form_settings e formulário de alternativa: widgets 65–75. Em italy_housing_model.global_duration_rows e researched_global_examples: compatibilidade 65–75.
- Inventariar todas as demais ocorrências sem substituição cega: produção, testes, schemas, restore/archive, planejamento, comparação de bases, simuladores, cotações, calendário, recomendadores, persistência, visual QA, exportação. Classificar limites de domínio vs amostras históricas vs faixas de pesquisa vs limites genéricos de produtores. Registrar arquivo/linha e decisão.
- No domínio TripPlan, propor constantes simples 45/75 para total e reutilizá-las nos consumidores diretamente ligados ao TripPlan. Preservar Itália 8–15, férias 20–30, setup 1–5 e defaults de new_plan (70/10/25/4); assegurar tipos inteiros, total > férias, temporada >=30 e regras já existentes. Não restringir toda viagem a 15 Itália. Ajustar mínimo do calendário genérico a 45, preservar máximo 100 e faixa italiana genérica; não confundir escopos. Reutilizar validate_plan para compatibilidade quando possível; não criar novo serviço/DTO de duração nem migração de schema sem necessidade.
- Manter v1 legível; preservar plan_id, revision, campos desconhecidos tolerados e snapshots históricos. Testar restore, round-trip e novos planos. Não editar planos privados reais.

## B. UX e integridade das escolhas
- Configurar minha viagem e alternativa hipotética devem aceitar 45–75; exibir resumo derivado: total, Itália, temporada, férias iniciais, férias francesas (inclui instalação), dias remotos e janela de datas. Sem campos redundantes obrigatórios; usar componentes atuais.
- Preservar revisão e confirmação explícita por plan_id/revision; prévia imutável. Mudança de total não altera partida, Itália, distribuição de noites, férias, setup, base, estilo, preferências, passeios, atrações, adoções nem cenário financeiro sem ação explícita.
- planning_workflow_model.preview_settings hoje bloqueia assignments fora da nova janela, e planning_context_ui valida timing groups. Preservar a proteção: identificar datas/destinos incompatíveis na prévia, sem apagar, deslocar ou reatribuir automaticamente. Bloquear aplicação oficial até resolução explícita pelos fluxos existentes; alternativa hipotética pode sinalizar incompatibilidades e não se tornar aplicável. Visitas italianas com exact_date e snapshots de distribuição mantêm regras atuais. Verificar mudança de Itália em seus fluxos próprios, sem redesenhar editor.
- Usar mecanismos existentes de revisão de adoções, janela, escopo e cache. Evidências incompatíveis devem ficar pendentes/review, não reutilizadas silenciosamente ou apagadas. Comparação não adota nem persiste.

## C. Financeiro integrado
- Reutilizar rec08_economic_comparison_model.housing_window (checkout = partida + total - 1, checkin = partida + Itália), food_period_counts e produtores FIN09A, scenario_total (já aceita França 30–100), grounded_itinerary_projection, ledger e composição. Não criar cálculo paralelo.
- Consumo = dias de temporada; noites = dias - 1; noites italianas não mudam ao reduzir apenas temporada. Dias de férias, úteis e fins de semana derivados da data real. Não converter férias em dias remotos ao encurtar.
- Revisar comparações de duração em italy_housing_model sem alterar exemplos históricos documentais, adequar compatibilidade e não promover hipóteses parciais a orçamento completo. Auditar Simulações, Cotações, Orçamento, Planejar, memória, comparação de bases e handoffs. Manter passagens, seguro, turismo selecionado e margem/reserva conforme política atual; não ratear custos fixos cegamente, não presumir proporcionalidade de aluguel (contratos, mínimo de noites, meses cobrados) nem forçar redução monotônica de todo custo quando a evidência muda. Lacunas de cobertura permanecem explícitas.
- Reconciliar linhas, subtotal, caução fora de despesas, margem italiana derivada e câmbio. Manter prevalência manual e adotada e escopos de adoção; não mudar fontes ou preços da FIN09A.

## D. Matriz de validação
Fixture pública: partida 08/09/2027, 15 Itália (5 Roma, 8 Maiori, 1 Nápoles noites), 30 férias totais, 4 setup, EUR6,30/CHF7,10, mesmos destinos selecionados quando compatíveis.
| Total | Itália | Temporada | Noites temporada | Férias temporada | Remoto |
|---:|---:|---:|---:|---:|---:|
|45|15|30|29|15|15|
|50|15|35|34|15|20|
|55|15|40|39|15|25|
|60|15|45|44|15|30|
|65|15|50|49|15|35|
|70|15|55|54|15|40|
|75|15|60|59|15|45|

- Limites 44/76 inválidos para TripPlan; 45/75 válidos; tipos incorretos e férias/setup incompatíveis rejeitados; preservar defaults e casos 8/10/12/15 Itália existentes. Testar dias úteis/fins de semana por calendário, mudança de partida, último dia, checkout, mudança de mês e proposta italiana compatível.
- Testar encurtamento com visita datada dentro, fora e no limite; grupo de viagem; prévia sem mutação e bloqueio de aplicação sem resolução; visitas flexíveis não datadas e atrações preservadas; revisão obsoleta, identidade e restauração. Testar escopos/cache e adoção incompatível.
- Testar fluxo real: configurar e revisar → salvar/recuperar → comparar → Simulações → ledger e demais consumidores. Conferir paridade do mesmo plano, valores e parâmetros manuais (0/3/7 saídas e supermercado manual) após mudança de duração. Testes de UI desktop/mobile/ultrawide, sem redesign.
- Reexecutar FIN09A 65 dias, 25 e 30 férias, cinco bases (Sélestat, Colmar, Metz, Strasbourg, Mulhouse) com totais registrados no PR #451, preservando resultados quando entradas e fontes iguais. Executar novos 45/50/55/60/65 dias, apresentar por rubrica e diferenças de cobertura; não equiparar subtotal parcial a custo completo. Checar redução de consumo remoto e noites, fixos preservados, quantidade de passeios não descartada, reconciliação de ledger, caução e margens. A diferença de hospedagem deve ser explicada por janela/evidência, não imposta.
- Rodar suite integral, checks, Visual QA global/comparison e documentar resultados reais no HEAD final. Corrigir regressões de contrato; não afrouxar asserções para passar CI.

## E. Execução em um PR
1. Auditoria e matriz de limites/consumidores; caracterização antes da alteração.
2. Ajuste mínimo do domínio/calendário e propagação de limites; testes de domínio/restore.
3. Integração da configuração e alternativas, proteção de visitas/grupos e adoções; testes de UI.
4. Replays financeiros, paridade e regressões; revisão formal, correções e documentação de resultados.
5. CI final aprovada e parecer para merge explícito. Não mergear automaticamente.

## Fora de escopo
FIN09B turismo integral e diferenciais internacionais, FIN09D reserva global, novos catálogos, pesquisa de preços, novos perfis, mudanças na FIN09A, redesign, flexibilização de datas pré-casamento, mudança de bases, refatoração geral, alterações em planos privados. O intervalo superior 75 e limites italianos atuais são preservados por compatibilidade; ampliar além disso exige decisão separada.
