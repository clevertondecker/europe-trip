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
