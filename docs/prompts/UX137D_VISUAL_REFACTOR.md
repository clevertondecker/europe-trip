# UX137D — Planejamento e organização

## Fase 4 — objetivo e problema do usuário
Converter interesses em visitas, sugestões e compromissos organizados, deixando clara a diferença de estados e a continuidade até orçamento.
## Escopo, dependências e não objetivos
PR #418; D01–D08. Gate anterior aprovado: predecessores necessários integrados ou dispensados com evidência e aprovação; eventual reordenação autorizada. Base temporária QA02B enquanto não integrado; sincronizar/retarget main antes de executar. Arquivos de partida: app.py, ux_planning_journey_ui.py, itinerary_flow_ui.py, smart_calendar_ui.py, ux120_organizer_navigation.py, ux48_weekend_groups_ui.py, travel_dashboard_ui.py. Não ampliar escopo, alterar regra de negócio ou abrir PR extra; outras fases têm seus próprios gates.
## Gate de necessidade e protocolo comum
Ler [QA02B — roadmap, gates, QA e protocolo](../qa/QA02B_VISUAL_AUDIT.md). Não iniciar implementação sem revalidar IDs, confirmar causa/sobreposição, apresentar escopo residual e obter aprovação. Implementar, reduzir, converter em regressão ou dispensar; respeitar gate anterior e autorização de merge/avanço. Usar registro do módulo em `docs/qa/implementation/UX137D.md` para resultados/evidências, não duplicar auditoria. Critérios abaixo são para problemas residuais ou regressão; não obrigam redesign. Comparar jornada/interações/contexto antes/depois, não apenas scroll/altura.

## Subetapas de implementação (somente após gate de necessidade)
**Principal prioridade funcional do UX137.** Após A mínimo e gates B/C, antecipar D se o usuário aprovar e não houver bloqueio de dependência.
1. Revalidar D01–D08; investigar REC12D2 #365 (aberto) e UX48/REC12D3 (merged); não transformar #365 em dependência automática. QA-B3 antes de mudar organização se não antecipado: rastrear modo/rota/produtor e propósito Completo; se intencional, considerar só rótulo mediante decisão, não implementar outro calendário.
2. Visão geral responde etapa, decisões tomadas, pendências, próxima ação e custo considerado; não relatório administrativo. Usar estados existentes: desejos, destinos incluídos, visitas a organizar/organizadas, sugestões pendentes e compromissos confirmados; não novos estados de domínio.
3. Lista de trabalho compacta: identificar ainda não organizados, escolher datas, revisar deslocamentos/pernoites, criar/editar agrupamento, compreender conflitos, confirmar/cancelar. Ações contextuais; preservar editor, dias protegidos, trabalho, descanso, instalação.
4. Fins de semana: disponíveis, viagens, descanso, escapadas com pernoite e pendências, contratos UX48/REC12 existentes; evitar cards gigantes e botões repetidos. Sem outro motor de calendário ou agrupamento.
5. Continuidade destinos→organização→calendário→orçamento e retorno; validar estados/compromissos explícitos e snapshot de plano, não confirmar por navegação.

## Critérios específicos e rastreabilidade
| ID (achado no QA02B) | Comportamento esperado / critério de aceite | Teste/regressão |
|---|---|---|
| D01 | Etapas, próxima ação, datas, contagens, pendências e subtotal parcial distinguíveis; ação contextual precede ajustes secundários. | D/M/U overview, clique/retorno, vazio/preenchido, paridade resumo. |
| D02 | Lista por etapa/estado existente; desejo, visita a organizar, sugestão e compromisso não confundidos; inclusão explícita. | D/M destinations/empty, inclusão, edição, snapshot plano. |
| D03 | Etapa/modo próximos da fila de visitas; sem hero/KPI duplicado sem motivo; navegação não confirma compromisso. | D/M organize Italy/Europa, alternar modo/etapa e estado. |
| D04 | Semana e dias protegidos legíveis; seleção de período e compromisso acessível em 390px; proposta distinta. | D/M calendar-week; conflitos, instalação, trabalho, confirmação/cancelamento. |
| D05 | Finalidade de Completo investigada e registrada; marcador específico corresponde ao fluxo real; se intencional, rótulo preciso quando necessário e aprovado, sem novo motor. | QA-B3 teste modo/rota/conteúdo e geometria final D/U; calendário e propostas preservados. |
| D06 | Fins de semana livres/descanso/viagem claros; grupo ligado a data/pernoite hipotético e ação contextual; motivo quando desabilitado. | D/M groups vazio/preenchido, editor, criar/editar, conflito, descanso, pernoite. |
| D07 | Pesquisa/decisão separadas por finalidade; prioridade e fonte oficial acessíveis, sem inventar estado. | D research-tasks/decisions, leitura e links. |
| D08 | Handoffs destinos→organizar→calendário→orçamento e retorno preservam plano, etapa, foco e rascunho. | D/M destinations/organize, navegar ida/volta e orçamento; snapshot de estado. |
## Condição de encerramento — Gate Fase 4
QA-B3 validado antes das mudanças; usuário organiza visitas/grupos e entende pendências e estados; compromissos somente por confirmação, sem alterações implícitas.
Registrar resultados/evidências por ID, testes, justificativa dos não implementados, riscos e decisão de gate conforme QA02B. Escopo reduzido/dispensado exige aprovação explícita; não avançar nem mergear automaticamente.

## Contrato executivo após UX137C
Main 4d314bf ou posterior, #418. Implementar D01 próxima ação mais cedo; D02 lista operacional compacta; D03 fila antes de elementos repetidos, preservar foco e rascunhos; D04 dias da semana legíveis com mesmos campos, dias protegidos e confirmação existente; D06 fins de semana compactos e editor contextual. QA-B3 confirmado: Completo é pesquisa/sugestões do consultor legado, não grade semanal expandida. Explicitar finalidade, sem novo motor nem mudança de valores das rotas; marcador deve provar conteúdo real. D07/D08 regressão. Não incluir REC12D2 como dependência nem mexer nos modelos. Validar capturas D/M/U, fluxos de inclusão/organização/descanso/grupo, seleção e cancelamento, fontes, custos e TripPlan. Review rigoroso antes do merge, autorização separada.
