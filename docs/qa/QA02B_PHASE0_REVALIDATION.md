# QA02B — Fase 0: revalidação individual dirigida

Status: triagem visual concluída dos 48 IDs; gate 0 pendente de jornada, verificações funcionais e armazenamento durável. Não equivale a implementação ou fechamento final. Base main `6977343`, árvore idêntica à execução `1979349` ([run 48188809082](https://github.com/clevertondecker/europe-trip/actions/runs/48188809082)); manifesto e pacote indexados no [registro de preparação](QA02B_PHASE0_PREPARATION.md). Preservar histórico original do QA02B.

Método: amostras atuais dirigidas por evidências dos 48 achados, mosaicos D/M/U, inspeção dos casos críticos em tamanho legível, comparação de manifestos e código dos fluxos. Não repetir auditoria geral nem supor que métricas de posição comprovam dificuldade. Resultado "resolvido (visual; regressão funcional pendente)" significa comportamento visual já disponível no cenário observado, não gate funcional ou fechamento definitivo. "Sobreposto" transfere investigação ao dono; não confirma correção. "Bloqueado" limita alegação externa, não descarta parte visível. IDs não confirmados exigem tarefa real ou evidência específica antes de implementação.

## Resultado por ID
| ID | Triagem | Evidência da integração (D/M/U) | Diagnóstico e escopo residual |
|---|---|---|---|
| A01 | reproduzido | D/overview/001, D/organize/002, D/italy-route/001 | Configuração e atalhos antecedem tarefa; posições históricas continuam. Corrigir shell mínimo; medir jornada. |
| A02 | reproduzido | D/overview/001, D/research-tasks/001, D/coverage/001 | Hero e heading de estilos diferentes; uniformizar só padrões comprovadamente úteis, não redesign. |
| A03 | reproduzido | M/discover/002–004, M/finance/001–002, M/comparison-summary/006 | Truncamento interno, valor partido e CTA cortado; causa compartilhada/local a localizar com QA-B1. |
| A04 | reproduzido | U/comparison-five/002, U/coverage/001 | Margens laterais grandes e 2 colunas com espaço disponível. Ampliar apenas se melhorar comparação. |
| A05 | bloqueado pelo ambiente | D/wishlist-empty/002, D/overview/001 | Avisos repetidos no estado anônimo; não comprova comportamento autenticado. Preservar alertas/backup. |
| A06 | sobreposto | D/finance/003, D/comparison-costs/002, D/italy-housing/003 | Expanders existem, ressalvas úteis. Donos C/E/F; A só regra mínima, não outro renderer. |
| A07 | não confirmado | D/coverage/001, D/comparison-summary/002 | Paleta diferente observada, não prova falha funcional. Sem recoloração ampla; checar contraste/foco. |
| A08 | sobreposto | M/destinations/004, M/wishlist/003, D/discover-details/002 | Fallback grande nos cards; B/D donos do resíduo; mídia externa bloqueada. |
| A09 | reproduzido | M/overview/001, M/organize/002, M/finance/001 | Métricas empilhadas, valores/ações; A apenas padrão compartilhado, D/F layout local. |
| A10 | reproduzido | M/discover/002–004, M/finance/001–002; diagnostics.py | CI verde com clipping interno e scrollWidth=390. QA-B1 necessário; ainda não implementado. |
| B01 | reproduzido | M/discover/002–004 | Três colunas; nome e CTA quebrados. A03 cobre padrão; corrigir grid local se residual. |
| B02 | reproduzido | D/discover/001–002, M/discover/001–002; manifesto | CTA y1125/1730; confirmar fricção real na jornada, reduzir filtros se necessário. |
| B03 | reproduzido | D/discover-details/002 | Resultado único desproporcional. Expander fechado nesta execução; separar falha do QA. |
| B04 | reproduzido | D/wishlist/002, M/wishlist/003 | Mídia domina lista; prioridade e remoção existem. Compactar somente gestão. |
| B05 | não confirmado | D/coverage/001, transport/002, attractions/002, pending/002 | Recortes, metodologia e filtros distintos existem; repetição material não provada. Não refatorar sem necessidade. |
| B06 | não confirmado | U/coverage/001, M/coverage/002 | Largura ociosa e indicadores empilhados, mas scroll local/colunas não verificados. Validar tarefa, não apenas layout. |
| B07 | não confirmado | M/map/002, D/map/003 | Chips truncados; seletor de detalhes já permite acesso sem hover. Tiles externos bloqueados. Só corrigir resíduo reproduzido. |
| B08 | não confirmado | D/discover-details/002, D/discover-no-results/001, wishlist-empty/002 | Vazio com ação de retorno já existe na lista; no resultado filtrado não há prova de reset/estado. Expander não capturado; revalidar por interação. |
| C01 | reproduzido | D/compare-catalog/001–003, M/compare-catalog manifesto | CTA tardio; escopo confirmado e edição já existem. Medir caminho real antes de reordenar. |
| C02 | não confirmado | D/compare-catalog/003, D/compare-suggestions/003 | Elegibilidade, pesquisa insuficiente e proximidade distinguidas; densidade visual não prova confusão. Reusar UX136/REC12. |
| C03 | sobreposto | D/comparison-summary/002, D/comparison-five/003, M/comparison-five/004, U/comparison-five/002 | Métricas alinhadas, ganhos/perdas, seleção do par já disponíveis. C04/C08 e A04 são resíduos específicos; não implementar outra matriz nem D4 sem necessidade. |
| C04 | reproduzido | M/comparison-logistics manifesto 497/390; tiles 002–004 | Overflow global confirmado, conteúdo principal parcialmente legível. Localizar causador; scroll local permitido. |
| C05 | resolvido (visual; regressão funcional pendente) | D/comparison-costs/002, D/comparison-summary/002 | Rótulo Subtotal equivalente parcial, excluídas, moradia amostral e cobertura parcial visíveis junto aos números. Não reconstruir; testar paridade FIN06C2 e verificar mobile. |
| C06 | reproduzido | M/comparison-routine/003 | Tabela corta preço/horário no viewport; ressalva de internet e turno já presente. Corrigir acesso só se scroll local insuficiente. |
| C07 | resolvido (visual; regressão funcional pendente) | D/comparison-partial/001 | Alerta prévia indisponível, comparação permanece disponível. Manter teste de degradação; não criar nova lógica. |
| C08 | reproduzido | M/comparison-summary/006, D/comparison-summary/004 | CTAs cortados mobile; revisão e próximo passo já existem. A03 e ajuste local; confirmação a testar. |
| D01 | reproduzido | D/overview/001/003, M/overview/001 | Etapa, decisões, pendências e subtotal existem, mas dispersos; próxima ação não evidente na primeira tela. |
| D02 | reproduzido | D/destinations/002, D/destinations-empty/001, M/destinations/004 | Ações e status existem; cards de operação dominados por mídia/hero. Lista compacta e estados. |
| D03 | reproduzido | D/organize/002, M/organize/002 | KPI/hero repetido antes da fila. CTA organiza; simplificar shell e lista. |
| D04 | reproduzido | D/organize-calendar-week/002, M/organize-calendar-week/003 | Semana e dias protegidos visíveis; colunas cortadas mobile. Validar escolha de data e conflitos, não outro calendário. |
| D05 | não confirmado | D/organize-calendar-full/002; ux120_organizer_navigation.py; app.py | Modo Completo apresenta sugestões. Pode ser intenção de produto; marcador QA genérico. Investigar antes de alterar. |
| D06 | reproduzido | D/organize-groups/003, D/organize-groups-filled/002, M/organize-groups/003 | Fins de semana e grupo ligado à data já existem; cards grandes/botões repetidos, não falta motor. Priorizar compactação. |
| D07 | não confirmado | D/research-tasks/001, D/research-decisions/001 | Prioridade P0 e estados de decisão já explícitos; KPIs repetidos são oportunidade, não necessidade comprovada. Sem redesign. |
| D08 | não confirmado | D/organize-europe/004, D/destinations/002 | Handoffs existem; não há prova de perda de contexto. Jornada integrada deverá validar e reduzir apenas retornos dispensáveis. |
| E01 | reproduzido | D/italy-route/001, D/italy-generated/002 | Preferências/duração/gerar após navegação extensa. A resolve shell; E aproxima controles. |
| E02 | reproduzido | D/italy-fifteen/002/003/006 | 15 dias/14 noites e 6 livres explícitos; impacto europeu aparece apenas na revisão final. Não recalcular; antecipar projeção existente. |
| E03 | reproduzido | D/italy-generated/003, M/italy-generated/005 | Timeline já agrupa hospedagens e tipos; mídia/edição por dia alongam mobile. Preservar estrutura, corrigir somente legibilidade. |
| E04 | não confirmado | D/italy-housing/003 | Comparação de condições e detalhes existe; necessidade de outra matriz não demonstrada. |
| E05 | resolvido (visual; regressão funcional pendente) | D/italy-costs/002 | €193,80 explicitamente conhecido e não total, pendências para casal e transição separada. Preservar e testar paridade; não criar calculadora. |
| E06 | reproduzido | D/italy-fifteen/006 | CTA revisar após timeline; confirmação já existente. Avaliar se precisa atalho sem perder revisão; testar cancelamento/adoção. |
| F01 | reproduzido | D/finance/001, M/finance/001–002 | R$ 61.437,52 e R$ 5.000,00 partidos no mobile. QA-B1/A03 e ajuste local residual. |
| F02 | resolvido (visual; regressão funcional pendente) | D/finance/001, D/finance/003 | Subtotal R$ 66.437,52, despesas sem reserva R$ 61.437,52, reserva R$ 5.000,00 já incluída, caução separada, pendências em destaque. FIN06B2 resolve semântica; F01 permanece. |
| F03 | resolvido (visual; regressão funcional pendente) | D/finance/002 | Rubricas com valor, proporção e ação na mesma linha; cobertura parcial explícita. Manter FIN06B2, não refazer. |
| F04 | bloqueado pelo ambiente | D/quotes/002, D/quotes-private/001, M/quotes/002 | Preço original/BRL/compatibilidade existem; mobile tabela local a verificar; privado indisponível. Diagnóstico manifesto stale, QA não comprova rota errada. |
| F05 | não confirmado | D/simulations/002 e alternative; scenarios.py | Mesmo total e estado da captura não provam alternativa distinta; controles longe do resultado observados. QA-B2/jornada necessários. |
| F06 | reproduzido | D/simulations-custom/004/006, M/simulations-custom/006–009 | Muitos campos inativos/expanders; preservar opções e consentimentos. Agrupar só após testar tarefas, não reduzir DOM por meta. |
| F07 | resolvido (visual; regressão funcional pendente) | D/simulations/002 | Diferença aritmética dos subtotais parciais e alerta não é economia confirmada; semântica existente. QA-B2 ainda precisa testar alternativa distinta, não refazer cálculo. |
| F08 | sobreposto | D/finance/003, D/simulations-custom/006 | FIN06B2/C2 já centralizam composição/pendências/fontes, contextos distintos podem justificar repetição. Reutilizar; testar FIN06B1, só ajustar comprovado. |

## Síntese
- reproduzido: 25
- bloqueado pelo ambiente: 2
- sobreposto: 4
- não confirmado: 11
- resolvido visual: 6
Total 48. As seis propostas marcadas resolvido visual devem virar regressões, salvo evidência contrária. Nenhum ID removido. Investigar necessidade real das não confirmadas, especialmente C02/C03/C05/C07, D05/D07/D08, E04/E05 e F02/F03/F07/F08. F04 e A05 requerem ambiente apropriado para parte privada. Não considerar as resoluções visuais como autorização para dispensar PR inteiro.

## Recomendação inicial
A: QA-B1 e fundação mínima centrada em truncamento/hierarquia; não design system. B: corrigir descoberta/lista e jornada, Cobertura/Mapa só falhas provadas. C: sem novo redesign; C04/C08 prioritários, C05/C07 regressões; #367 ainda exige decisão após jornada. D: prioridade funcional, foco lista de trabalho e grupos; D05 depende QA-B3; #365 não bloqueador. E: antecipar impacto de duração e melhorar percurso, não duplicar projeção. F: F01/F06 e QA-B2, preservar FIN06; F02/F03/F07 regressão. A decisão residual por fase só após gate 0 e aprovação do usuário.
