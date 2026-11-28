# UX134B — Persistência privada, perfil global e migração

## Pré-requisito

A aprovada, ADR e contratos disponíveis. Implementar somente backend escolhido; não criar dois backends por antecipação. Se permissão real não verificável, trabalhar com fake e manter flag off até confirmação. Reutilizar PrivateArchiveStore (HTTP, credenciais, CAS) e validações, sem segundo writer ativo. Nenhuma migração real neste PR.

## Backend C (preferido quando aprovado em A)

- Um objeto por plan_id sob prefixo do owner derivado no servidor. Validar ID estrito (trip-12 hex), tamanho 450k e schema. Lista com prefix/delimiter, paginação e metadados necessários (name, generation, metageneration, metadata, timestamps); sem download de cada arquivo, sem acessar outros owners, filtrar apenas IDs válidos. Não tratar prefixo como fronteira IAM. Não cachear dados privados globalmente.
- Criar/duplicar: upload multipart com conteúdo e metadata na mesma solicitação, ifGenerationMatch=0. Validar resposta e identidade; falha ambígua após upload → releitura por ID e fingerprint, sem criar duplicata. Não usar upload media atual que descartaria metadata.
- Atualizar conteúdo: obter geração e metageração corretas, preservar metadata existente, usar precondições de ambas na substituição multipart; se nome/archive mudou, conflito/releitura e revisão segura, sem sobrescrever silenciosamente. Se API/adapter não suportar precondições propostas, comprovar alternativa que preserve metadata em corrida antes de liberar. Não reutilizar metageneration isoladamente: ela pode reiniciar em nova generation.
- Rename/archive/restore: PATCH apenas campos de metadata necessários com ifGenerationMatch e ifMetagenerationMatch, preservar conteúdo e outras chaves; nunca regravar archive só para renomear. Validar ack da API. Estado arquivado não volta por autosave obsoleto; gravação de plano arquivado bloqueada até restauração explícita. Arquivo não excluído.
- Nome igual permitido (ID é chave). Meta de lista pequena (ex. 20) é recomendação UX, não garantia transacional. Não introduzir índice para unicidade/limite global. Lista sem ponteiro last_opened; cada sessão decide ativo. Separar tempo de gravação do conteúdo de update de metadata; se mostrar data do conteúdo, persistir como metadata na mesma escrita, não inferir do updated após rename.

## Backend B (somente se ADR escolher)

Índice privado CAS para metadata, arquivos de plano CAS independentes. Criar objeto condicional → confirmar → publicar no índice. Falha parcial: ID estável, retry idempotente, recuperação explícita; sem listagem se IAM não permitir. Índice inválido/403/timeout não é lista vazia. Rename/archive no índice sem regravar conteúdo; respeitar proteção contra escritores obsoletos, documentar limites de CAS entre objetos. Não implementar fallback automático de C para B. Manter uma autoridade por campo e contrato comum de UI.

## Preferências da conta

Criar perfil global separado com UX502 interests e UX41 favorites, CAS e fingerprint próprios. Biblioteca privada de estudos mantém formato e base_plan_id. Archive individual novo/adapter não é autoridade de wishlist/favoritos. Ao salvar plano e perfil ambos sujos, confirmar separadamente; se um falha, preservar alterações locais e mostrar resultado parcial, sem "Tudo salvo". Operações de plano não escrevem perfil não alterado. Não exigir transação entre objetos. Backups antigos importáveis, perfil embutido somente para portabilidade; preview e escolha explícita de restaurar/mesclar perfil, nunca sobrescrever automaticamente ao abrir outro roteiro. Revisão de wishlist continua monotônica, invariantes do catálogo e aliases preservados.

## Migração e rollout

1. Publicar com flag de nova gravação off; confirmar que outras instalações/local não usam secrets de produção; Community Cloud reiniciado e código correto. Não presumir IAM ou ausência de outro escritor. Validar no ambiente autorizado.
2. Ler current.json legado e generation; validar archive e perfis. Preservar ID/revision e todo conteúdo. Separar perfil global sem perda. Criar por CAS=0 somente onde ausente; não sobrescrever perfil/roteiro já existente. Preservar current.json sem mudanças; conferir generation legada antes de finalizar. Se já houver destino com conteúdo diferente, conflito explícito.
3. Duas criações (plano e perfil) podem falhar parcialmente mesmo em C; sem índice/órfão de índice, mas migração ainda precisa idempotência. Registrar conclusão via regra determinística verificada (ambos confirmados, origem correspondente, sem substituir conteúdo novo); em retry não restaurar por cima de dados já editados. Definir marcador de migração ou evidência equivalente no contrato, sem segundo catálogo. Não iniciar escrita normal até migração confirmada; falha deixa modo read-only/recuperação e backup acessível.
4. Se 404 confirmado em legado e coleção vazia, permitir criação explícita. 403, timeout, erro de schema não é vazio. Se há dados novos, nunca cair silenciosamente no current.json antigo. Rollback após gravações novas exige exportação/recuperação explícita, não voltar escritor antigo. Sem apagar origem.

GitHub permanece publicação explícita com consentimento e public_plan_safety; não enviar archive/perfil/nome privado. Adaptar apenas contratos necessários; UI de troca no C.

## Testes e aceite B

Fake GCS com generation/metageneration por objeto e semântica de CAS; testar listagem paginada, permissões/403/404, caminhos e owner, create/duplicate com timeout pós-escrita, rename/archive simultâneos a save, duas sessões no mesmo plano e em planos diferentes, payload inválido, leitura sem writes, metadata preservada, perfil global CAS separado e save parcial. B fallback: conflitos no índice e criação parcial sem list. Migração legado schema 1 completo e sem opcionais, duas tentativas, falha em cada escrita, legado alterado e rollback; confirmar preservação da origem e de dados novos. Backups e importação não sobrescrevem perfil sem confirmação.

Preservar test_ux36_private_continuity, test_ux36_autosave_retry, test_ux65_decision_fingerprint, test_ux75_private_cloud_first, test_ux502_supplemental_private_save, test_ux52_sidebar_storage_guards, test_trip_plan_restore e test_plan_reconciliation; ampliar conforme matriz A. CI completa, testes de contrato com fixtures. Documentar comandos e resultado real. Flag off, nenhum write em produção; não iniciar C antes de review.
