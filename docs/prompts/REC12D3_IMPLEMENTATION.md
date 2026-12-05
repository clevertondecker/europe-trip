# REC12D3 — Pernoites, duração de visitas e capacidade dos fins de semana

> Prompt de implementação — planejamento, não código executado.

## Dependência
REC12D2 precisa estar revisada e mergeada; use D1 e D2 como contratos vigentes.

## Contexto e restrições obrigatórias
Atue como Staff Software Engineer com experiência em Python, Streamlit, engenharia de dados e planejamento multimodal. O Europe Trip é um aplicativo pessoal de planejamento de viagem, não uma plataforma comercial de roteamento. Priorize a decisão real do casal: aproximadamente dois meses de trabalho remoto na Europa, passeios sobretudo nos fins de semana e pernoites ocasionais. Não presuma datas, preferências ou seleções privadas; use o escopo confirmado e o plano recebido explicitamente. Leia a main atual, os contratos dos módulos citados e os PRs predecessores antes de programar; os nomes de módulos abaixo são pontos de partida, não autorização para duplicá-los. Reutilize REC12B, REC12C, REC11 e UX48; não crie outro motor de recomendação, organizador de viagens, repositório de preços ou plano paralelo. Não alterar planos oficiais, dados privados, orçamento ou persistência. Referência histórica != horário confirmado para 2027. Ausência de evidência != zero ou inviabilidade. Não inverta uma direção, não some mínimos independentes como se fossem um itinerário, não equipare estações distintas. Nenhuma nova dependência sem justificativa. Preserve todos os checks e benchmark; mudanças intencionais de apresentação precisam de validação explícita, não exclusões genéricas de paridade. Produza diff pequeno, testes unitários e de integração proporcionais, documentação dos contratos, relatório de impacto e review final. Não faça merge sem aprovação e CI verde.

## Objetivo
Avaliar se as estratégias logísticas são compatíveis com o tempo disponível da temporada europeia e com o trabalho remoto, distinguindo hipóteses de viabilidade demonstrada.

## Implementação proposta
1. Leia calendar_model.py, ux48_weekend_groups_model.py (available_weekends, eligible_weekends, planning_constraints, validate_groups), smart_calendar_model.py, itinerary_flow_model.py, dq21_weekend_model.py e weekend_return_validation_model.py. Reaproveite as regras de calendário, estágios, instalação, férias, atribuições existentes e descansos. UX48 permanece única autoridade para grupos editáveis; não criar outro calendário, sidecar ou agendador.
2. Modele cenários de estudo sem gravação: passeio no dia, um pernoite e, somente se explicitamente solicitado, alternativas adicionais. Use duração de visita e janelas de atrações quando documentadas, ou premissas manuais explícitas do usuário. Não invente duração de atrações, tempo útil, última milha, check-in, tarifa de hotel ou retorno. Separe hipótese de pernoite de necessidade demonstrada. O limite de pernoites/mês deve ser configurável, não hardcoded nem tratado como exigência universal; explicite a janela mensal e respeite trabalho remoto e dias de descanso.
3. Partindo de D2, cheque coerência dos trechos, direção, calendário de serviço, janelas de visita e última milha. Um serviço histórico não prova disponibilidade para data futura. Reutilize validadores de ida/retorno; estenda somente o mínimo necessário para multi-destino. Sem horários/visitas completos, classifique como hipótese pendente; com contradição documentada, identifique conflito; se os requisitos forem demonstrados para uma amostra, marque como amostra compatível, não confirmação 2027.
4. Compare demanda hipotética de slots com capacidade derivada do plano explícito. Distinguir fins de semana disponíveis, protegidos, ocupados, unidades de estudo e demanda demonstrada; não equiparar dez unidades a dez fins de semana. Considere ocupação de segunda-feira e demais dias úteis, mudança de mês e noites que atravessam o limite da temporada. Se a prévia não tiver plano/calendário, mostrar pendência, não inventar datas.
5. Entregue modelo puro e relatório por base/grupo/cenário. Não reservar, recomendar automaticamente hotel ou modificar atribuições. Se houver UX48 existente, considerar restrições sem reatribuir destinos automaticamente.

## Aceite e testes
- Casos sintéticos de ida/volta no dia, pernoite, conexão tardia, atração fechada, falta de duração/última milha, retorno na segunda, instalação, descanso e sobreposição; teste de fim de mês/temporada.
- Respeito ao limite configurado de pernoites, sem contagem dupla, com estados pendente/conflito/amostra compatível claramente definidos.
- Mesmos destinos e estratégias de D2; não inventar viabilidade nem ocupação; sem mutação de plan, sidecar ou escolhas.
- Cenário público com datas explícitas de exemplo, sem usar roteiro privado. Documente gargalos reais que ainda impedem comparar bases.

## Entrega final
Relate módulos reutilizados, arquivos alterados, decisões, métricas e limitações; execute os testes relevantes e a CI, faça review do diff e mantenha o PR aberto até aprovação.