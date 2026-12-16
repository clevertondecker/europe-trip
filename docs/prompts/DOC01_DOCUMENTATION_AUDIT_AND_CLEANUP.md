# DOC01 — Auditoria, consolidação e enxugamento documental

Status: proposta para revisão, sem exclusões neste primeiro commit. Repositório clevertondecker/europe-trip. Baseline observado: main 1a67840826fc122a5678e36849bee135f3861101, 15/12/2026. Atue como Staff Software Engineer, com foco em manutenção pragmática, governança documental, rastreabilidade de dados e desenvolvimento assistido por IA.

## 1. Objetivo
Reduzir efetivamente o número e volume de arquivos documentais na árvore corrente, principalmente prompts de entregas concluídas, relatórios redundantes e instruções superadas. A main deve fornecer contexto confiável para humanos e agentes sem misturar requisitos vigentes com intenções históricas. O Git e os PRs preservam o conteúdo antigo; não criar uma segunda cópia integral em docs/archive. Não confundir limpeza da árvore atual com redução do histórico/clone completo. Não reescrever histórico, fazer force-push ou remover evidências para atingir metas de quantidade.

## 2. Diagnóstico inicial comprovado
- README.md já referencia docs/INDEX_VIGENTE_HISTORICO.md e docs/archive/README.md. Reutilizar essa arquitetura documental; não criar uma taxonomia paralela automaticamente.
- AGENTS.md exige preservação de extratos/hashes quando disponíveis, auditorias históricas como snapshots, e precedência de política e código vigentes.
- AGENTS_COORDINATION.md está explicitamente rotulado histórico, mas contém instruções antigas em tom obrigatório. Avaliar remoção da raiz com permalink e preservação de qualquer regra ainda válida; não aplicar ownership antigo como vigente.
- O índice vigente/histórico já contém mapa de domínios, contratos e links a artefatos históricos; revisar atualidade e consolidar em vez de criar novo índice.
- docs/archive/README.md contém histórico detalhado e links relativos para PROMPT_* e RELATORIO_* da raiz. Remover arquivos sem reparar esses links quebraria rastreabilidade.
- app.py, em contexto de pesquisa de cidade, possui link para RELATORIO_PRIMEIRA_COMPARACAO_REAL.md na main (observado na revisão UX151); é exemplo concreto de referência de runtime mesmo a relatório histórico. Verificar todas as referências equivalentes, inclusive URLs absolutas.
- tools/audit_root_module_reachability.py já verifica alcance de módulos raiz, mas não prova que ferramentas sem consumidores operacionais ou arquivos documentais são dispensáveis. DOC01 não é uma nova campanha de refatoração.
- Não há contagem completa verificada nesta proposta. A classificação quantitativa e a auditoria de referências são entregas obrigatórias do Gate A, não presumir que todos os prompts são lixo.

## 3. Escopo
Inventariar todos os arquivos rastreados por Git: Markdown, RST, TXT, documentos, PDFs e artefatos de relatório/capturas, inclusive raiz, docs/prompts, docs/audits, docs/research, docs/archive, subpastas e arquivos documentais fora de docs. Separar documentos de dados estruturados, fontes, ativos, fixtures, configurações e módulos executáveis. Identificar arquivos não documentais aparentemente órfãos apenas como candidatos a trabalho separado; não remover código, JSON de pesquisa, imagens consumidas, scripts, workflows, testes ou arquivos de configuração neste PR por suposição. Arquivos de evidência continuam protegidos independentemente da extensão.
Não acessar plano privado, Drive, GCS, Secrets ou conteúdo externo privado. Não executar novas pesquisas de mercado/logística. Não alterar comportamento, cálculos, navegação, schemas, contratos de armazenamento ou resultados de testes.

## 4. DOC01A — Inventário reproduzível e revisão crítica (antes de excluir)
1. Ler AGENTS.md, política de conectividade e índice vigente; fixar HEAD real. Usar checkout completo e git ls-files/git ls-tree -r -l para inventário, não amostragem manual. Registrar quantidade, bytes e linhas quando aplicável, por categoria/pasta e total; medir árvore corrente, não .git.
2. Ler cada documento suficientemente para classificar seu valor; título, idade, tamanho, prefixo e PR fechado isoladamente não provam obsolescência. Identificar PR/commit de origem e entregas substitutas, mudanças parciais, pendências e conflitos. Verificar merge e contrato integrado, não apenas status closed.
3. Auditar referências de entrada e saída com git grep/AST quando útil: caminhos e basenames, links relativos e ancorados, URLs GitHub /blob/main/, links Streamlit, arquivos lidos por Python (open, Path, glob, imports dinâmicos e templates), testes, fixtures, scripts, workflows, checks e geradores. Verificar referências construídas dinamicamente, documentação externa controlada pelo projeto e limitações de inspeção. Uma busca sem resultados não é prova absoluta de ausência de dependência.
4. Conferir PRs abertos e suas branches, inclusive propostas e referências cruzadas. Baseline de concorrência: #481 UX151, #480 UX150, #479 FIN15B, #367 REC12D4, #365 REC12D2, #287 UX134. Atualizar antes de cada lote; proteger prompts ativos, documentos base e arquivos em revisão. Não alterar branches alheias.
5. Produzir inventário completo auditável por arquivo com caminho, categoria, tamanho, origem/commit/PR quando demonstrável, situação atual, referências, decisão, justificativa, destino ou permalink imutável e bloqueios. Um manifesto enxuto CSV/TSV ou relatório gerado como artefato de CI é aceitável; manter na main somente resumo e índice de recuperação útil, não replicar cada texto. Documentos não avaliados explicitamente = pendentes, jamais candidatos automáticos.
6. Apresentar contagens por decisão, estimativa de redução, lista de protegidos e de casos ambíguos. Submeter Gate A para aprovação explícita antes de remoções. Se checkout/inventário completo não estiver disponível, documentar limitação, manter pendente e não inventar totais.

## 5. Classificação e política de destino
| Classe | Ação |
|---|---|
| Vigente/canônico | Manter; corrigir apenas divergência demonstrada e documentar fonte da verdade. |
| Operacional ou referenciado | Manter; avaliar redirecionamento para permalink fixo se referência for exclusivamente histórica e não houver dependência de leitura. |
| PR ativo ou pendência real | Manter até conclusão; não interpretar entrega parcial como concluída. |
| Histórico com valor permanente | Extrair somente decisão, motivação, trade-offs, invariantes e lições ainda úteis para índice/contrato/ADR existente; registrar origem. Depois remover cópia redundante se seguro. |
| Histórico puro de entrega concluída | Remover da árvore corrente quando referências resolvidas; conservar commit SHA e PR recuperável. |
| Obsoleto/substituído/redundante | Remover após demonstrar substituição ou equivalência e ausência de dependências. |
| Evidência única, auditabilidade ou requisito de proveniência | Preservar arquivo original, fontes, datas, hashes, metodologia, ressalvas e cadeia de evidência. Não condensar a ponto de impedir reprodução. |
| Inconclusivo | Manter e registrar dúvida. |
Preservar AGENTS.md e políticas vigentes, README operacional, guias de configuração/recuperação, contratos de dados e privacidade, licenças/atribuições, templates ativos, runbooks, decisões arquiteturais e justificativas relevantes. Prompts antigos não são automaticamente ADRs. Não usar o nome da pasta como justificativa para excluir. Não duplicar docs em archive apenas para tirar da raiz: isso não reduz arquivos. Não apagar evidência só porque é antiga; distinguir pesquisa histórica de instrução obsoleta.

## 6. DOC01B — Consolidação mínima
Atualizar README e INDEX_VIGENTE_HISTORICO com fonte de verdade, mapa de domínios, políticas ativas, distinção clara entre vigente e histórico, e procedimento de recuperação. Aproveitar os arquivos existentes. docs/archive/README.md pode ser reduzido a índice útil de históricos com links imutáveis se informações únicas forem preservadas e referências reparadas. Não reescrever relatórios históricos como se fossem fatos atuais. Se criar ADR, justificar valor permanente e evitar duplicar contratos existentes. Não promover descrição antiga a requisito vigente sem validar código/testes.
Para cada link histórico que deixará de existir na main, usar URL /blob/<SHA>/<caminho> ou link de PR que contenha o documento completo, verificando que o destino é acessível e corresponde à versão correta. Não trocar dependência local de runtime por chamada de rede. Mudança de link em UI só se estritamente necessária e sem mudança funcional; preferir preservar documento caso isso implique risco ou conflito.

## 7. DOC01C — Remoção em lotes
Após aprovação do inventário: começar pelos prompts completos de PRs mergeados, obsoletos e duplicados sem consumidores, em commits pequenos e reversíveis. Depois avaliar relatórios e snapshots individualmente; evidências únicas e documentos sob política de preservação ficam fora das exclusões. Usar git rm em caminhos explicitamente classificados, sem wildcard destrutivo nem remoção em massa não revisada. Antes de cada lote, verificar main/PRs concorrentes e alterações recentes. Reparar referências no mesmo commit; conferir diff --name-status, --stat, links internos, arquivos protegidos e recuperabilidade. Se link externo não puder ser verificado, registrar e manter arquivo quando material.
Não mover centenas de arquivos para arquivo morto dentro da main. A política não impede preservar um pequeno conjunto histórico útil. Não remover arquivos de app executável neste PR; se a auditoria detectar oportunidades de código morto, propor PR separado com análise de alcance e contratos, não antecipar implementação.

## 8. DOC01D — Prevenir novo acúmulo
Adicionar orientação curta à governança já existente (AGENTS.md ou índice, escolher um ponto autoritativo): prompts ativos podem existir na branch/PR; após entrega, consolidar decisões duráveis e retirar prompt da árvore corrente se não houver referência/pendência, preservando histórico Git. PRs de DATA devem continuar preservando evidência e auditoria exigidas. Documentos permanentes precisam propósito, estado e fonte da verdade. Evitar novo workflow complexo, regra de expiração automática ou quota arbitrária. O próprio prompt DOC01 pode sair da main no encerramento, desde que o resultado útil e permalink permaneçam recuperáveis.

## 9. DOC01E — Validação e review formal
Executar no checkout antes e depois, com mesmo baseline quando possível:
- python -m unittest discover -s tests -v
- python -m compileall -q .
- python tools/validate_research_data.py
- python tools/audit_root_module_reachability.py
- CI padrão e checks relevantes. Testar links/documentos consumidos na UI com fixtures públicas; smoke AppTest; se alteração de link público, abrir destino e validar. Conferir referências relativas, âncoras e permalinks, sem depender apenas de CI verde.
- Comparar hashes/paths de código, dados, assets, configurações e evidências protegidas; qualquer alteração fora de documentação deve ser explicada e aprovada. Testes não devem ser enfraquecidos para permitir exclusão.
- Revisar formalmente cada decisão de exclusão, histórico recuperável, precedência das políticas, ausência de links quebrados novos e conflitos. Corrigir antes de marcar ready. Não declarar validação executada quando ambiente não permite.

## 10. Entrega e definição de sucesso
Apresentar quantidade real de arquivos, bytes e linhas documentais antes/depois; número removido, consolidado, preservado e inconclusivo, por categoria; impacto na raiz/docs/prompts/docs/audits/docs/archive; redução líquida considerando arquivos novos; links reparados, evidências preservadas, CI/testes e limitações. Não perseguir porcentagem mínima sem evidência. Deve haver redução real onde redundâncias forem demonstradas, não mera transferência de diretório. Manter recuperação simples via Git/PR. Review final separado e sem merge automático. 
Gate A: inventário e plano de exclusões aprovado. Gate B: consolidação e lotes validados. Gate C: review e aprovação de merge. O PR começa em draft com esta proposta; nenhuma exclusão autorizada por este commit.
