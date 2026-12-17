# DOC02E — Destinação seletiva de documentação e recuperação histórica

**Estado:** implementação de auditoria autorizada; nenhuma exclusão autorizada. **Baseline:** `8c2a4d00c5128eb1a5fde120fed7c8c96f6b1c2f` (DOC02D3 integrada). Prevalece [plano mestre](DOC02_CANONICAL_KNOWLEDGE_CONSOLIDATION.md), seção 5.

## Objetivo

Reduzir ruído e duplicação sem perda de requisitos, decisões, evidência ou rastreabilidade. Não fixar meta de exclusões. Os seis contratos FIN, LOG, PLANNING, ARCH, UX e RESEARCH e as políticas vigentes devem continuar acessíveis pelo índice e AGENTS. Não transformar documentação histórica em regra vigente nem inferir que todo prompt foi substituído.

## Execução e gates

1. Inventariar todos os Markdown em SHA fixo; reconciliar as 176 linhas DOC01 (37 removidos, 139 retidos) e documentos posteriores/fora do conjunto. Classificações preliminares não são autorização. Proteger propostas abertas, evidências únicas, dependências incertas, contratos vigentes, QA, snapshots, manifests e dados.
2. Priorizar especificações concluídas, integralmente substituídas, com menor risco. Para cada candidato ler texto integral, identificar requisitos/decisões/limites, confrontar símbolos, testes e contrato atual, PR de implementação e estado efetivo; preservar informação única ou manter documento. Registrar mapa regra→destino e justificativa individual, não apenas semelhança temática.
3. Verificar referências de caminho/nome/links relativos e dinâmicos, scripts, testes, workflows, glob, links gerados e PRs concorrentes. Examinar resultados e falsos negativos; pesquisa indexada não prova inexistência. Se ferramenta não permite cobertura suficiente, manter arquivo. Reparar referências necessárias com destino vigente ou permalink histórico. Não migrar em massa para archive; recuperação pelo Git sem rewrite.
4. Entregar manifesto individual com blob, bytes, status, origem, evidência retida, substituto, dependências, limites, recuperação imutável e conclusão. Propostas de remoção separadas de documentos mantidos e indecididos. **Gate E**: submeter lista exata de caminhos para aprovação explícita antes de remover qualquer arquivo. Autorização para iniciar auditoria não equivale a aprovar remoção.
5. Após aceite, revalidar main/PRs/referências e executar apenas conjunto aprovado, em lotes reversíveis. Qualquer novo candidato ou conflito exige nova avaliação e aprovação. Não editar código, dados, TSV históricos, fixtures, testes ou workflows sem escopo separado. Validar árvore, links, recuperação e CI; revisão formal. DOC02F é auditoria global posterior, não autorização automática de merge.

## Critério de êxito

Menor ruído de recuperação, preservação comprovável de conhecimento e links, nenhum blob funcional modificado e zero perdas conhecidas. Medir contagem/bytes e distinguir de contexto por tarefa; não prometer ganho de tokens ou desempenho. Se nenhuma remoção puder ser comprovada, manter todos. O manifesto preliminar será recuperável em commit fixo; evitar relatórios duplicados.
