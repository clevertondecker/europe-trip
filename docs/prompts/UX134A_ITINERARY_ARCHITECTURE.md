# UX134A — Decisão arquitetural e inventário

> **Backlog condicionado — decisão de 05/12/2026.** Não iniciar esta etapa, não alterar código/persistência nem mergear automaticamente. A necessidade de estudar bases não exige por si só múltiplos TripPlans completos. Reabrir somente se o usuário confirmar um caso concreto que os estudos/cenários e o plano único não atendam (por exemplo dois roteiros completos independentes, com datas, atrações e orçamento próprios, a alternar e conservar). Revalidar main, contratos, IAM e todos os gates originais antes de executar. A decisão de adiamento não elimina nenhuma proteção de privacidade, CAS, concorrência, isolamento ou migração.


## Escopo

Executar apenas diagnóstico e contratos. Ler [roadmap](UX134_MULTIPLE_PRIVATE_ITINERARIES.md), main atualizada e mudanças concorrentes. Não implementar persistência/UI, não migrar dados reais. Produzir artefatos versionados em docs/architecture/ux134/ (nomes abaixo); fixtures sintéticas, sem secrets ou IDs reais.

## Trabalho

1. **ADR de persistência (ADR.md).** Comparar A/B/C do roadmap, com custo, concorrência, limites, segurança e recuperação. Verificar IAM no ambiente autorizado: listagem do prefixo de teste, permissões de metadata patch e upload, owner e bucket privado; teste de permissão sem alteração em produção. Registrar permitido/negado/não verificável, data e método, sem valores de credenciais/bucket. Se houver listagem e atualização seguras, escolher C; se não, avaliar B e justificar. Se desconhecido, decisão C condicional e gate de implementação/rollout explícito; não fingir resultado. Conferir deployment único com operador do Community Cloud e uso de secrets em outros processos; registrar evidência ou pendência. Confirmar IAM mínimo (inclusive permissões de substituição de objeto), paginação, limites e versionamento. Se B for escolhido, demonstrar o protocolo para archive/save concorrentes entre índice e objeto ou documentar garantias impossíveis e exigir aprovação explícita dos limites; bloquear rollout se as invariantes de segurança não forem atendidas. Não projetar segundo backend ou locks distribuídos sem necessidade demonstrada. Não usar prefixo como autorização. Se a conta não puder listar com segurança, não solicitar ampliação de privilégio sem autorização.
2. **Contratos (contracts.md e examples/*.json).** Entregar exemplos válidos de metadata ou índice, archive por plano, perfil global e backup portátil; esquema e versionamento, tamanhos e IDs. Exemplos abaixo são ponto de partida, não implementação.
3. **Inventário de estado (state_inventory.md ou CSV).** Buscar todas as leituras/escritas de session_state, incluindo keys dinâmicas, callbacks, caches, restore e autosave. Para cada campo: produtor, consumidores, escopo (público, conta, plano, efêmero por plano, operação), reset/restore, teste associado. Enumerar campos internos de archive e de propostas com plan_id/revision; indicar como copiar ou invalidar. Não inventar uso: validar no código. Inventariar também botões e callbacks de gravação suplementar (UX502, UX41), dirty/status/revision, recuperação GitHub e privada, pendências/consentimentos e seus vínculos de owner/ID/revision/fingerprint.
4. **Fluxo de troca (switch_flow.md).** Diagrama/pseudocódigo com caminho feliz, cancelamento, dirty de plano vs perfil, editor aberto, falha de save/load, owner alterado, callback obsoleto, concorrência, sessão nova e rollback. Detalhar ordem pre-widget e quando ativar/confirmar. Incluir falha de leitura privada sem fallback para writer/restore público, restore pendente de conta anterior, mesmo revision em IDs diferentes e fingerprint divergente. Identidade deve ser validada antes de qualquer recuperação ou mutação.
5. **Matriz de impactos e testes (impact_matrix.md).** Usar linhas abaixo e localizar arquivos/funções/testes reais; classificar afetado/não afetado com justificativa. Mapear todos os caminhos auxiliares e legados; não marcar concluído sem evidência.

## Contratos iniciais a validar

C: objeto `ux36/owners/<hash>/plans/trip-0123456789ab.json`. Exemplo sintético do recurso GCS (generation/metageneration são retornados pelo servidor; custom metadata é string):
```json
{
  "name": "ux36/owners/example-hash/plans/trip-0123456789ab.json",
  "generation": "100",
  "metageneration": "2",
  "metadata": {
    "schema_version": "1",
    "display_name": "Europa 2027 — Mulhouse",
    "archived": "false",
    "created_at": "2026-11-28T12:00:00Z"
  }
}
```
Não guardar nomes/estado de arquivamento em dois lugares. Resumo opcional (base, budget, revision) só se atualizado no mesmo upload; nunca é autoridade de decisões. Metadata atualizada não equivale a conteúdo salvo. Lista paginada (uma chamada quando couber), leitura lazy. Seleção do último ativo por sessão; em sessão nova, ordem determinística por data confirmada/ID e escolha do usuário; não criar objeto ponteiro apenas para recordar abertura. Se C, aceitar nomes iguais e não prometer limite global rígido sem coordenação.

B fallback: exemplo `{"schema_version":1,"plans":[{"plan_id":"trip-0123456789ab","display_name":"Europa 2027 — Mulhouse","archived":false,"created_at":"2026-11-28T12:00:00Z"}]}`. Índice é autoridade de metadata somente nesse backend; objeto individual é autoridade do conteúdo. Sem duas representações simultâneas. Definir retry de criação/órfão por ID estável sem listar bucket quando indisponível; documentar limitação.

Perfil global: `account_preferences.json` com schema, destination_interests (contrato UX502), city_favorites (UX41), CAS próprio. Biblioteca PrivateStudyStore continua separada. Archive por plano conserva plan, continuation, city_studies locais, calendar_drafts, weekend_groups; retirar wishlist/favoritos da autoridade do plano em schema novo/adapter explícito. Preservar schema 1 na leitura/exportação antiga. Backup portátil pode embutir snapshot do perfil global rotulado como tal; restaurar plano não muda perfil sem confirmação separada. Definir diff, migração inicial, leitura de arquivos sem campos opcionais, perda parcial e validação. Não colocar perfil na metadata ou em GitHub público.

## Identidades de cópia: inventário mínimo já constatado

| Campo | Comportamento proposto |
|---|---|
| plan.plan_id / revision | novo ID, revisão inicial; demais decisões aprovadas preservadas |
| weekend_groups.plan_id | rebind explícito e validate_groups; conferir IDs internos, grupos, rest_weekends |
| calendar_drafts[].plan_id, base_revision, proposal_id | não copiar na duplicação inicial; se futura opção, reconstruir pelo modelo e validar |
| plan.accepted_recommendations / rejected_recommendations | checar formato/ID e invalidar histórico transitório de proposta; não alterar decisões já aplicadas |
| city_studies[].plan_revision_at_creation / official_at_creation | não copiar estudos locais dependentes sem revisão; biblioteca global mantém base_plan_id original |
| draft_plan_store / REC03/04/05 / restore previews | estado temporário vinculado à identidade/revisão; limpar, não copiar |
| continuation.destination_id e estágio | validar no plano alvo; não conter editor aberto/transitório |
| destination_interests / city_favorites | global, não religar nem clonar |

O validador atual de TripPlan aceita prefixo `trip-` sem exigir 12 hex, embora new_plan gere esse formato. Inventariar IDs históricos aceitos (fixtures, importações e dados autorizados sem expor IDs reais). Definir política recuperável para IDs não canônicos: preservar backup bruto, não utilizar ID inválido como chave GCS; se houver conversão, mapear/religar referências tipadas de forma determinística, detectar colisões e validar antes de confirmar, sem sobrescrever nem alterar legado. Se não for possível validar o rebind, bloquear migração daquele roteiro com exportação/recuperação explícita. Separar rejeição de entrada malformada de compatibilidade de arquivo legado.

Verificar todos os demais campos e IDs derivados de plan_id (inclusive strings de proposta e grupos). Não substituir strings arbitrariamente. A entrega deve conter os caminhos exatos, decisão para cada campo e exemplo de clone.

## Matriz inicial de telas (expandir com funções e testes)

| Área | Módulos | Risco/escopo |
|---|---|---|
| Sidebar, login, navegação | app.py, sidebar_account_ui, ux_navigation, ux64 | ativo/owner/status pre-widget; rotas antigas |
| Visão geral | planning_context_ui, ux_planning_journey* | projeções do plano |
| Descobrir / Minha lista | ux501*, ux502*, ux61*, UX126/130/131 | interesses globais; inclusão por plano |
| Comparar bases / sugestões | rec03a*, recommendation_scope_model, rec03b*, ux503*, UX87/97/112/128/133 | lista global ∪ visitas do ativo, recalcular contexto |
| Cobertura de dados (UX133A) | ux132_coverage_page, ux133a_coverage_model, current_projection_options | wishlist global; housing_window(advisor_plan), projeções e handoff de pendência específicos do contexto; classificar filtros públicos vs dependentes do plano; testar A/B com datas distintas e pendência sem fonte, sem mudar denominadores |
| Pesquisa pública (DATA47B e demais) | data26a_housing_evidence_model, modelos de moradia/cotações, ferroviário e alimentação | fontes comuns somente leitura: anúncios, mensal, cotações datadas, agregados, evidências e cardápios não são copiados para archives; recalcular com premissas do plano |
| Perfil, consultor, estudos | ux124*, travel_advisor_ui, private_city_studies*, city_decision_store | biblioteca global, vínculo e aprovação por plano |
| Mapas e guias | map_presentation_ui, route_preview, attractions_ui, ux132*, base_explorer_ui | dados públicos compartilhados; origem/seleção do ativo |
| Meus destinos / Montar roteiro | planning_session/store, itinerary_flow_model, UX119/130 | atrações/datas e edição por plano |
| Organizar / calendário / grupos | UX120/129, smart_calendar_model, ux48*, UX49/63 | validar grupos e revisões, dirty do editor |
| Itália | italy_honeymoon*, italy_proposal | etapa/datas próprias |
| Configurações | trip_plan_model, plan_read_models, widgets legados | uma base oficial; premissas próprias |
| Orçamento / simulações | official_budget_model, unified_budget, advisor_finance, REC04, scenario_* | recomputar, não copiar overrides |
| Persistência / importação | continuity_ui/archive_model, private_continuity_store, trip_plan_repository, plan_reconciliation | CAS, status por objeto, isolamento, backups |
| Auxiliares / legados | app.py, handoffs, navegação antiga | sem perda de acessos; callbacks inválidos |

## Aceite A

ADR com evidência/pendências e arquitetura escolhida ou condicionada; exemplos JSON; inventário verificável incluindo campos de identidade; fluxo de troca com falhas; matriz completa com teste por linha; decisões de produto do roadmap refletidas. Registrar Lille como follow-up separado. Review documental e baseline de CI aplicável. Nenhum código produtivo, gravação real ou alteração de IAM. Não iniciar B automaticamente.
