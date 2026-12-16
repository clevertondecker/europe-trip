# DOC01A — Inventário inicial e primeira leitura (15/12/2026)

Baseline imutável: [main 1a678408](https://github.com/clevertondecker/europe-trip/commit/1a67840826fc122a5678e36849bee135f3861101). Árvore Git recursiva retornada sem truncamento, com 1.869 entradas (1.843 blobs; 28.905.328 bytes). 500 Markdown somam 4.113.329 bytes (14,23% do tamanho dos blobs). O único TXT encontrado é requirements.txt (96 bytes), configuração protegida. Não confundir esse universo de extensões com todas as evidências: docs também tem 129 JSON, 7 CSV e 1 HTML, preservados por padrão. Nenhum arquivo existente excluído.

| Local | Markdown | Bytes |
|---|---:|---:|
| Raiz | 26 | 154.183 |
| docs (diretos) | 104 | 458.369 |
| docs/archive | 24 | 129.058 |
| docs/audits | 132 | 1.682.154 |
| docs/prompts | 173 | 1.280.089 |
| docs/proposals | 8 | 103.402 |
| docs/qa | 12 | 156.612 |
| docs/research | 20 | 146.993 |
| docs/reviews | 1 | 2.469 |
| **Total** | **500** | **4.113.329** |

Há 180 arquivos nos dois grupos explícitos de prompts (173 em docs/prompts + 7 PROMPT_* na raiz), 36% dos Markdown; isso NÃO é a quantidade removível. Outros prompts podem estar em archive ou docs diretos. A classificação não se deduz de nomes ou idade.

## Primeira leitura — sete prompts da raiz
Textos consultados no baseline; as referências abaixo foram procuradas especificamente em README, índice documental, AGENTS_COORDINATION e README do arquivo histórico, não em todo o repositório. Classificações provisórias, sem autorização de exclusão.

| Arquivo | Avaliação inicial | Referência/condição para decisão |
|---|---|---|
| PROMPT_APROFUNDAMENTO_CIDADES_R2.md | Histórico de execução (14/11); candidato a retirada | Verificar relatório de segunda rodada, evidências e critérios vigentes; sem ocorrência nos quatro documentos consultados. |
| PROMPT_AUDITORIA_CIDADES.md | Potencial contrato operacional; manter até reconciliação | docs/archive/README.md aponta para prompt mestre; oito gates, template e critério de inclusão precisam comparação com contrato atual. |
| PROMPT_AUDITORIA_ESTILO_DE_VIDA.md | Histórico com invariantes financeiros; candidato condicionado | Cenários R$60/70 mil e antiga UX; verificar equivalência de reserva e não dupla contagem nos contratos atuais; sem ocorrência nos quatro documentos consultados. |
| PROMPT_CATALOGO_ATRACOES_ROTEIRO_ADAPTATIVO_2027.md | Histórico com contratos; candidato condicionado | docs/archive/README.md referencia prompt e relatório; validar escopo/identidade, custos, fases e substitutos. |
| PROMPT_DE_EVOLUCAO.md | Provável obsoleto; candidato condicionado | Descreve MVP e próxima tarefa; validar que segurança e precedência de fontes permanecem em documentação vigente; sem ocorrência nos quatro documentos consultados. |
| PROMPT_MESTRE_EVOLUCAO_INTEGRAL_2027.md | Histórico de implementação; candidato condicionado | docs/archive/README.md registra cinco fases executadas; instrução antiga de não aguardar aprovação não deve governar PR atual. Confirmar invariantes atuais e reparar link. |
| PROMPT_PRIMEIRA_COMPARACAO_REAL.md | Histórico de execução; candidato condicionado | docs/archive/README.md referencia prompt executado; preservar relatório, preços observados, dados e ressalvas de comparabilidade. |

AGENTS_COORDINATION.md já declara natureza histórica, mas contém instruções antigas de ownership e fluxo; avaliar retirar da raiz com permalink depois da análise de consumidores. AGENTS.md e docs/POLITICA_CONECTIVIDADE_HABITUAL.md vigentes, protegidos. README, docs/INDEX_VIGENTE_HISTORICO.md e docs/archive/README.md são pontos de referência a revisar, não remover cegamente.

## Estado e bloqueios
Leitura de árvore integral via API GitHub (equivalente ao inventário de paths/tamanhos, sem checkout local). git ls-remote no container falhou por DNS; não foi possível rodar git grep, testes ou examinar a árvore de trabalho local. Os sete prompts acima receberam triagem inicial, outros 493 Markdown seguem pendentes de classificação individual (incluindo documentos reconhecidos como protegidos). A investigação de referências precisa cobrir código, testes, workflows, URLs, links, dependências dinâmicas e branches ativas. Gate A ainda NÃO aprovado: não excluir nenhum documento antes de revisar e aprovar o manifesto de exclusões.
