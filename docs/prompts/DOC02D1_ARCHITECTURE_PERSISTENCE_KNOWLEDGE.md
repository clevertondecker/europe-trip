# DOC02D1 — Arquitetura, estado, persistência, integrações e privacidade

## Escopo e autoridade

Continuação do plano DOC02 (#484), DOC02C1 (#489) e DOC02C2 (#491), integrados. Baseline funcional congelada: `ec261eaa8fd7d4967c9727f0aadb8e8ebb68495d`. Atue como Staff Engineer Python/Streamlit: consolide conhecimento técnico vigente em fontes curtas, verificáveis e seletivas, não refatore o produto. Respeite AGENTS.md, índice vigente e contratos FIN/LOG/PLANNING. Código e testes integrados prevalecem sobre relatos antigos. Investigue divergências e proponha PR funcional separado quando necessário. Nenhuma exclusão, alteração de código/dado/teste/workflow, migração de schema, mudança de autenticação, configuração ou publicação de planos. Não abra dados pessoais, segredos ou arquivos privados; use código e fixtures sintéticas.

Concorrência inicial: BASE04E #487, REC12D4 #367, REC12D2 #365, UX134 #287. Revalidar estado, sobreposição e consumidores antes de cada gate; UX134 não representa suporte atual a múltiplos roteiros. D2 tratará navegação/padrões de UX e QA visual; D3 pesquisa/proveniência e qualidade/validação. D1 preserva fronteiras entre esses domínios sem duplicar seus contratos. Não iniciar E nem remover históricos.

## 1. Protocolo
- Reutilizar inventário DOC02A, ARCH15E/ARCH-A, README, AGENTS, índice, documentos ARCH/UX de continuidade e decisões relevantes. Localizar caminhos reais e estado integrado; não presumir implementação por título ou número de prompt.
- Congelar gabarito técnico e baseline dirigida antes de escrever contrato. Registrar fonte/commit/blob, intervalos lidos, consumidores/testes, bytes UTF-8 por acesso repetido por tarefa, omissões e ambiguidades. Separar documentação, código e testes; medir roteamento antes/depois com escopo funcional idêntico. Preferir avaliação independente quando disponível; caso contrário declarar método dirigido, sem alegar redução real de tokens/latência.
- Verificar cada critério por produtor e teste; explicitar evidência indireta, limites de CI e riscos. Não abrir credenciais, snapshots pessoais, nem usar serviço remoto autenticado para provar comportamento.
- Preferir uma única entrada canônica técnica ou ampliar documento existente quando suficiente; linkar regras FIN/LOG/PLANNING em vez de reescrever. Só adicionar roteamento curto ao índice e AGENTS após paridade e ganho demonstrados.

## 2. Gabarito inicial (5 tarefas, 20 critérios)

### A1 — Onde colocar uma mudança e como evitar duas autoridades?
1. Bootstrap, restauração pré-widget, sincronização Drive, callbacks e despacho de páginas em app.py; fronteiras reais das extrações ARCH12/ARCH15 e composição de UI, sem nova camada por estética.
2. TripPlan versionado como autoridade; planning_store puro e planning_session adaptador; plan_read_models snapshots defensivos, chaves legadas não autoridades nem caminhos alternativos de escrita.
3. Alteração explícita, revisão e validação, transições e efeitos de sessão, separar preview/proposta e commit; não confundir atualização de widget com adoção ou armazenamento remoto. Referenciar PLANNING_CONTRACT.
4. Loaders, projeções, caches e ferramentas offline: localizar produtor e consumidores; manter fachadas de compatibilidade, distinguir caches de autoridade; auditoria de alcance não prova ausência de uso dinâmico. Consultar ARCH-A e testes.

### A2 — O que é salvo e onde?
1. Distinguir plano ativo em sessão, rascunho, backup manual, estado privado persistido, eventual publicação pública; determinar estados/rótulos reais a partir de planning_status e continuity_ui.
2. Arquivo de continuidade: esquema/versionamento, validação de entradas, contexto/sidecars suportados, limites e dados intencionalmente não exportados; não tratar JSON como cofre criptografado.
3. Restore: prévia/delta/fingerprint, confirmação, desatualização, reconciliação e aplicação pré-widget; distinguir importação, restauração e troca de conta; não aplicar automaticamente sobre estado local incompatível.
4. Persistência privada opcional: configuração explícita, owner verificado, GCS privado, limite de payload, gerações e conflitos; não afirmar backup/salvamento remoto bem-sucedido sem resultado do backend.

### A3 — Como evitar exposição de dados e conflitos entre sessões?
1. OIDC/sidebar e verificação de proprietário: UI de conta não é autorização; identificar boundary real de advisor_auth, store e pontos de escrita; falhar fechado e não registrar informação sensível.
2. Separar identidade, sessão e armazenamento; rastrear restore inicial, logout/troca de conta, invalidação de contexto e estado local não salvo; não extrapolar suporte a múltiplos planos do UX134 aberto.
3. GCS: objeto derivado da identidade, precondições de geração, ausência/conflito/indisponibilidade e recuperação; autosave apenas quando autorizado/configurado e conforme controles e condições efetivas.
4. Escrita GitHub pública, se disponível: autorização, schema mínimo e validações, exposição residual e histórico Git; guard não garante privacidade. Nunca mover arquivos privados, tokens ou notas para repositório público.

### A4 — Como integrar fontes externas sem trocar a fonte de verdade?
1. Google Drive somente leitura, credenciais/configuração fora do repositório, escopos e tratamento de falhas; não fazer writeback.
2. Workbook e documentos: entradas vs fórmulas reproduzidas vs resultados em cache, atualização e divergência; preservar contrato FIN e proveniência; não transformar atualização de fonte em alteração automática do plano.
3. Catálogos versionados, dados locais, fontes externas, imagens/Commons: limites de responsabilidade, fallback e licença conforme implementação; não inventar garantias de disponibilidade.
4. Estado/falhas das integrações e cache: distinguir indisponibilidade, dado antigo, ausência, sucesso; verificar UI e chamadas reais, não confundir teste simulado com conexão autenticada.

### A5 — Como revisar uma mudança arquitetural sem regressão?
1. Preservar fronteiras de modelo/UI, dependências, compatibilidade e contratos de estado; não adotar refatorações históricas só por existência de prompt.
2. Mapear efeitos sobre persistência/privacidade, import/export, restore, revision, sidecars e consumidores; usar fixtures, sem acesso a dados pessoais; investigar dependências dinâmicas.
3. Verificações de alcance/import, testes unitários e CI; separar validação estática, testes simulados e comportamento real, sem alegar certificação de persistência externa ou UX visual.
4. Review com referências a produtor/teste, riscos, compatibilidade e decisões pendentes; medir paridade contextual e preservar evidência histórica. Alterações funcionais, exclusões e migração são gates separados.

## 3. Mapa inicial verificado
- `app.py`, `planning_session.py`, `planning_store.py`, `plan_read_models.py`: bootstrap, snapshots, ações e compatibilidade.
- `continuity_archive_model.py`, `continuity_ui.py`, `private_continuity_store.py`, `sidebar_account_ui.py`, `public_plan_safety.py`: prévia/restauração, arquivo, autorização e persistência; complementar com `planning_status.py`, `advisor_auth.py`, consumidor real de publicação e testes.
- `drive_sync.py`, `README.md`, `docs/AGENT_3_UX.md`, `docs/ARCH15E_ORPHAN_MODULES_AUDIT.md`: fontes e contexto. Exemplo de risco histórico: AGENT_3_UX cita calendar_visit_model e não é automaticamente contrato vigente; ARCH15E relata remoção do protótipo. Confirmar árvore e uso antes de classificar.
- Localizar testes, prompts ARCH/UX e demais produtores por inventário e árvore integrada. Mapa inicial não constitui baseline de paridade nem review.

## 4. Gates
A. Inventário dirigido e gabarito refinado/congelado; baseline reproduzível por tarefa antes da consolidação.
B. Candidato canônico mínimo com rastreabilidade e comparação antes/depois; verificar 20 itens, referências e exceções; se não houver ganho manter fontes e melhorar roteamento.
C. Atualizar índice/AGENTS após candidato validado, comparar árvore contra main sincronizada, preservar blobs não Markdown e originais; conferir concorrência e dependências.
D. Review formal por severidade, correções, CI completa (checks, shards 0–3, validate) do HEAD final, aceite do mantenedor e autorização explícita de merge. Manter draft até aceite/merge; nenhum documento histórico excluído.
