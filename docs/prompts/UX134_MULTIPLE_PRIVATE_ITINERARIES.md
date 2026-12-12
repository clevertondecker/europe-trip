# UX134 — Meus roteiros: roadmap revisado

> **Adiar — confirmação no review de 12/12/2026, main 54cf7a4.** base_scenario_store.make_scenario(), scenario_comparison_model e private_city_studies já atendem estudos exploratórios, mas não equivalem a dois TripPlans completos. A escolha da cidade-base não exige migração de persistência. Não iniciar A–D nem bloquear LOG03A/REC14/FIN08. Reativar somente diante da necessidade confirmada de preservar/alternar roteiros completos independentes que a comparação atual não resolve; manter todos os gates de segurança, privacidade, CAS, concorrência, migração e IAM do roadmap original. Sem mudanças produtivas, fechamento ou merge automático.

> **Backlog condicionado — decisão de 05/12/2026.** Não iniciar esta etapa, não alterar código/persistência nem mergear automaticamente. A necessidade de estudar bases não exige por si só múltiplos TripPlans completos. Reabrir somente se o usuário confirmar um caso concreto que os estudos/cenários e o plano único não atendam (por exemplo dois roteiros completos independentes, com datas, atrações e orçamento próprios, a alternar e conservar). Revalidar main, contratos, IAM e todos os gates originais antes de executar. A decisão de adiamento não elimina nenhuma proteção de privacidade, CAS, concorrência, isolamento ou migração.

## Review de prioridade (05/12/2026, main 87c6beb)

**Decisão: manter em backlog, preservar roadmap A–D como referência condicional.** A escolha de cidade-base é a prioridade atual. A inspeção de código mostra capacidades existentes, não equivalência funcional a múltiplos planos:

- base_scenario_model.py: seleção exploratória de bases e referências, sem alteração do TripPlan.
- base_scenario_store.py: make_scenario/validate_scenario e import/export de cenário leve (cidade, dias, notas); status exploratory_only, sem datas/visitas/orçamento independentes. Não confundir com múltiplos roteiros privados persistidos.
- scenario_comparison_model.py: comparação read-only de propostas por perfil e diferenças para um plano canônico, não armazenamento de planos independentes.
- private_city_studies.py: biblioteca de estudos isolada por owner, com PrivateArchiveStore/CAS, add_study e vínculo opcional base_plan_id; não substituir por um segundo writer. Revisar integração em private_city_studies_ui.py e a comparação de bases existente antes de propor novas funcionalidades.

Alternativa imediata: comparar bases/hipóteses com REC03/08/09/12D e usar a biblioteca de estudos e export/import de cenários onde suportado. Um plano oficial permanece a autoridade. Se faltar somente uma visão comparativa ou anotação, considerar ajuste local proporcional, sem executar UX134A–D. Não alegar que a necessidade de dois planos completos já é atendida: não é. Perguntar se existe necessidade concreta de reter e alternar roteiros com decisões independentes antes de reativar A. Em caso afirmativo, A volta a revisar todos os contratos e a segurança, B–D continuam condicionados aos gates originais; nenhum acesso GCS/IAM ou implantação foi verificado neste review.


**Status:** proposta documental, PR #287. Não executar todas as etapas de uma vez. Review de 28/11/2026, complementado em 03/12/2026 após DATA47B (#333) e UX133A (#334). Baseline inicial main d236f99; Wengen #286 já integrado. Revalidar main e consumidores antes de cada etapa.

## Objetivo e decisões de produto

- Criar, duplicar, nomear, abrir, arquivar e recuperar roteiros privados. Uma base oficial por roteiro e um ativo por sessão. Não alterar o plano de viagem original.
- **Quero conhecer (wishlist) e favoritos de cidades são por conta**, compartilhados entre roteiros, assim como catálogo público, evidências e biblioteca privada de estudos. Os destinos incluídos, atrações, datas, grupos, orçamento, preferências específicas do TripPlan, propostas e contexto de edição são por roteiro. Remover desejo global não exclui uma visita já incluída em qualquer plano.
- Duplicar decisões aprovadas, revalidar referências de identidade; não copiar propostas transitórias ou aprovações obsoletas. Não duplicar wishlist/favoritos nem biblioteca de estudos.
- Autosave privado opt-in **por sessão**, desligado no início; não guardar preferência por roteiro ou remotamente. Mostrar alvo e status corretos. GitHub público continua separado, sem autosave.
- Nomes privados, editáveis, sem exigência de unicidade global (identidade pelo ID; mostrar base/ID curto para desambiguar). Soft archive, sem exclusão definitiva nesta fase.
- **Lille:** hoje não é base oficial válida em TripPlan.BASES. Proposta: habilitar Lille em PR independente, com paridade de calendário, logística, orçamento, validação, projeções e legado. Não incluir nesta feature sem autorização explícita. Não simular suporte mediante relaxamento do validador. As outras quatro bases continuam válidas; catálogo exploratório de cinco bases permanece intacto.
- Sem comparação lado a lado de roteiros, colaboração, múltiplas bases oficiais, novos cálculos financeiros ou novas pesquisas neste roadmap.

## Arquitetura: decisão condicionada a UX134A

A. Um JSON com todos os roteiros: rejeitar como padrão por limite atual de 450k, concorrência e raio de falha.
B. Índice privado + um arquivo por roteiro: alternativa se não houver permissão segura de listagem/metadata; CAS no índice e nos arquivos, exige recuperação de falhas parciais.
C. **Preferida: um objeto por roteiro, metadados GCS no próprio objeto, sem índice de roteiros.** Listar prefixo por owner com paginação, sem baixar arquivos; nome/arquivado em custom metadata, PATCH condicionado a generation e metageneration. Gravação de conteúdo via upload multipart preserva metadata com CAS apropriado. Verificar permissões storage.objects.list e storage.objects.update além das atuais; não presumir acesso, não ampliar IAM automaticamente. Prefixo é filtro, não uma fronteira IAM. Bucket dedicado privado e autorização owner no servidor continuam obrigatórios. Selecionar B apenas mediante decisão documentada se C for inviável; jamais alternar backend automaticamente em 403/timeout durante uso. B não oferece CAS atômico entre índice e conteúdo: uma gravação concorrente com arquivamento pode passar. Exigir protocolo que cumpra as garantias ou decisão explícita sobre limites aceitáveis antes do rollout; se não houver solução proporcional e segura, manter a funcionalidade desabilitada. Não construir coordenação distribuída preventivamente.

Wishlist e favoritos terão uma autoridade privada por conta com CAS próprio, independentemente de B/C. Salvar somente preferências da conta (incluindo os botões auxiliares de wishlist/favoritos) não pode confirmar nem gravar alterações do plano ativo. Isto não exige um índice de roteiros. Backups legados contêm cópias desses dados: definir migração única e import explícito, sem substituição automática do perfil por troca de roteiro. Nenhuma promessa de atomicidade entre conteúdo do plano e perfil da conta; estado de confirmação independente.

## Implantação e limites da confirmação

README.md documenta Streamlit Community Cloud, configuração de Secrets e execução local (`streamlit run app.py`); .streamlit/config.toml contém tema, não configuração de implantação. Na árvore main inspecionada em 28/11/2026 não há manifesto Docker ou outro deployment; workflows data13-probe.yml e validate.yml não comprovam exclusividade. Isso **não confirma** quantidade de instâncias reais, uso local de secrets de produção, IAM, versionamento ou status do bucket. GitHub não oferece acesso aos Secrets do Community Cloud. Não buscar ou copiar credenciais.

Procedimento proporcional: confirmar com o proprietário que não existe outra instalação/processo local usando o bucket de produção; verificar app/branch, publicação e reinício no painel Community Cloud; publicar com nova escrita desabilitada; somente então habilitar a migração/gravação. Uma instalação reiniciada não exige mecanismos complexos para sessões antigas já encerradas; risco residual são outros escritores/instâncias. Se não for possível confirmar, manter flag off e registrar bloqueio. Preservar current.json e verificar sua generation antes da migração; sem rollback silencioso para legado desatualizado.

## Ordem de execução (uma etapa por vez)

| Etapa | Prompt | Entrega |
|---|---|---|
| A | [UX134A — decisão e inventário](UX134A_ITINERARY_ARCHITECTURE.md) | ADR, contratos JSON, inventário de estados/IDs, fluxo de troca e plano de testes |
| B | [UX134B — persistência e migração](UX134B_ITINERARY_STORAGE.md) | Backend escolhido, perfil global, migração e testes CAS; flag off |
| C | [UX134C — sessão e telas](UX134C_ITINERARY_SESSION.md) | Lifecycle pre-widget e isolamento; testes de integração |
| D | [UX134D — interface e entrega](UX134D_ITINERARY_UI.md) | Meus roteiros, QA e checklist de rollout |

Identidade da conta, ID do roteiro e revisão/fingerprint esperada devem vincular toda operação pendente de recuperação, troca ou escrita; falha de leitura privada não autoriza restaurar/publicar por outro backend. Preservar backups legados com IDs aceitos pelo validador antigo, mas não usar IDs não conformes como chaves GCS; A decide compatibilidade e eventual rebind validado. Catálogo, anúncios mensais, cotações datadas, agregados, evidências ferroviárias e cardápios são fontes públicas compartilhadas somente leitura, não snapshots a duplicar. UX133A deve recalcular a janela de hospedagem e projeções do plano ativo, mantendo interesses globais e denominadores canônicos.

Cada etapa tem PR e aceite próprio; não iniciar a seguinte antes do review da anterior. Não produzir novos módulos órfãos, duplicar writers/modelos ou importar tools/ pelo app. Preservar snapshots históricos. Revisar HEAD atualizado, executar checks aplicáveis de .github/workflows e registrar resultados reais; não alegar QA visual, GCS ou produção sem acesso.

## Referências oficiais GCS

- Listagem por prefixo, metadados e paginação: https://docs.cloud.google.com/storage/docs/json_api/v1/objects/list
- PATCH de metadados: https://docs.cloud.google.com/storage/docs/json_api/v1/objects/patch
- Geração e metageração: https://docs.cloud.google.com/storage/docs/request-preconditions
- Upload com conteúdo e metadata: https://docs.cloud.google.com/storage/docs/json_api/v1/objects/insert
- Metadados do objeto: https://docs.cloud.google.com/storage/docs/metadata

Este PR revisa apenas documentos. Nenhum dado pessoal, IAM, deployment ou código produtivo foi modificado.
