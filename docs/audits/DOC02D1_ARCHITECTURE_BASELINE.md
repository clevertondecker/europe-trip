# DOC02D1 — Inventário dirigido inicial e baseline (em construção)

Estado: triagem de fontes, não baseline comparativa congelada, não contrato vigente. Ref de leitura: `ec261eaa8fd7d4967c9727f0aadb8e8ebb68495d`. Nenhum plano pessoal, arquivo de segredos ou serviço autenticado aberto. Concorrência no início: #487, #367, #365, #287. Prompt e gabarito inicial: [DOC02D1](../prompts/DOC02D1_ARCHITECTURE_PERSISTENCE_KNOWLEDGE.md).

## Fontes localizadas

Consultas ao conteúdo na ref congelada; a triagem exibiu cabeçalhos, definições e trechos selecionados, não certifica leitura semântica integral nem bytes efetivamente consumidos por tarefa. Tamanho abaixo é quantidade de caracteres da resposta de conteúdo (não bytes UTF-8 ou tokens). Blob SHA identifica fonte.

| Fonte | Blob SHA | Caracteres | Âncoras iniciais / critério |
|---|---|---:|---|
| app.py | c3ffeae46310841767614a0061ac6aaa8ca16e48 | 152224 | fetch_live 136, callbacks 205–283; investigar bootstrap e despacho A1/A4 |
| planning_session.py | 29cf718e5c3633dc041fb75dbcd7efb903dc7027 | 9883 | bootstrap 17, _commit 36, accept_approved_plan 118, update_fields 129 A1 |
| planning_store.py | 4cdaac7b245ab962b764dee6489e7820b8aaa29e | 8317 | create_from_legacy 14, change_plan 34, is_dirty 142, sync_legacy_view 147 A1/A2 |
| plan_read_models.py | 000456806dc0ec4fb8bf7ece32fde2892f310a39 | 2004 | legacy_plan_projection 12, read_plan_view 24, legacy_drift 39 A1 |
| continuity_archive_model.py | c9a02fbd414f2bc118931a933ad088920f121a12 | 14931 | MAX_FILE_BYTES 28, make_archive 87, validate_archive 128, preview_restore 224, confirm_restore 273 A2 |
| continuity_ui.py | 2226d0bdb3af4aab7417868cd5e7ca06c0b156f2 | 27383 | apply_pending_restore 46, _private_store 121, restore_private_on_start 166, save_private_now 230, autosave 252, resolve_private_status 285 A2/A3 |
| private_continuity_store.py | a4395ff3faaf2fe232c66b4c28d1c0fbbec54f6e | 5245 | object_key 31, validate_private_config 39, PrivateArchiveStore 46, save 82 A3 |
| public_plan_safety.py | 8c86aa42816d2bc51a97f0300f10db838baf547a | 1377 | schema mínimo 11, ensure_public_plan_is_minimal 21 A3 |
| advisor_auth.py | 41448b745cbce10400b335ba3798823034edbecf | 1371 | is_verified_owner 13 A3 |
| sidebar_account_ui.py | 4133e7e89563eac5e1d81344613e70a5e9e90df7 | 4246 | account_view_state 21, render_sidebar_account 61 A3 |
| planning_status.py | d32336d5fbd8211b5880de06df00f089a25a2927 | 2350 | save_label 6, explain_storage_error 13 A2 |
| drive_sync.py | b6c575b64c514a3fc1f670c69297dc6bc7e9f747 | 11432 | parse_workbook 91, model_budget 115, load_live_updates 198 A4 |
| README.md | 70b61c93b13e16e5e13a9c126937927bcf2123cc | 6458 | navegação, sincronização, falhas seguras A1/A4/A5 |
| docs/AGENT_3_UX.md | 5775e9b08982f95d3bec4a0f94c816e81803c440 | 1244 | histórico de rascunho e calendário A1/A2/A5 |
| docs/ARCH15E_ORPHAN_MODULES_AUDIT.md | 25dfbf8b5e1db71de916fbd75f7d2f209ee23 | 15702 | tabela histórica e revisão ARCH-A A5 |

AGENTS e índice vigente também consultados como orientação inicial; não contabilizados como acessos de baseline por tarefa.

## Achados preliminares a confirmar contra consumidores/testes

- A1: cabeçalhos de planning_store, planning_session e plan_read_models distinguem modelo puro, adaptador Streamlit e snapshots defensivos. Verificar cada chamada e ausência de autoridade concorrente, sem assumir pelo comentário.
- A2: arquivo manual JSON não é cofre; MAX_FILE_BYTES=450000, MAX_DRAFTS=12. confirm_restore confere confirmação, fingerprint do plano, decisões quando presentes e arquivo. apply_pending_restore desabilita autosaves em recuperação local. Completar análise das versões e campos/sidecars.
- A3: GCS usa limite de 450000 bytes, leitura por geração e ifGenerationMatch com geração esperada ou zero para criação. Confirmar tratamento de conflito, identidade e limites operacionais. Guard público não torna repositório privado nem apaga histórico. UI de conta não substitui autorização. Não certificar configuração real.
- A4: drive_sync declara escopo somente leitura e reprodução independente de fórmulas; não copiar identificadores de documentos nem configurações para o contrato. Conferir fluxo de falha, cache, autoridade e Commons.
- A5: AGENT_3_UX cita calendar_visit_model.py. ARCH15E registra remoção do protótipo; consulta ao caminho raiz na ref congelada retornou 404, enquanto os demais arquivos acima retornaram conteúdo. Isso sustenta a ausência naquele caminho, não prova ausência de todo uso, alias ou referência dinâmica. Classificar como evidência histórica candidata a roteamento, não excluir.

## Próximo gate

Inventário de testes, consumidores e prompts ARCH/UX; revisar corpo dos produtores, chamadas e casos de borda; refinar/congelar gabarito e medir acessos por tarefa em bytes UTF-8 com intervalos explícitos. Nenhuma regra canônica redigida. Não calcular percentual arbitrário de conclusão; nenhum review, CI final ou equivalência aprovada.

## Incremento 2 — árvore congelada e rastreabilidade de segurança/continuidade

Consulta recursiva à árvore da ref congelada: 1902 blobs, 517 Markdown, resposta não truncada. O caminho raiz calendar_visit_model.py não pertence à árvore. Isso confirma o descompasso com AGENT_3_UX, não autoriza excluir documento nem concluir ausência de consumidores indiretos.

### Fontes complementares localizadas

| Fonte | Blob SHA | Âncoras/observações |
|---|---|---|
| trip_plan_repository.py | 4b1f9fc334100b794e2bd45eab3f567085a53aed | safe_path 17, save 123–157 |
| travel_advisor_ui.py | 1a2dd9a694d78057582acd0b05844d00bd9e1105 | _owner_config 98, _owner_signed_in 111, _secure_save 120 |
| commons_client.py | c071379bbd662901d87448626653925e13322db5 | is_image_url 16, parse_metadata 28, query_imageinfo 81 |
| docs/ARCH11_TRIPPLAN_PROJECTIONS.md | 953eafbb03741fe40a89edc32e31636cce215a30 | projeções e compatibilidade |
| docs/ARCH_STABILIZATION_PLAN.md | 5788ac75ae46de256782e05577ba991376ebb4a1 | proposta histórica ARCH1.0–1.4, não status vigente |
| docs/UX36_AUTOSAVE_HARDENING.md | ddeb78750d7873cdb9645f70f63cbdb455642761 | dirty, fingerprint de falha, opt-out; QA autenticado distinto |
| docs/UX75_PRIVATE_CLOUD_FIRST_SAVE.md | bb2b070b9c59ee3a86876affc0d8bec9042d2d6d | GCS principal, publicação pública separada, migração |
| docs/UX_3_6_PRIVATE_CONTINUITY_PROMPT.md | 713326d58de0fb87ca6095cd771a4eec8a987b92 | proposta de segurança e configuração, não prova configuração |
| docs/ux122_continuity.md | c45945b00ee41aefda54e0ca65160f5b4e52c7cc | confirmação, navegação e limites de QA |
| docs/prompts/UX52_SIDEBAR_GOOGLE_ACCOUNT.md | 421f3058c5ceda1af2863050f2e169182b42ab22 | especificação de conta, não boundary por si |
| docs/ARCH13_CI_CONTRACTS.md | 7e8783bcb880c36f450e34e48bc9b09e3819bd92 | números e comandos históricos, comparar workflow atual |
| docs/archive/PROMPT_SINCRONIZACAO_DRIVE.md | 2c4f3de3e5332e6febdd23a7b8cbb4f880976066 | intenção inicial read-only, não repetir IDs nem inferir autoridade sobre TripPlan |

### Regras rastreadas (evidência dirigida, não avaliação independente)

- A1.1: app.py 74–81, 132–148, 330: recuperação legada, restauração pendente e privada antes dos widgets, autosave privado, cache Drive TTL 300 s e sidebar. Ainda mapear exceções de bootstrap e despacho. ARCH11 descreve projeções defensivas e preenchimento de chaves ausentes; conferir implementação integral de bootstrap e commit.
- A2.2: continuity_archive_model.py 26–44, 87–166, 185–204: schema 2, aceita v1 sem adoções financeiras e normaliza com defaults, exige seção financeira em v2; storage local_file_only é formato do arquivo inclusive quando usado pelo GCS, não prova localidade física. Limite 450000 bytes e até 12 estudos + rascunhos combinados. Valida TripPlan, contexto, estudos, calendário, favoritos, wishlist, grupos e adoções financeiras. Fingerprint de decisões exclui exported_at e continuation; hash é detector de mudança, não assinatura ou autorização.
- A2.3: continuity_archive_model.py 224–297: prévia distingue identidade/revisão e diferenças auxiliares; confirmação rejeita prévia obsoleta e arquivo trocado; mesmo ID alterado avança revisão acima de ambas. continuity_ui.py 46–110 aplica recuperação manual antes de widgets e desativa autosaves; 166–220 só tenta recuperação privada inicial sem recuperação local/alteração local marcada; snapshot GitHub e geração GCS separados. Falta verificar reset/logout e migração em todos consumidores.
- A2.4/A3.3: private_continuity_store.py 31–112: chave por hash do e-mail normalizado, não um mecanismo de autorização; metadados 404 significam objeto ausente, leitura de conteúdo fixada à geração, 404/412 nessa leitura significam conflito. Escrita com geração esperada ou 0 para criar; 409/412 conflito; confirmação exige geração retornada. Configuração sintática não comprova bucket privado/IAM efetivos. continuity_ui.py 121–132 exige owner verificado antes de construir store; 230–249 bloqueia escrita quando leitura financeira falhou, confirma geração positiva e atualiza fingerprints apenas após resposta; 252–282 evita repetir falha idêntica em reruns e mantém alterações pendentes; 285–320 erro/conflito precede hash coincidente, sucesso exige disponibilidade e geração/fingerprint. Salvo público não prova salvo privado.
- A3.1/A3.4: advisor_auth.py 13–34 exige login explícito, issuer Google, e-mail verificado, endereço correspondente (normalizado) e expiração superior ao relógio +30s. travel_advisor_ui.py 98–131 exige configuração, token, owner e reconhecimento explícito da visibilidade pública antes de _secure_save. trip_plan_repository.py 17–19 valida ID do caminho; 123–157 valida plano/guard público, SHA esperado, revisão estritamente maior para atualização e trata conflitos HTTP; não fornece autorização por si. Não abrir arquivos de planos públicos para esta auditoria. Guard é mínimo, não garantia de anonimato/remoção de histórico.

### Testes localizados e amostra de asserções revisadas

| Teste | Blob SHA | Verificação |
|---|---|---|
| tests/test_advisor_auth.py | 0ac7335935e72805fbe13aa4a347f72d6f9a4420 | 12–31: issuer, proprietário, verificação, expiração e login rejeitados quando inválidos |
| tests/test_ux36_private_continuity.py | 20c2e317ee7de4f3aae7658c0adec0baba6aab42 | 13–97: mocks de credenciais/HTTP; chave sem e-mail, geração 0/42, leitura 9, conflito e falha explícita; 102–130 fingerprint/status |
| tests/test_ux122_continuity.py | 68be6aeb06e2c401870e7e87d2bcbc1c18cea1d2 | 31–124: roundtrip simulado, grupos/wishlist, geração inválida, restore local e opt-out, erro precede sucesso, um save sem duplicação |
| tests/test_plan_reconciliation.py | ee487372b67e3b937541f0f232213c831b7f91d4 | 18–89: cópias intactas, revisão aumenta, IDs distintos rejeitados, SHA rechecado, conflito não é sucesso |
| tests/test_trip_plan_restore.py | b0a3c3e056502ab1b5fe81c79864691bfa040f80 | 10–69: definições de ordenação, bootstrap legado e ausência de leitura sem owner; asserções ainda a revisar |
| tests/test_fin06b1_financial_continuity.py | 586a5412018def0951ec6dcc765a185cffa94df5 | 52–322: definições de roundtrip, migração, stale, falha de leitura e escopo; asserções ainda a revisar |
| tests/test_arch11_plan_read_models.py | 29990d89dfaaff45b8bb582cef66260803124885 | 15–88: definições de defesa, drift e revisão; asserções ainda a revisar |
| tests/test_planning_store.py | 63227fd4f879d832c80f4d3219567f34ff06a401 | 10–57: definições de revisão, sincronização e ausência de confirmação silenciosa; asserções ainda a revisar |
| tests/test_drive_sync.py | 130f9f4ecdfc05addd58db239daf9fd09457a132 | 5–16: definições de parsing; asserções ainda a revisar |
| tests/test_drive_sync_v03.py | a1d5fe3a1104b4774346cd8084c95bba366d451e | 6–38: definições de decisão explícita, premissas, alteração sem recálculo; asserções ainda a revisar |
| tests/test_ux52_sidebar_google_account.py | c1e1ebc5a335f74817bc3421e20ec7664bd4ec60 | 26–67: definições de estado fail closed, render sem secrets; asserções ainda a revisar |

Nenhum teste executado neste incremento; nenhum acesso a bucket, Drive ou plano privado. A1/A4/A5 e A3.2 ainda requerem leitura dirigida, inclusive workflow e alcance/imports; não congelar gabarito/medição antes de fechar lacunas. Não tratar as 11 definições de arquivo de teste como 11 suítes aprovadas. As garantias de configuração real, concorrência E2E autenticada e aparência não foram avaliadas.

## Incremento 3 — arquitetura, integrações e limites de identidade

Referência funcional inalterada. Revisados os seguintes trechos e asserções; não são execução de testes.

- **A1.1–3:** app.py 70–132 inicializa recuperação legada GitHub, bootstrap TripPlan, sincroniza identidade REC03A, aplica restauração manual e privada, protege revisão de comparação, restaura controles e aplica handoffs antes de criar widgets. A exploração global permanece distinta do plano. Flags antigas de autosave público são descartadas (129–131). planning_session.py 17–70 só inicializa chaves legadas ausentes no bootstrap; _commit de plano alterado reconcilia agrupamentos/tarifas, atualiza projeções e controles pertinentes, invalida propostas e marca alterações locais/privadas; não enfileira publicação. planning_store.py 14–76 é puro, valida legado e mudanças permitidas, rejeita novos conflitos de agenda e não incrementa revisão para delta vazio. Testes ARCH11 (15–88) e planning_store (10–55) verificam cópias defensivas, drift diagnóstico, controles existentes, revisão e status sem sucesso falso. A regra de negócio detalhada permanece no PLANNING_CONTRACT.
- **A2.1/A3.2:** travel_advisor_ui.py 33–96: restauração GitHub pendente é aplicada primeiro; bootstrap remoto de plano legado exige owner/token e ausência de advisor_plan. Não descrever esta rotina como isolamento por conta completo: o ramo pendente não repete a checagem de owner na própria função. Investigar consumidores e momento de staging antes de julgar a segurança. continuity_ui.py 46–115: restauração manual vincula a identidade e fingerprints, prepara rascunhos de calendário e dados financeiros antes de alterar sessão; remove confirmação pública, mantém recuperação local/dirty, desativa autosaves e invalida contexto de recomendação/planejamento. rec03a_session.py (blob 6c60e003041be5e271fa5e007b2db81d2c334a46), 19–76: token efêmero por estado e hash de subject/email quando aplicável; sync_identity limpa chaves ux36_ (exceto dirty), toggle, escopos, handoffs e contextos financeiros de sessão enumerados quando identidade muda. Não é limpeza integral de advisor_plan, de todo estado privado ou de snapshots GitHub; não afirmar isolamento E2E de contas nem suporte a múltiplos roteiros. Registrar análise de fronteira sem declarar vulnerabilidade explorável ou corrigir código neste PR. Sidebar (21–103) classifica conta e renderiza login/logout; não substitui autorização de writes; logs de erro de status usam classe da exceção. Testes UX52 (26–63) cobrem classificação e AppTest sem configuração, não troca real de conta autenticada.
- **A2.2–4:** FIN06B1 (52–159) confirma via asserções roundtrip de quatro categorias financeiras de entrada, não valores calculados nem identidade de fixture; escopo incompatível preservado para revisão, não ativado; v1 normalizado para v2 com seção vazia e remoções visíveis em prévia; falha de leitura bloqueia write posterior. UX36 retry/UX75 reforçam opt-in, manutenção de dirty, não duplicação por rerun e ausência de autosave público.
- **A4.1–2/A4.4:** app.py 133–169 começa com snapshot local, cache Drive TTL 300s; substitui apenas se fonte correspondente declara live; total/partial/snapshot dependem das três fontes. Sincronização não é data de modificação da fonte (343–345) e não altera TripPlan. drive_sync.py 115–162 recalcula XLSM a partir de premissas, reporta cache ausente/divergente (limiar 0,10 BRL), rejeita premissas críticas/layout incompatível; não cristalizar valores de cenário ou datas históricas em contrato técnico. 178–229: D-004 explicitamente aprovado afeta apresentação do mapa, não adoção do plano; Google Drive v3 usa escopo read-only, GET/export, metadados de fonte e fallback por seção em falha; não registrar segredos nem URLs de erro. Teste drive_sync_v03 (6–37) verifica decisões explícitas, mapa não mutado, parsing e recálculo com cache desatualizado; não comprova acesso real.
- **A4.3:** commons_client.py 16–59, 67–90: valida HTTPS e hosts autorizados, sem credenciais/porta fora de 443; exige autor e licença reconhecida CC BY/BY-SA ou domínio público conforme regras da implementação, URL de imagem válida; metadados ausentes/invalidos retornam None. Busca com timeout, falhas tratadas por fetch_photo; data16_commons_photo_model.py reexporta funções, não é segunda autoridade. Testes de fotos UX501 (34–186) localizados: créditos/licenças, falha parcial, ausência de fallback não verificado e AppTest sem alteração do plano. Ainda rastrear cache e fallback no consumidor efetivo antes de fixar duração/ordem de fallback.
- **A5:** workflow .github/workflows/validate.yml (blob 53f1e6017e2a8f7b7504dc6409eca91e260ef0d8), 1–85: Python 3.11, pip check, compileall, contratos de dados, alcance de módulos e quatro shards; validate requer sucesso dos checks/shards e receipts de cobertura exata. tools/audit_root_module_reachability.py (07e979773de9a85f892417ed46d966ea6776b165), 1–85: imports AST inclusive internos às funções, dinâmicos literais; raízes app.py/scripts/tools, não testes; ALLOWLIST vazio; alcance não certifica utilidade de ferramenta nem import não literal. tools/run_test_shards.py (7eb06228f5c23165239ba01c7dde8674ce5fc465), 60–142: localizar discovery/run/verify; completar verificação de casos de erro/skip, sem interpretar CI histórica como execução atual.

### Testes complementares

| Arquivo | Blob SHA | Evidência localizada |
|---|---|---|
| tests/test_ux36_autosave_retry.py | 8a5d51520e172983f5d7ade3ee5e0b3b6bc495d1 | 24–65: falha, retry em mudança, opt-out e confirmação |
| tests/test_ux75_private_cloud_first.py | 265015235318fd9af39c2bd54d1a48037ce39a64 | 11–105: save privado, conflito, indisponibilidade e não fila pública |
| tests/test_public_save_diagnostics.py | 61025d824257b54300a38e010ddb23502155a8f9 | 19–87: guard, SHA/revisão, HTTP 409/412/422; asserções integrais pendentes |
| tests/test_destination_photos_ux501.py | 9615e746cdb08179acb2fef507f18a85fd60bcc1 | 34–186: proveniência e ausência de fallback inseguro |
| tests/test_ci01a_sharding.py | 5f8fbcab9f5786df5d4f2f43feb5acdfbb9c94f5 | 7–34: partição determinística e receipts, incluindo skip |
| tests/test_rec03a_startup_isolation.py | 25420dd6ca868be33311af7563c278e78e000f91 | 10–23: recuperação de builder incompatível, não prova isolamento de identidade |

### Lacunas restantes antes de fechar Gate A

Confirmar consumidores do cache de fotos, testes específicos de sync_identity e guards da recuperação pública pendente, verificação de receipts e dependências das fontes históricas. A distinção entre identidade e isolamento total deve permanecer no gabarito. Depois executar medição pré por tarefa com intervalos/bytes registrados; não transformar triagem em medição comparativa. Nenhum código, segredo ou dado de plano pessoal acessado ou alterado; somente leitura de código, testes e documentação. CI final não executada/confirmada.

## Incremento 4 — verificações residuais e protocolo PRE

- A3.2: REC03A testes 42–65 preservam TripPlan, wishlist, favoritos e dirty na troca de identidade; 694–720 exigem reconfirmação de escopo. REC03B 105–109 limpa contexto/escopo. Não prometer isolamento integral. Os call sites de _stage_plan_restore (travel_advisor_ui 453, 578, 595) estão no ramo autenticado com aceite público iniciado em 377–409; consumo pendente (60–65) não revalida identidade por si. Limite a registrar, não exploração comprovada; possível revisão funcional separada. Teste trip_plan_restore 37–69 verifica bootstrap e ausência de leitura sem owner, não troca de identidade durante staging. Public_save_diagnostics 19–84 verifica guard, SHA/revisão, conflitos e 422 distinto.
- A4.3: ux501_destination_discovery_ui 33–67, ux501_destination_photo_service 86–187 e ux100_base_card_photos 17–34 distinguem mídia local/editorial e busca online somente para elegíveis sem cobertura, lotes até 25; cache visível por (ID,nome), sucesso sem expiração no cache de processo, falha TTL 300s. Base cards usam local → curada → catálogo; cache distinto. Licença/URL válidas não garantem disponibilidade ou identidade.
- A5.3: tools/run_test_shards.py 98–120 exige quatro receipts únicos, discovery idêntico e não vazio, sucesso, started/assigned iguais, cada teste contabilizado uma vez, cobertura global e reporte de skips; skip não implica execução do corpo.
- A5.1/4: AGENT_3_UX permanece histórico; ARCH-A supersede decisão sobre cache ARCH14. Nenhuma exclusão; varredura global de dependências é tarefa E.

Gabarito congelado: 20 critérios A1–A5 do prompt; A3.2 interpretado estritamente segundo limite de isolamento acima, A4.3 conforme cache por consumidor, A5.3 inclui skips. Rastreabilidade dirigida dos incrementos 2–4, não avaliação independente.

### Baseline PRE — protocolo

Ref funcional `ec261eaa8fd7d4967c9727f0aadb8e8ebb68495d`. Releitura dirigida de fontes reais; contagem UTF-8 da seleção de conteúdo retornado pelo GitHub, intervalos inclusivos 1-based, trechos unidos por LF sem acrescentar LF final; integral preserva conteúdo retornado. Repetições entre tarefas contabilizadas. Arquivos completos foram recuperados e recortes calculados sobre eles; não medir transferência, consumo efetivo de tokens ou performance. AGENTS em todas tarefas; índice/histórico por pertinência; FIN/PLANNING onde usados deverão ser mantidos no pós, assim como todos os registros de código/teste e seus bytes. Medir roteamento e seção canônica por tarefa com o mesmo método. Não incluir logs históricos volumosos artificialmente. Não atribuir nota independente. Medição em lotes menores por limite de chamadas; tabela de cada tarefa é parcial até reunir as cinco.

### PRE A1 — arquitetura e autoridade

Docs 14875; código 13576; testes 6108; total 34559 bytes; 12 seleções.

| Tipo | Caminho | Intervalo | Blob SHA | Bytes |
|---|---|---|---|---:|
| doc | AGENTS.md | integral | 13b9e31cc72ce388439a74eef82803de23e2c84f | 3412 |
| doc | docs/INDEX_VIGENTE_HISTORICO.md | 39–63 | 49e6fbeb5ee0206100aed8b971aa063f1f7355b5 | 4235 |
| doc | docs/ARCH11_TRIPPLAN_PROJECTIONS.md | integral | 953eafbb03741fe40a89edc32e31636cce215a30 | 956 |
| doc | docs/ARCH_STABILIZATION_PLAN.md | 5–23 | 5788ac75ae46de256782e05577ba991376ebb4a1 | 2651 |
| doc | docs/PLANNING_CONTRACT.md | 55–65 | b900b39dddef45e7239fa89744bc8a8e37bfc597 | 3621 |
| code | app.py | 70–132 | c3ffeae46310841767614a0061ac6aaa8ca16e48 | 3940 |
| code | planning_session.py | 17–71 | 29cf718e5c3633dc041fb75dbcd7efb903dc7027 | 2771 |
| code | planning_store.py | 14–76 | 4cdaac7b245ab962b764dee6489e7820b8aaa29e | 3771 |
| code | plan_read_models.py | integral | 000456806dc0ec4fb8bf7ece32fde2892f310a39 | 2006 |
| code | planning_session.py | 118–142 | 29cf718e5c3633dc041fb75dbcd7efb903dc7027 | 1088 |
| test | tests/test_arch11_plan_read_models.py | 15–88 | 29990d89dfaaff45b8bb582cef66260803124885 | 3695 |
| test | tests/test_planning_store.py | 10–55 | 63227fd4f879d832c80f4d3219567f34ff06a401 | 2413 |

### PRE A2 — continuidade e restauração

Docs 21199; código 27231; testes 14808; total 63238 bytes; 17 seleções.

| Tipo | Caminho | Intervalo | Blob SHA | Bytes |
|---|---|---|---|---:|
| doc | AGENTS.md | integral | 13b9e31cc72ce388439a74eef82803de23e2c84f | 3412 |
| doc | docs/INDEX_VIGENTE_HISTORICO.md | 39–63 | 49e6fbeb5ee0206100aed8b971aa063f1f7355b5 | 4235 |
| doc | docs/UX75_PRIVATE_CLOUD_FIRST_SAVE.md | integral | bb2b070b9c59ee3a86876affc0d8bec9042d2d6d | 3769 |
| doc | docs/ux122_continuity.md | integral | c45945b00ee41aefda54e0ca65160f5b4e52c7cc | 2121 |
| doc | docs/UX36_AUTOSAVE_HARDENING.md | integral | ddeb78750d7873cdb9645f70f63cbdb455642761 | 900 |
| doc | docs/UX_3_6_PRIVATE_CONTINUITY_PROMPT.md | 3–16 | 713326d58de0fb87ca6095cd771a4eec8a987b92 | 1685 |
| doc | docs/PLANNING_CONTRACT.md | 55–65 | b900b39dddef45e7239fa89744bc8a8e37bfc597 | 3621 |
| doc | docs/FINANCIAL_CONTRACT.md | 69–71 | 25afbb892ddf9cf3f0fe91131ca5e92626c46a79 | 1456 |
| code | continuity_archive_model.py | 26–44 | c9a02fbd414f2bc118931a933ad088920f121a12 | 716 |
| code | continuity_archive_model.py | 87–204 | c9a02fbd414f2bc118931a933ad088920f121a12 | 5932 |
| code | continuity_archive_model.py | 224–297 | c9a02fbd414f2bc118931a933ad088920f121a12 | 4306 |
| code | continuity_ui.py | 46–115 | 2226d0bdb3af4aab7417868cd5e7ca06c0b156f2 | 4004 |
| code | continuity_ui.py | 121–320 | 2226d0bdb3af4aab7417868cd5e7ca06c0b156f2 | 10185 |
| code | planning_status.py | 1–29 | d32336d5fbd8211b5880de06df00f089a25a2927 | 2088 |
| test | tests/test_ux122_continuity.py | 31–124 | 68be6aeb06e2c401870e7e87d2bcbc1c18cea1d2 | 6468 |
| test | tests/test_fin06b1_financial_continuity.py | 66–159 | 586a5412018def0951ec6dcc765a185cffa94df5 | 6188 |
| test | tests/test_ux36_autosave_retry.py | 24–65 | 8a5d51520e172983f5d7ade3ee5e0b3b6bc495d1 | 2152 |

### PRE A3 — identidade, concorrência e publicação (docs/código)

Docs 16657; código 43500; 18 seleções. Testes no lote complementar.

| Tipo | Caminho | Intervalo | Blob SHA | Bytes |
|---|---|---|---|---:|
| doc | AGENTS.md | integral | 13b9e31cc72ce388439a74eef82803de23e2c84f | 3412 |
| doc | docs/INDEX_VIGENTE_HISTORICO.md | 24–28 | 49e6fbeb5ee0206100aed8b971aa063f1f7355b5 | 962 |
| doc | docs/UX_3_6_PRIVATE_CONTINUITY_PROMPT.md | integral | 713326d58de0fb87ca6095cd771a4eec8a987b92 | 3546 |
| doc | docs/prompts/UX52_SIDEBAR_GOOGLE_ACCOUNT.md | integral | 421f3058c5ceda1af2863050f2e169182b42ab22 | 2847 |
| doc | docs/UX75_PRIVATE_CLOUD_FIRST_SAVE.md | integral | bb2b070b9c59ee3a86876affc0d8bec9042d2d6d | 3769 |
| doc | docs/ux122_continuity.md | integral | c45945b00ee41aefda54e0ca65160f5b4e52c7cc | 2121 |
| code | advisor_auth.py | integral | 41448b745cbce10400b335ba3798823034edbecf | 1371 |
| code | sidebar_account_ui.py | 21–103 | 4133e7e89563eac5e1d81344613e70a5e9e90df7 | 3670 |
| code | rec03a_session.py | 19–76 | 6c60e003041be5e271fa5e007b2db81d2c334a46 | 3125 |
| code | app.py | 72–81 | c3ffeae46310841767614a0061ac6aaa8ca16e48 | 583 |
| code | travel_advisor_ui.py | 33–148 | 1a2dd9a694d78057582acd0b05844d00bd9e1105 | 5522 |
| code | travel_advisor_ui.py | 377–456 | 1a2dd9a694d78057582acd0b05844d00bd9e1105 | 5924 |
| code | travel_advisor_ui.py | 567–600 | 1a2dd9a694d78057582acd0b05844d00bd9e1105 | 2456 |
| code | private_continuity_store.py | integral | a4395ff3faaf2fe232c66b4c28d1c0fbbec54f6e | 5277 |
| code | public_plan_safety.py | integral | 8c86aa42816d2bc51a97f0300f10db838baf547a | 1388 |
| code | trip_plan_repository.py | 123–157 | 4b1f9fc334100b794e2bd45eab3f567085a53aed | 1987 |
| code | continuity_ui.py | 46–115 | 2226d0bdb3af4aab7417868cd5e7ca06c0b156f2 | 4004 |
| code | continuity_ui.py | 166–320 | 2226d0bdb3af4aab7417868cd5e7ca06c0b156f2 | 8193 |

### PRE A3 — testes complementares

Testes 21894; total A3 82051 bytes; 25 seleções no conjunto A3.

| Tipo | Caminho | Intervalo | Blob SHA | Bytes |
|---|---|---|---|---:|
| test | tests/test_advisor_auth.py | integral | 0ac7335935e72805fbe13aa4a347f72d6f9a4420 | 1843 |
| test | tests/test_ux36_private_continuity.py | 13–97 | 20c2e317ee7de4f3aae7658c0adec0baba6aab42 | 4755 |
| test | tests/test_rec03a_suggestions.py | 42–65 | 76a7b393a94bc58b42dbfdbb22c5675bcd671268 | 1321 |
| test | tests/test_public_save_diagnostics.py | 19–84 | 61025d824257b54300a38e010ddb23502155a8f9 | 3619 |
| test | tests/test_ux75_private_cloud_first.py | 11–105 | 265015235318fd9af39c2bd54d1a48037ce39a64 | 4822 |
| test | tests/test_trip_plan_restore.py | 37–69 | b0a3c3e056502ab1b5fe81c79864691bfa040f80 | 1855 |
| test | tests/test_plan_reconciliation.py | 18–89 | ee487372b67e3b937541f0f232213c831b7f91d4 | 3679 |

### PRE A4 — integrações externas, falhas e mídia

Docs 16651; código 20832; testes 6005; total 43488 bytes; 15 seleções.

| Tipo | Caminho | Intervalo | Blob SHA | Bytes |
|---|---|---|---|---:|
| doc | AGENTS.md | integral | 13b9e31cc72ce388439a74eef82803de23e2c84f | 3412 |
| doc | docs/INDEX_VIGENTE_HISTORICO.md | 39–63 | 49e6fbeb5ee0206100aed8b971aa063f1f7355b5 | 4235 |
| doc | README.md | 24–58 | 70b61c93b13e16e5e13a9c126937927bcf2123cc | 3302 |
| doc | docs/archive/PROMPT_SINCRONIZACAO_DRIVE.md | 9–29 | 2c4f3de3e5332e6febdd23a7b8cbb4f880976066 | 2062 |
| doc | docs/FINANCIAL_CONTRACT.md | 17–29 | 25afbb892ddf9cf3f0fe91131ca5e92626c46a79 | 3640 |
| code | app.py | 133–169 | c3ffeae46310841767614a0061ac6aaa8ca16e48 | 1621 |
| code | drive_sync.py | 115–162 | b6c575b64c514a3fc1f670c69297dc6bc7e9f747 | 2752 |
| code | drive_sync.py | 178–229 | b6c575b64c514a3fc1f670c69297dc6bc7e9f747 | 3251 |
| code | commons_client.py | integral | c071379bbd662901d87448626653925e13322db5 | 3815 |
| code | destination_photo_assets.py | 13–78 | f482849ab2a23ed8914a7a3cc952b1dba38b8f4e | 2740 |
| code | ux501_destination_discovery_ui.py | 33–67 | 37864ae08d0cc5d8a9c47aeaaf45de755c6e4d39 | 1619 |
| code | ux501_destination_photo_service.py | 86–187 | cac96cb6495d3f659e8141f7d697fe1917d8693a | 4275 |
| code | ux100_base_card_photos.py | 17–34 | 9b2ba091a03cd9ea82450eab8b202a81b6813c06 | 759 |
| test | tests/test_drive_sync_v03.py | integral | a1d5fe3a1104b4774346cd8084c95bba366d451e | 2312 |
| test | tests/test_destination_photos_ux501.py | 125–186 | 9615e746cdb08179acb2fef507f18a85fd60bcc1 | 3693 |

### PRE A5 — arquitetura histórica, ferramentas e CI

Docs 17726; código 9545; testes 4449; total 31720 bytes; 13 seleções.

| Tipo | Caminho | Intervalo | Blob SHA | Bytes |
|---|---|---|---|---:|
| doc | AGENTS.md | integral | 13b9e31cc72ce388439a74eef82803de23e2c84f | 3412 |
| doc | docs/INDEX_VIGENTE_HISTORICO.md | 58–75 | 49e6fbeb5ee0206100aed8b971aa063f1f7355b5 | 2106 |
| doc | docs/ARCH_STABILIZATION_PLAN.md | 5–23 | 5788ac75ae46de256782e05577ba991376ebb4a1 | 2651 |
| doc | docs/ARCH13_CI_CONTRACTS.md | integral | 7e8783bcb880c36f450e34e48bc9b09e3819bd92 | 1681 |
| doc | docs/ARCH15E_ORPHAN_MODULES_AUDIT.md | 1–22 | 25dfbf8b5e1db71de916fbd75f7cf7d2f209ee23 | 2828 |
| doc | docs/ARCH15E_ORPHAN_MODULES_AUDIT.md | 145–152 | 25dfbf8b5e1db71de916fbd75f7cf7d2f209ee23 | 1632 |
| doc | docs/AGENT_3_UX.md | integral | 5775e9b08982f95d3bec4a0f94c816e81803c440 | 1295 |
| doc | docs/ux122_continuity.md | integral | c45945b00ee41aefda54e0ca65160f5b4e52c7cc | 2121 |
| code | .github/workflows/validate.yml | integral | 53f1e6017e2a8f7b7504dc6409eca91e260ef0d8 | 2788 |
| code | tools/audit_root_module_reachability.py | integral | 07e979773de9a85f892417ed46d966ea6776b165 | 3583 |
| code | tools/run_test_shards.py | 60–120 | 7eb06228f5c23165239ba01c7dde8674ce5fc465 | 3174 |
| test | tests/test_ci01a_sharding.py | integral | 5f8fbcab9f5786df5d4f2f43feb5acdfbb9c94f5 | 1849 |
| test | tests/test_arch11_plan_read_models.py | 39–88 | 29990d89dfaaff45b8bb582cef66260803124885 | 2600 |

### PRE — resumo congelado

| Tarefa | Docs (bytes) | Código | Testes | Total | Seleções |
|---|---:|---:|---:|---:|---:|
| A1 | 14875 | 13576 | 6108 | 34559 | 12 |
| A2 | 21199 | 27231 | 14808 | 63238 | 17 |
| A3 | 16657 | 43500 | 21894 | 82051 | 25 |
| A4 | 16651 | 20832 | 6005 | 43488 | 15 |
| A5 | 17726 | 9545 | 4449 | 31720 | 13 |
| Total | 87108 | 114684 | 53264 | 255056 | 82 |

Cinco tarefas medidas; todos os recortes resolvidos na ref congelada. Gabarito dirigido, não avaliação cega. Próximo gate: contrato candidato, replay pós com código/testes invariantes, equivalência e revisão de roteamento. Nenhuma exclusão ou alteração funcional.

## Incremento 5 — candidato técnico e paridade dirigida inicial

Candidato [ARCHITECTURE_CONTRACT.md](../ARCHITECTURE_CONTRACT.md), blob `6592f8a2fa2e97e2979172dfa4a95f0d79f24167`, revisão 533cbbc14f1a00d27c93b5f028031bff2ccc3d98. Uma única página, cinco seções selecionáveis. Conferidos 54 links locais/internos (5 âncoras) na árvore candidata sem ausências (antes da correção textual de ponteiros, que não mudou links). Complemento de leitura durante redação: draft_plan_store.py (blob 4389377e6c6c2353a0258081b7683c566ee88d65), destination_photo_assets.py 79–98, financial_adoption_archive.py 279–340 (validação de ponteiros de cotação privada), public_plan_safety.py 21–30; estes acessos suplementares são investigação, fora do proxy PRE/POST congelado. Não transformar a métrica em custo integral de execução. Cotações privadas materializadas e ponteiros persistidos são distintos.

### Checklist dirigido de conteúdo (não aprovação independente)

| Critério | Candidato | Evidência de controle / limite |
|---|---|---|
| A1.1 | A1 Composição | app.py 70–132, imports e despacho; índice ARCH12; sem nova camada |
| A1.2 | A1 Autoridade | planning_session.bootstrap, planning_store, plan_read_models; ARCH11 |
| A1.3 | A1 Mutação | _commit, change_plan, PLANNING P3–P5, no-op/revisão e dirty |
| A1.4 | A1 Fronteiras/A5 | projeções, fachada routes7, alcance AST não prova utilidade |
| A2.1 | A2 Estados distintos | planning_status, continuity_ui, draft_plan_store, publicação separada |
| A2.2 | A2 Arquivo | schema 2/v1, limites, validações, sidecars e ponteiros financeiros; sem prometer criptografia |
| A2.3 | A2 Recuperação | preview/confirm_restore, apply_pending_restore, restore_private_on_start |
| A2.4 | A2 Confirmação/A3 GCS | geração positiva, fingerprint, status e falha de leitura |
| A3.1 | A3 Autorização | advisor_auth, sidebar, _owner_signed_in, _private_store |
| A3.2 | A3 Troca de identidade | sync_identity, staging e recuperação legada; limite de isolamento explícito |
| A3.3 | A3 GCS privado | ifGenerationMatch, conflito, opt-in, retry e confirmação |
| A3.4 | A3 GitHub público | _secure_save, guard público, repo SHA/revisão, exposição residual |
| A4.1 | A4 Drive | scope read-only, GET/export, snapshot por fonte, sem writeback |
| A4.2 | A4 Planilha | model_budget, cache divergente, D-004 mapa não TripPlan, FIN |
| A4.3 | A4 Mídia | Commons, licenças, bytes locais e políticas distintas de cache |
| A4.4 | A4 Falhas e testes | fonte/modified_at, ausência/fallback, mocks não E2E |
| A5.1 | A5 Impacto | autoridade, compatibilidade, ARCH-A e protótipo removido |
| A5.2 | A5 Impacto/Alcance | consumidores, sidecars, privacidade, fixtures, imports dinâmicos |
| A5.3 | A5 Alcance e CI | workflow atual, quatro shards/receipts e skips, limitações |
| A5.4 | A5 Review | paridade, riscos, histórico, CI e aceite separado |

20/20 itens com conteúdo localizado por leitura dirigida; não é pontuação de agente independente nem parecer formal. Revisão semântica adicional, validação da árvore e CI permanecem obrigatórias.

### Medição POST projetada (antes de alterar roteamento)

Mesmo código e testes da PRE; por tarefa, AGENTS projetado com um único parágrafo candidato (3776 bytes), cabeçalho/mapa do contrato linhas 1–16 (1714 bytes), apenas seção relevante e trechos FIN/PLANNING mantidos. O índice não é necessário quando AGENTS roteia diretamente. Não remover fonte histórica: pode ser consultada quando a tarefa requer proveniência ou divergência. As cinco seleções de seções não são leitura integral do candidato a cada tarefa.

| Tarefa | Linhas seção | FIN/PLANNING fixos (bytes) | Docs PRE | Docs POST projetado |
|---|---|---:|---:|---:|
| A1 | 17–26 | 3621 | 14875 | 11546 |
| A2 | 27–36 | 5077 | 21199 | 14227 |
| A3 | 37–46 | 0 | 16657 | 9546 |
| A4 | 47–56 | 3640 | 16651 | 12303 |
| A5 | 57–64 | 0 | 17726 | 7898 |
| Total | | 12338 | 87108 | 55520 |

Redução documental projetada 36,26%; total controlado 255056 → 223468 bytes (12,38%), mantendo 114684 código + 53264 testes. Não medir transferência, tokens ou latência. O roteamento real precisa ser versionado e medido novamente; candidato ainda não aprovado.

### POST com roteamento candidato versionado

AGENTS blob `c2396221eafe6c43a5fb11f64882df35ce55a365`, 3776 bytes, confirma exatamente o tamanho projetado; contrato blob `6592f8a2fa2e97e2979172dfa4a95f0d79f24167`, 17451 bytes integrais; seções e fontes FIN/PLANNING inalteradas em relação à medição acima. Índice candidato blob `c91e9bfc43ca5d6214b799c8143a1e753ca91237`, aponta para o documento com estado em revisão; nenhum acesso adicional ao índice necessário neste replay dirigido. Total documental confirmado 55520 bytes, redução de 31588 (36,26%); total controlado 223468, redução de 31588 (12,38%). Todos os registros code/test congelados preservados byte a byte pela identidade dos blobs. Se a tarefa exigir contexto histórico, complementar explicitamente; não afirmar substituição integral de todos os documentos.

Verificação de árvore no commit 011fcf02b7dd3fde2ce899857a332469adeacc9e: 1902 → 1905 blobs, nenhuma remoção, AGENTS/índice modificados, três adições Markdown (prompt, auditoria, contrato), zero mudança não Markdown; ambas árvores não truncadas. 54 links do contrato, 5 âncoras, zero ausências. Main alinhada (behind=0) na consulta. Nenhum teste executado localmente ou acesso a dados privados. Próximo gate: review formal por severidade, revisar nuances e concorrência, revalidar métrica/links/árvore após eventuais correções e CI do HEAD final. Não promover candidato nem mergear sem aceite.

## Review formal DOC02D1 — 16/12/2026

Revisão dirigida do candidato contra produtores/asserções registrados e releitura de continuidade, financeiro, rascunhos, GCS e reconciliação. Escopo documental, não auditoria de segurança em produção; não certifica toda referência histórica ou teste autenticado. Parecer favorável condicionado à CI do HEAD final e aceite explícito.

| Severidade / situação | Achado | Tratamento |
|---|---|---|
| Média — corrigido | A2 não explicitava que restore manual invalida todos os ponteiros de cotação privada recuperados, distinto do restore GCS inicial | financial_adoption_archive.py 332–345: registrar proteção contra reativação; FIN rege leitura autoritativa |
| Média — corrigido | Fingerprint de sidecars no modelo puro condicionado ao current_archive da prévia; status privado exige também marcador explícito de sucesso | continuity_archive_model.py 224–297; continuity_ui.py 285–320; precisão de guard e geração |
| Baixa — corrigido | Escopo de draft, ausência de retry automático de restore, distinção de reconciliação e exposição de texto livre no backup | draft_plan_store.py 13–64, continuity_ui.py 166–228, plan_reconciliation.py 72–83; não prometer ausência automática de dados pessoais |
| Baixa — corrigido | Generalização de falhas de metadados GCS | private_continuity_store.py 58–112; não certificar tratamento universal de payload malformado |
| Risco residual — funcional separado | Invalidação de identidade é seletiva; consumo de restore público pendente não repete owner guard na própria rotina | A3 mantém limite explícito. Nenhum teste E2E autenticado; não alegar exploração nem correção funcional neste PR |

Correções commit 611b8e8ae79b5d5db82a22bb12af60ad5fbfd9de; contrato blob c71394592705587251caf6af60a6cee7a818f8b4 (18.327 bytes integrais). Os 20 critérios continuam rastreados; A2.2/A2.3/A2.4/A3.3/A3.4 refinados. Sem bloqueador documental identificado após as correções; nenhum achado crítico ou alto comprovado. Riscos de fronteira mantidos em vez de criar garantias fictícias.

Medição POST revisada, mesmos intervalos e fontes fixas: A1 11546, A2 14813, A3 9836, A4 12303, A5 7898 bytes documentais; total 56396 (−35,26% vs 87108). Contexto total 224344 (−12,04% vs 255056); preservar os 167948 bytes code/test invariantes. Preferir precisão ao ganho marginal. Método dirigido, não independente. 

Árvore candidata contra baseline: 1902→1905 blobs, apenas AGENTS/índice e três novos Markdown, zero exclusões e zero alterações não Markdown, árvores não truncadas. 54 links locais/internos (5 âncoras), zero ausências. Compare com main behind=0. PRs abertos #487/#367/#365/#287 consultados por lista de arquivos alterados, zero sobreposição literal nos cinco caminhos DOC02D1; sem afirmar ausência de impacto semântico futuro. UX134 ainda proposta, não suporte vigente.

Gate final: CI completa do HEAD que inclui este parecer, autorização explícita do mantenedor antes de promoção/merge. Não excluir histórico; não alegar execução local, configuração GCS ou QA visual real.

## Aceite e encerramento — 16/12/2026

CI 49891216497 no HEAD fab2cff14d6e32b854076e3d81d306d36ce93192: checks, shards 0–3 e validate concluídos com sucesso. Mantenedor autorizou explicitamente o merge. Contrato e índice promovidos; alteração exclusivamente de estado documental. Cabeçalho variou 77 bytes por tarefa, POST ajustado 56781 bytes documentais (redução 34.82%), total 224729 (redução 11.89%). CI do HEAD de encerramento obrigatória antes de integrar. Risco residual de identidade mantido; nenhuma alteração funcional ou exclusão.

### Sincronização pós-aceite

BASE04E integrada à main dc9a9bbee21d336cb904d0e6bb8707343f7dbc36 durante encerramento; merge de sincronização 9264982cb596c4953d63d38cee770387e6dac39f. Comparação de árvores completas não truncadas: 136 caminhos alterados pela main, nenhuma sobreposição com os cinco caminhos DOC02D1. O blob de tests/test_rec03a_suggestions.py mudou (76a7b393a94bc58b42dbfdbb22c5675bcd671268 → a635d8652bc5b4ffdbf94324b773c22121479d35), mas o trecho 42–65 selecionado na medição é byte a byte idêntico. Baseline e métricas permanecem válidas no escopo dirigido, sem atribuir mudanças BASE04E a DOC02D1. CI do novo HEAD necessária antes de merge.
