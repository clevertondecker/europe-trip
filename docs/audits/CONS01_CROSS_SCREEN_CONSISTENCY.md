# CONS01 — AUDIT01: consistência transversal
Base e37086a (inclui FIN04A). Dez itens corrigidos no mesmo PR; não altera catálogos de pesquisa, política de adoção, orçamento persistido ou formato de arquivos.

| Item | Correção | Regressão |
|---|---|---|
| 01 | Revisão vinculada a plan_id, revisão e delta exibido; revalidação na confirmação; validação de grupos | Preview obsoleto e AppTest de alternativa |
| 02 | Seletor da cobertura usa ID exato da projeção | AppTest Luxemburgo |
| 03 | Atrações locais por identidade canônica; desejos globais filtrados ao universo europeu | Perfil Luxemburgo com wishlist mista |
| 04 | Mapa contextual recebe current_projection_options | Comparação do resultado completo via renderer |
| 05 | Próximas ações usam project_timeline e sidecar | Grupo com período sem data individual |
| 06 | Hospedagem usa BASES em vez das quatro históricas | Todas as bases |
| 07 | Preferências usam build_trip_discovery, preservam aliases antigos | Universo e ausência de duplicidade |
| 08 | Limites da Itália 8–15 também nos formulários | AppTest duração 8 |
| 09 | Texto não depende de quantidade antiga | Cadastro oficial |
| 10 | Separar FIN04A de projeção histórica ajustada: subtotal do roteiro na visão geral e no detalhamento | Paridade de subtotal com duração de 15 dias |

Testes existentes de cobertura geográfica, wishlist, timeline e orçamento oficial permanecem. A estimativa FIN04A é parcial, sem cotação final, e não deve ser somada à referência histórica; controles de faixa adicional permanecem no orçamento. Não foram executados testes locais nem inspeção visual de navegador. CI pendente.


## Review das correções
- Preferências globais continuam distintas da wishlist: consultor europeu exclui destinos evitados e prioriza alternativas pesquisadas, sem adicionar visitas; revisão italiana sinaliza prioridades ausentes e destinos evitados no programa/visitas; demais consumidores não prometem filtros automáticos.
- Próximas ações apontam para ficha da base (Moradia/Logística, detalhe de destino) e organizador de visita na etapa correta. Referências de ida não comprovam o retorno.
- Rascunhos workflow e retorno contextual são descartados no ciclo de restauração ou troca de identidade, não na navegação ordinária.
- FIN04A usa composição compartilhada; referência histórica permanece secundária na visão geral. Testes cobrem subtotal de roteiro com custos pendentes em quatro apresentações, preferências, limpeza de estado e encaminhamento. CI e revisão visual pendentes.
