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


## Rodada 2 — resultado da varredura automatizada e rebase lógico do inventário

[Run 49684938623](https://github.com/clevertondecker/europe-trip/actions/runs/49684938623), job 153043698065: sucesso, checkout do baseline 1a678408, inventário e artefato TSV gerados. [Artefato 16948480506](https://github.com/clevertondecker/europe-trip/actions/runs/49684938623/artifacts/16948480506). Logs observados: 1.843 paths, 501 arquivos por extensão (inclui requirements.txt), 4.113.425 bytes, 26.711 linhas segundo splitlines de bytes. 126 arquivos possuem referência literal de basename; 22 têm referência em arquivo não documental. 375 não tiveram match literal, o que NÃO constitui prova de ausência de consumidores. Cada linha do TSV inclui caminho, bytes, linhas, heading, primeira adição por path, entradas referenciadoras e classificação pendente; ainda não é um manifesto de exclusões.

Referências literais dos prompts raiz identificadas no checkout:
- PROMPT_APROFUNDAMENTO_CIDADES_R2.md: docs/archive/RELATORIO_APROFUNDAMENTO_CIDADES_R2.md.
- PROMPT_AUDITORIA_CIDADES.md: RELATORIO_AUDITORIA_CIDADES.md; docs/archive/README.md.
- PROMPT_AUDITORIA_ESTILO_DE_VIDA.md: docs/archive/RELATORIO_VIABILIDADE_FINANCEIRA.md.
- PROMPT_CATALOGO_ATRACOES_ROTEIRO_ADAPTATIVO_2027.md: RELATORIO_IMPLEMENTACAO_ATRACOES_2027.md; docs/archive/README.md.
- PROMPT_DE_EVOLUCAO.md: docs/archive/PROMPT_IMPLEMENTACAO_MVP.md.
- PROMPT_MESTRE_EVOLUCAO_INTEGRAL_2027.md: docs/archive/README.md.
- PROMPT_PRIMEIRA_COMPARACAO_REAL.md: RELATORIO_PRIMEIRA_COMPARACAO_REAL.md; docs/archive/README.md.
- AGENTS_COORDINATION.md: 15 documentos, incluindo índice, arquivo histórico, prompts de pesquisa e ROUTES_01–06. Não há consumidor não documental identificado para esses oito paths no scan literal. Links e textos de referência históricos devem ser resolvidos antes de remoção. Não reescrever conteúdo histórico substantivo; preservar via permalink e ajustar somente referências necessárias na árvore sobrevivente.

### Main mudou durante a auditoria

FIN15B #479 mergeado, commit [74e3a5d8](https://github.com/clevertondecker/europe-trip/commit/74e3a5d8f849078345512b683d8f7e505d0dbd9f). Árvore atual sem truncamento: 1.884 blobs e 29.441.646 bytes; 534 Markdown e 4.370.403 bytes. Acréscimo de 41 arquivos e 34 Markdown (257.074 bytes), dos quais 33 em docs/audits e 1 em docs/prompts. Agora 174 prompts nesse diretório + 7 raiz = 181. Nenhum Markdown possui SHA de blob duplicado exatamente. Preservar todos os novos documentos FIN15B até revisão de evidência, inclusive relatórios de rodadas; não confundir ausência de duplicação byte a byte com valor substantivo. Workflow temporário atualizado para checkout fixo de 74e3a5d8 e impressão de referências por prompt e consumidores não documentais. O primeiro relatório continua válido como snapshot anterior; o novo baseline precisa do segundo scan. Checkout local retestado (git ls-remote): DNS github.com indisponível.

### Lote 2 — UX (classificação individual preliminar)

| Prompt em docs/prompts | Evidência de conclusão e decisão |
|---|---|
| UX121_PLANNING_OVERVIEW.md | #246 mergeado. Candidato condicionado: resumo e projeções read-only, estado de salvamento independente, base única, datas opcionais e ausência de progresso artificial devem permanecer nos contratos atuais. Proteger até revisar dependência da UX151. |
| UX125_LEGACY_NAVIGATION_CLEANUP.md | Inconclusivo: status do documento pendente; busca por título não encontrou PR mergeado correspondente. Não usar ausência de resultado como prova. Verificar migração campo a campo, dependências e consumidores de legado. |
| UX128_UNIFIED_COMPARISON.md | #263 mergeado. Contém decisão de migração importante e compatibilidade de sessões: escopo legado não confirma escolha; migração sem sobrescrever moderno. Consolidar regra e condição para retirar adaptadores; manter até revisão de UX151 e referências. |
| UX130_WISHLIST_FIRST.md | #265 mergeado apesar de texto ainda dizer draft. Candidato condicionado: desejos não são visitas, status passivo, comparação opcional, handoffs. Consolidar sem confundir priorização de ações da UX151 com regra de negócio. |
| UX131_SINGLE_INCLUSION.md | #266 mergeado apesar de texto ainda dizer draft. Valor contratual alto: união de wishlist ativa e destinos incluídos da temporada, origem planned-only, deduplicação, exclusões explícitas, escopo e identidade, mutação só após confirmação. Preservar até consolidar no índice/contrato vigente e verificar UX151. |
| UX136_COMPARISON_SIMPLIFICATION.md | #401 mergeado. Candidato condicionado: visual não muda critérios, retorno independente, cesta comparável, filtro só de apresentação, revisão oficial. Metas aspiracionais de altura não são contrato; preservar limitações e referência histórica. |

### Lote 3 — hospedagem, candidatas e UX recente

| Prompt em docs/prompts | Evidência e classificação |
|---|---|
| FIN14_QUALIFIED_HOUSING_PERIPHERY.md | #471 mergeado como encerramento parcial documental. Manter por enquanto: metas de representatividade e logística não plenamente atendidas; relatório FIN14_HOUSING_RESEARCH_CLOSURE.md e FIN15B sucessora precisam ser reconciliados. |
| FIN15B_HOUSING_COST_CONSOLIDATION.md | #479 recém-mergeado. Manter nesta etapa: critérios atuais de faixa, comparabilidade, encargos, caução e amostra, relatório de suficiência e gates precisam ser consolidados; sem presumir pesquisa completa. |
| BASE04A_CANDIDATE_LOGISTICS.md | #476 mergeado; encerramento de pesquisa com seis lacunas residuais e 20 últimas milhas abertas, sem garantia de admissão. Manter até confrontar handoff e evidências. |
| BASE04B_COMPARISON_QUALIFICATION.md | #477 mergeado. Candidato condicionado à preservação das regras de seleção, restrições, pesquisa versus base oficial e dados ausentes; dependências com BASE04C/FIN15B. |
| BASE04C_FINANCE_PLAN_INTEGRATION.md | #478 mergeado como encerramento parcial, nenhuma candidata habilitada. Manter pendência real e critérios de autorização; não apagar como se adoção estivesse concluída. |
| UX147_PHASE_A_DIAGNOSTIC.md | #472 mergeado, fase A contém evidência observada/limitações de QA. Tratar como auditoria histórica, não simples prompt; preservar medições únicas e rastreabilidade; comparar UX148/UX150. |
| UX148_REVIEW_AGENDA_ALIGNMENT.md | #474 mergeado segundo busca; candidato condicionado à confirmação da implementação, testes e dependências UX150/151. Regras de edição e data flexível continuam vigentes. |

### Proteção concorrente

PRs abertos observados: #482, #481, #480, #367, #365, #287. #479 deixou de estar aberto; foi atualizado o baseline, mas a branch DOC01 ainda parte do baseline original. Não remover documentos de PR ativo ou compartilhados com suas propostas antes de revisar as mudanças das branches. Não declarar exclusão segura para nenhum candidato desta rodada enquanto a leitura de consumidores, prova de substituição e avaliação de todos os documentos não estiver concluída. A política de proteção de dados continua válida.

### Progresso

Inventário quantitativo e primeiro scan completos para 1a678408. Segundo scan preparado para 74e3a5d8. Triagem explícita de 20 prompts (7 raiz + 6 UX + 7 recentes), além da análise inicial de AGENTS_COORDINATION. 514 dos 534 Markdown ainda fora dessas 20 triagens de prompts; não confundir triagem com classificação final. Nenhuma exclusão, nenhuma alteração produtiva, Gate A pendente.


## Rodada 3 — triagem preliminar completa dos prompts (baseline 74e3a5d8)

[Segunda varredura](https://github.com/clevertondecker/europe-trip/actions/runs/49685259491), job 153044804479, concluída com sucesso. Contagem observada: 1.884 paths, 535 arquivos por extensão (534 Markdown e requirements.txt), 4.370.499 bytes, 27.930 linhas. 131 com referência literal de entrada, 22 com referência não documental (incluindo requirements.txt). 404 sem match literal. Os 181 prompts e AGENTS_COORDINATION.md possuem 32 registros com referências (31 prompts + AGENTS), 150 sem referência literal. Referência por basename pode gerar falso positivo; não prova leitura de runtime. Arquivos DATA50A_UNBIASED_BASE_SCREENING.md e UX135C_MEASURED_PERFORMANCE.md têm referências de ferramentas/workflow: protegidos até avaliação de consumidor. A lista completa de 22 paths está no log DOC01_RUNTIME_REVIEW.

[Manifesto de triagem](doc01a_prompt_triage_2026_12.tsv): 182 paths únicos, 7 colunas, zero linhas inválidas, zero pending_content_review no universo de prompts. Contém tamanho, commit de primeira adição no path, referências literais, classificação preliminar, condição individual e permalink do baseline. O commit de adição não prova merge ou equivalência; revisão de conteúdo por seções e trechos selecionados não equivale à análise integral de todo contrato. Foram triados os 117 prompts restantes nesta rodada, totalizando 181 prompts + AGENTS_COORDINATION.md. Nenhum candidato está autorizado para exclusão.

| Classe (somente 181 prompts) | Quantidade | Bytes | Com referências literais |
|---|---:|---:|---:|
| Histórico candidato à retirada | 29 | 131.086 | 7 |
| Candidato à consolidação | 63 | 463.432 | 12 |
| Preservar/revisar contrato | 62 | 561.329 | 6 |
| Preservar por pendências | 9 | 45.427 | 2 |
| Preservar evidência | 16 | 117.895 | 3 |
| Inconclusivo | 2 | 10.116 | 1 |
| **Total** | **181** | **1.329.285** | **31** |

Potencial bruto em 92 candidatos: 594.518 bytes (0,595 MB decimal; 13,6% dos bytes Markdown da main atual), 19 com referências literais e 73 sem. Não é redução líquida nem previsão garantida: documentos podem permanecer por contrato, dependências, evidências ou PRs abertos. AGENTS_COORDINATION é candidato separado (5.005 bytes, 15 referências).

### Contratos identificados para consolidação futura
- Produto e navegação: três áreas, desejos separados de visitas, inclusão explícita sem obrigar base definitiva/datas, estados distintos, organização e salvamento independentes. Comparação: união de interesses ativos e visitas da temporada, origem, exclusões e escopo confirmado, seleção explícita 2–5, não excluir por lacuna, distinguir recomendação de adoção. UX151 e UX134 ainda abertos; confrontar código antes de consolidar.
- Segurança e continuidade: OIDC não comprova save privado, conflito de versão não pode perder rascunho, backup exige prévia e confirmação; GitHub público não confirma save GCS. Preservar contratos de restauração e isolamento.
- Evidência logística: ida/retorno e estação/entrada exatas, local não é zero, calendário nominal não é operação garantida, desconhecido não é inferioridade, denominadores e cestas comparáveis; política habitual vigente prevalece. Preservar fontes, hashes, evidências, resultados de pesquisa e dependências REC12D2/D4.
- Finanças: produtores e ledger canônicos, estimativa ≠ cotação ≠ adoção, subtotal parcial ≠ custo integral, unidade/janela e encargos comparáveis, reserva e caução separadas, não duplicar passeios/grupos/alimentação, prévia revalidada e confirmação única. FIN15B encerrada recentemente e UX150 aberta: não consolidar regras em conflito sem revisar HEAD.
- Design/QA: componentes existentes, ações nativas, captura real não substituída por AppTest ou protótipo, preservar oráculos e resultados únicos; CI mantém descoberta e cobertura integral de testes.

### Próximos gates
Main reconfirmada em 74e3a5d8; abertos #482, #481, #480, #367, #365, #287. Restam 353 Markdown fora do universo de 181 prompts (incluem AGENTS_COORDINATION, já triado, e README/AGENTS/políticas protegidos; não afirmar que todos 353 estão sem leitura). Classificar demais relatórios/auditorias/contratos, evidências e arquivos auxiliares protegidos; obter evidência de conclusão/substituição e validar dependências dinâmicas e branches concorrentes antes de recomendar exclusão. Priorizar os 22 prompts históricos sem referências literais para validação de merge, equivalência e consumidor; após aprovação do plano, retirar em lotes. Não excluir com base apenas na triagem. Nenhuma exclusão nem alteração funcional realizada. Gate A ainda pendente; workflow temporário não deve permanecer na main após encerramento.

## Rodada 4 — cobertura integral da triagem preliminar Markdown

Baseline reconfirmado: main `74e3a5d8f849078345512b683d8f7e505d0dbd9f`. PR #482 permanece draft; sua base registrada ainda é 1a678408. O inventário complementar [doc01a_other_markdown_triage_2026_12.tsv](doc01a_other_markdown_triage_2026_12.tsv) contém os outros 352 Markdown, com path, bytes, blob SHA, classificação, justificativa individual e permalink imutável. A classificação resulta da inspeção de conteúdo, cabeçalhos e trechos relevantes; não certifica equivalência integral de contratos ou ausência de dependências.

Conferência dos dois manifestos contra a árvore Git recursiva não truncada: 534 registros, 534 paths únicos, 534 Markdown na árvore, zero ausentes, zero extras, zero divergências de tamanho, zero divergências de SHA nos 352 registros com blob SHA e zero pendências de classificação preliminar. Total: 4.370.403 bytes.

| Classe | Arquivos | Bytes |
|---|---:|---:|
| Histórico candidato à retirada | 57 | 227.706 |
| Candidato à consolidação | 117 | 723.846 |
| Preservar/revisar contrato | 112 | 858.611 |
| Preservar por pendências | 10 | 53.739 |
| Preservar evidência | 230 | 2.443.520 |
| Inconclusivo | 2 | 10.116 |
| Canônico protegido | 6 | 52.865 |
| **Total** | **534** | **4.370.403** |

Potencial bruto: 174 candidatos (32,6% dos Markdown), 951.552 bytes (21,8% do volume Markdown). Não é meta de exclusão nem redução líquida: a consolidação mantém informação necessária, e os manifestos também ocupam espaço. Evidências FIN15B, referências comerciais, identidades, datas, preços, artefatos, hashes, replays e resultados negativos únicos foram mantidos conservadoramente. Não confundir documentação de trabalho antiga com evidência descartável.

### Condições restantes do Gate A
- Inventariar os 1.350 blobs não Markdown quanto a natureza, produtores/consumidores e proteção de evidências; arquivos produtivos não entram em remoção documental.
- Validar individualmente candidatos contra referências literais, consumidores dinâmicos, histórico de merge, equivalência de contratos e evidências únicas; resolver os dois inconclusivos.
- Rever conflitos e referências nas branches concorrentes: UX152, UX151, UX150, REC12D4, REC12D2 e UX134. Atualizar base do PR de forma segura antes de qualquer exclusão.
- Produzir manifesto final por path: manter, consolidar (destino e informação preservada) ou retirar (prova de substituição/encerramento e recuperação pelo Git). Submeter a aprovação explícita antes da etapa B.
- Executar CI e verificar referências após alterações; nenhum teste de remoção foi executado nesta rodada porque não houve remoções.

Nenhuma exclusão, alteração de código ou merge nesta rodada. Gate A permanece aberto: triagem Markdown 100%, auditoria de segurança ainda não concluída.

## Rodada 5 — inventário não Markdown e validação de referências

Baseline main `74e3a5d8f849078345512b683d8f7e505d0dbd9f`; [run DOC01 49688412068](https://github.com/clevertondecker/europe-trip/actions/runs/49688412068), HEAD `0b01271fd752ee6699b6b86dbbf7fb0c56345339`, job 153055598572, success. Os artefatos `16948347959` (inventário) e `16948677720` (proteções e dependências) foram publicados; o segundo ZIP possui digest do GitHub SHA256 `134963d06facac4507d5ed3b0464f1b9b83d022297fe590c9df0970817f376bb`. Logs consultados diretamente; não foi baixado/recalculado o digest local do ZIP. Os logs confirmam inventário integral e listam os 176 candidatos/casos inconclusivos. A ferramenta temporária reproduz o inventário em checkout Git completo, sem dados privados, e registra os paths, bytes, blobs e linhas UTF-8.

| Categoria protegida | Quantidade |
|---|---:|
| Código da aplicação | 325 |
| Configuração (inclui requirements.txt) | 100 |
| Testes / fixtures | 501 / 11 |
| Ferramentas e scripts / fixture de ferramenta | 150 / 1 |
| Datasets de pesquisa | 88 |
| Evidências estruturadas em docs/audits | 135 |
| Imagens licenciadas / proveniência | 36 / 1 |
| CSS | 1 |
| Protótipo HTML histórico em docs/prototypes | 1 |
| **Total não Markdown** | **1.350** |

Todos permanecem protegidos neste PR (classificação pela natureza e função, não afirmação de que todos têm consumidor de runtime). Somados aos 534 Markdown, são 1.884 arquivos inventariados. 136 JSON/CSV em docs incluem 135 arquivos de auditoria e uma cobertura de fotos; não são candidatos à limpeza de texto.

### Dependências e concorrência
- 176 arquivos (174 candidatos + 2 inconclusivos), 42 com referências de entrada por basename, zero com referência literal em arquivos não Markdown, zero sem commit de adição pela first-parent history. Referências por basename podem ser ambíguas, especialmente README, e exigem resolução por path.
- O scanner de linhas registrou 163 sinais de possível acesso dinâmico; revisão dos resultados relacionados a Markdown identificou geradores de relatórios, testes de arquivos gerados, links UI e proveniência. Exemplos protegidos: `app.py:1158` (RELATORIO_PRIMEIRA_COMPARACAO_REAL), `tests/test_data24_audit_report.py:98`, `tools/data24_research_coverage.py:17`, `tools/base04c_finance_inventory.py:58,336–337`, `.github/workflows/ux135c-benchmark.yml:10`. Também há glob de trigger DATA64*, que deve ser reavaliado antes de remover documentação de DATA64. A triagem por regex não prova ausência de uso construído dinamicamente; aplicar validação dirigida e diff/link check em cada lote.
- Comparação Git das alterações próprias de seis PRs frente ao respectivo merge-base com a main: #483 59b1055 (1 path), #481 5c94179 (1), #480 f8ed236 (24), #367 3943669 (1), #365 c393439 (1), #287 5166b7a (5). Zero mudanças nos paths candidatos ou referências literais a eles nas alterações examinadas; os corpos dos PRs também não contêm seus basenames. Dependências semânticas ainda existem, sobretudo UX151/152, UX150 e REC12D4; nenhum desses PRs foi editado. Revalidar HEADs antes de executar.
- A primeira adição na história principal não equivale a conclusão. Consulta à associação commits→PR confirmou `merged_at` e merge SHA de todos os 22 prompts históricos sem referências literais, além de #256 e #211 (dois inconclusivos). UX125A não demonstra conclusão integral da UX125; o mapa de migração mantém acesso secundário deliberadamente. UX93 foi integrada como mapa, mas permanece referenciada pelo relatório ARCH15E. Manter ambos.

### Proposta de primeiro lote (aguarda aceite)
O [manifesto de dependências e disposição](doc01a_candidate_dependency_review_2026_12.tsv) preserva cada path, origem, último commit, consumidores literais, impactos concorrentes, PR e merge quando verificados, condição individual e permalink. Dos 176, cinco propostos para o primeiro lote, 171 retidos neste momento; estes não estão aprovados para exclusão. A proposta deliberadamente evita domínios em alteração e documentos com benchmark ou evidência única.

| Arquivo | PR integrado | Proteção / substituição observada |
|---|---:|---|
| UX109_INDIVIDUAL_PROFILE_VISUAL_POLISH.md | #234 | Ficha UX124/124B, teste UX109, relatório de implementação preservado |
| UX118_METZ_SHARED_PHOTO.md | #243 | Resolução compartilhada, registro de origem/autor/licença em código e testes UX100 |
| UX124B_CITY_PROFILE_VISUAL_POLISH.md | #250 | Relatório de implementação e revisão, teste UX124B; não retirar esse relatório no lote |
| UX124C_CITY_PROFILE_FINISHING.md | #252 | Teste UX124B de bandeiras, ausência de típico, custos e navegação |
| UX51_DQ32_VISUAL_EXPLORER.md | #145 | Teste UX51 e documentação de pesquisa DQ32 e migração UX125 |

Potencial bruto deste lote: 25.231 bytes em cinco arquivos. O relatório `docs/ux124b_implementation_review.md`, `docs/DQ32_MACRO_TOURISM_COVERAGE.md` e `docs/audits/ux125_legacy_migration.md` permanecem protegidos como substitutos. O índice de recuperação deve registrar SHA/PR e limites, sem replicar os prompts. As provas acima são inspeção estática de contratos/testes presentes no baseline; não declarar testes funcionalmente executados por este trabalho. A CI regular 49688412076 estava em execução na última consulta.

As 171 retenções são: 41 com referências e semântica pendente, 90 para consolidação de contrato, 21 para comprovação de conclusão/equivalência, 15 por domínio concorrente, 1 por evidência, 1 por contrato, 1 por entrega parcial e 1 por revisão de link. O lote 1 é uma proposta de remoção limitada, não aprovação final do Gate A global. Para os lotes seguintes, não reduzir a exigência de evidência; priorizar os 21 históricos sem prova de equivalência e os 41 links antes da consolidação de 90 contratos. O volume líquido deve ser medido removendo os manifestos temporários e workflow no encerramento, deixando apenas índice compacto de recuperação.

Nenhuma exclusão, alteração produtiva, merge ou acesso a dados privados. Próxima ação: ampliar as decisões individuais e consolidar contratos comprovados, sincronizar com main sem sobrescrever PRs, obter aprovação explícita do plano e executar lote(s) com referências corrigidas e validação integral. Gate A ainda aberto.

## Rodada 6 — histórico, links e mapa de consolidação

Main reconfirmada no início em 74e3a5d8. Reabertos os 21 documentos anteriormente em hold_completion_and_equivalence. Consulta commits→PR confirmou 12 merges de documentos de entrega/review (PRs #59, #70, #75, #53, #61, #63, #79, #102, #107, #39, #302, #144). Nove documentos de docs/archive tiveram sua história na raiz consultada; o merge #280 refere-se à movimentação, não à prova de implementação original. Seus commits originais constam das condições individuais. Nove dos 21 passam a proposta de lote 2; 12 continuam protegidos por contratos, evidências ou dependências semânticas. Não interpretar PR documental mergeado como todos os findings resolvidos.

Dos 41 casos genéricos de links, oito receberam nova decisão: cinco propostos para remoção condicionada a reparação de referências, três retidos por contratos/evidência. Para AGENTS_COORDINATION, inspeção dos 15 consumidores confirmou referências a uma governança histórica; os links em INDEX_VIGENTE_HISTORICO e archive/README precisam de permalink fixo; instruções de ownership em prompts históricos não se aplicam a novos trabalhos. O registry de fontes deve apontar explicitamente para AGENTS.md vigente sem eliminar a referência histórica. Conservar snapshots substantivos e modificar apenas referências de recuperação quando autorizado. Outros links inspecionados: archive/README:34,44,144,155,180; RELATORIO_PRIMEIRA_COMPARACAO_REAL:78; docs/archive/RELATORIO_APROFUNDAMENTO_CIDADES_R2:56; README:77; RELATORIO_UX_NOSSA_EUROPA_2_0:8. RELATORIO_REDESIGN_WORKSPACE_ROTEIRO_2027 possui run histórico aprovado e limitações de QA; reclassificado para preservar evidência. Não apagar o relatório histórico de MVP nem RELATORIO_FASE_1. Preservar docs/ux124b_implementation_review.md como substituto da especificação UX124B.

| Disposição atual | Quantidade |
|---|---:|
| Proposta lote 1 | 5 |
| Proposta lote 2 | 9 |
| Proposta condicionada a reparação de links | 5 |
| Revisão de contratos e consolidação | 90 |
| Referências e semântica pendentes | 33 |
| Domínios concorrentes | 20 |
| Contrato a preservar/revisar | 6 |
| Evidência a preservar | 6 |
| Entrega parcial | 1 |
| Revisão específica de link | 1 |
| Total | 176 |

Total proposto até o momento: 19 arquivos, 68.881 bytes brutos; não redução líquida. Nenhuma exclusão autorizada ou implementada.

### Mapa de consolidação (90 documentos)
No manifesto de dependências foram adicionadas as colunas consolidation_group e proposed_destination_and_gate. Todos os 90 documentos pendentes de consolidação possuem destino proposto, sem equivalência final alegada. Reutilizar INDEX_VIGENTE_HISTORICO.md, README, AGENTS e políticas/contratos existentes; não criar sete novos documentos por reflexo.

| Domínio | Quantidade | Referências para confronto |
|---|---:|---|
| Arquitetura | 2 | Índice e AGENTS; código/testes |
| Comparação e bases | 15 | REC10, REC13A, REC04, BASE04B; UX152/REC12D4 |
| Finanças | 19 | FIN07A, FIN09D, FIN15B, FIN12A/B e ledger; UX150 |
| Pesquisa e logística | 22 | Política habitual, evidências, relatórios e manifests DATA/ROUTES/LOG |
| Planejamento | 22 | UX131, UX64, UX65, mapa UX125; UX151 |
| Continuidade | 5 | README, UX65, mapa UX125 e testes de privacidade/recuperação |
| QA e apresentação | 5 | QA01/QA02A/B; evidências visuais, atribuições, review UX124B |

Os contratos de comparação, planejamento, finanças, QA e proteção de pesquisa foram reabertos para orientar este mapa: UX128, UX131, FIN07A, FIN09D, FIN15B, DATA26A, REC10, REC13A, UX65, UX81, QA02A, política habitual. Proposta de consolidação não é evidência de que todo requisito de cada documento já consta desses contratos; confrontar conteúdo individual, código e testes. Em particular, os tetos R$60/70 mil, quatro bases, 10 dias na Itália e gates de fase de 2026 são descrições históricas, não premissas atuais.

Gate A continua aberto: 33 casos de referências ainda precisam de revisão dirigida e 90 consolidações de verificação substantiva; 34 casos têm retenção explícita por domínio, contrato, evidência, parcialidade ou link específico. Não antecipar exclusões; verificar concorrência e aprovação do manifesto final. A CI regular do HEAD anterior 0b01271 (run 49688412076) terminou cancelada; a auditoria específica 49688412068 passou. Não afirmar suíte integral aprovada ou validação pós-exclusão. Reexecutar no HEAD final.


## Rodada 7 — encerramento da proposta de Gate A (escopo conservador)

Revisados os 123 casos genéricos restantes: 29 de arquitetura/pesquisa/QA, 33 de referências e 61 de comparação/finanças/planejamento/continuidade. Cada um recebeu disposição individual, destino ou razão de retenção no [manifesto de dependências](doc01a_candidate_dependency_review_2026_12.tsv). Não há linhas em hold_contract_consolidation ou hold_link_and_semantic_review. A análise foi substantiva nos trechos relevantes, relatórios substitutos, referências, testes e histórico acessíveis; não significa equivalência completa de cada contrato nem leitura linha a linha de todo o repositório. Incertezas permanecem protegidas.

| Disposição no baseline 74e3a5d8 | Arquivos |
|---|---:|
| Propostos — lote 1, entregas UX | 5 |
| Propostos — lote 2, históricos | 9 |
| Propostos — lote 3, arquitetura/pesquisa/logística | 10 |
| Propostos — lote 4, pesquisa de custos/Itália e perfil substituído | 4 |
| Propostos — lote com reparação de links | 9 |
| Retidos — domínio ativo/concorrência | 67 |
| Retidos — contrato | 24 |
| Retidos — evidência | 41 |
| Retidos — entrega parcial | 5 |
| Retidos — dependência ou link específico | 2 |
| **Total** | **176** |

**Proposta definitiva para aprovação deste escopo: 37 arquivos (151.598 bytes brutos, 6,9% dos 534 Markdown); 139 retidos entre os 176; outros 358 Markdown e os 1.350 não Markdown protegidos.** A decisão sobre os retidos é manter neste PR, não afirmar que jamais poderão ser consolidados. Redução líquida só após consolidar, excluir e remover os artefatos temporários de auditoria. Os 37 paths são exatamente as linhas propose_* do manifesto, sem autorização para exclusão de outros arquivos.

Conferência dos dois inventários e manifesto: 534 paths únicos, 176 candidatos únicos, nenhum ausente do inventário, nenhuma linha de largura inválida, 4.370.403 bytes Markdown do baseline. Nos 37 propostos não há referências literais não Markdown nem mudanças/referências nos diffs concorrentes examinados. Há 18 pares de referência de entrada provenientes de arquivos que permanecem, concentrados em sete alvos (AGENTS_COORDINATION, PROMPT_APROFUNDAMENTO_CIDADES_R2, PROMPT_MESTRE_EVOLUCAO_INTEGRAL_2027, PROMPT_PRIMEIRA_COMPARACAO_REAL, CITY_RESEARCH_PACKS_1_2_3_EXECUTION_PROMPT, DATA63_EXECUTION_PROMPT e DATA9_1_SHARED_RAIL_COVERAGE). Reparar os 18 pares, inclusive menções textuais; não reescrever evidência histórica. Demais referências estão entre os próprios propostos. Verificar paths relativos, âncoras e referências dinâmicas; não usar ausência de basename como prova absoluta.

### Delta concorrente antes da aprovação

Main avançou de 74e3a5d8 para 1f33c7260b920e6577ce8fe364ab1e57ca7d975b (28 commits, PR #480 UX150 integrado). Compare retornou 25 paths, quatro adições sem exclusões: dois Markdown novos (docs/audits/UX150_PHASE_A_CRITICAL_REVIEW.md e docs/prompts/UX150_FINANCIAL_CONCEPT_SIMPLIFICATION.md), um workflow e um script. Os quatro são protegidos; nenhum candidato foi modificado. Os 25 patches de #480 foram consultados, sem basename de candidato proposto; os dois novos Markdown também foram consultados separadamente, sem referência literal aos 37. UX152 #483 avançou para a7475e6d; seus três patches atuais não referenciam os 37. #481, #367, #365 e #287 continuam abertos com os mesmos HEADs examinados. Contagem derivada do delta: 1.888 paths, 536 Markdown e 1.352 não Markdown, sem retomar a auditoria integral dos bytes atuais. Conservar retenções do domínio financeiro até revisão de equivalência pós-UX150; integração não autoriza ampliar a lista. Sincronizar branch e repetir verificações na base efetiva antes de excluir. CI do HEAD de classificação 6f4e31a: runs 49691416205 (inventário) e 49691416072 (Validate Streamlit app) em execução na última consulta; não declarar sucesso.

### Plano de execução após aceite explícito

1. Sincronizar com main, verificar diffs e HEADs concorrentes; confirmar lista fechada de 37 paths e permanência dos substitutos, reexaminar sinais de acesso dinâmico relevantes. Em caso de nova dependência, reter o arquivo e explicar a redução do escopo.
2. Consolidar em README, AGENTS.md e docs/INDEX_VIGENTE_HISTORICO.md apenas regras duráveis que não estejam expressas: ausência não é zero, tarifas e preços históricos não são cotações futuras, origem/destino e direção independentes, não duplicar verbas, comparação não é escolha/adoção, responsabilidade canônica de planejamento e preservação de fontes. Conservar contratos existentes e relatórios substitutos especificados no manifesto; não transformar metas históricas ou preferências antigas em regra vigente.
3. Corrigir referências do lote vinculado para links imutáveis ao baseline ou substituto canônico. No caso de AGENTS_COORDINATION, tornar AGENTS.md a autoridade vigente, manter ponte histórica explícita e não repetir instruções antigas de agentes.
4. Remover apenas os arquivos propostos, em commits pequenos pelos lotes do manifesto, depois de garantir a recuperação pelo Git e a permanência de evidências/relatórios. Não movimentar cópias para archive. Verificar referências relativas e acesso dinâmico a cada lote; testar funcionalidade e revisar diff integral. Nenhum código produtivo, dados, fixtures ou fotos serão excluídos.
5. Medir arquivos e bytes antes/depois sobre base atualizada, incluindo documentação compacta acrescida. Retirar do diff final os TSVs, inventário de trabalho, workflow temporário e prompt DOC01 quando não forem necessários como fonte vigente; manter recuperação no histórico da branch/PR e índice compacto. Não deixar artefatos temporários anular o enxugamento.
6. Review formal e correções; CI integral no HEAD final e confirmação de que o diff é documental. Não fazer merge sem autorização própria.

### Política de ciclo de vida proposta para consolidação

Um prompt executado não deve virar automaticamente documentação permanente. No encerramento de cada PR, identificar o estado (proposta, vigente, substituído, parcial), extrair apenas decisão/contrato durável para seu destino canônico e registrar PR/commit imutável de recuperação. Preservar relatórios únicos de pesquisa, proveniência, hashes, benchmarks e evidências de QA com resultados/limitações. Manter tarefas pendentes e contratos consumidos. Retirar prompts superados somente após revisão de equivalência, dependências, PRs concorrentes e aprovação; evitar cópias redundantes em archive e novas pastas quando o índice existente resolver. Aplicar esta política no fechamento do DOC01, sem exclusão automática.

**Gate A: proposta de remoção limitada concluída, aguardando aprovação explícita do mantenedor. Gates B–E não iniciados.** Nenhuma exclusão, modificação de código produtivo/dados, merge ou acesso privado. A validação de remoção, CI integral final e revisão ainda são gates de execução; esta auditoria não equivale a aprovação técnica de um diff de exclusão inexistente.
