# DOC02 — Consolidação do conhecimento vigente e contexto seletivo para IA

**Estado:** proposta para revisão; não constitui implementação nem autorização de exclusão.
**Antecedente:** DOC01, PR #482, integrado no commit 3360570a4aba46cefed3dbf58c2b0d5af3962ffd.
**Baseline observada:** 499 Markdown na árvore integrada desse commit. Recalcular no início de cada etapa, incluindo alterações concorrentes.

## 1. Objetivo e limites

Atue como Staff Software Engineer especializado em arquitetura pragmática, Python/Streamlit e documentação orientada a manutenção. Transforme documentação dispersa em fontes de conhecimento vigente, concisas, verificáveis e fáceis de localizar por humanos e agentes. O ganho esperado é menor ambiguidade, menor contexto necessário e menos regressões por regras superadas, não velocidade de execução do Streamlit nem redução arbitrária de arquivos.

Preserve comportamento, dados, evidências, estado privado, dependências, testes, workflows e arquitetura do app. Não corrija divergência funcional silenciosamente: registre e proponha PR separado. Não crie uma taxonomia ou estrutura paralela por estética. Reutilize AGENTS.md, docs/INDEX_VIGENTE_HISTORICO.md, docs/AGENT_2_COSTS.md, docs/AGENT_3_UX.md e demais contratos existentes conforme auditoria. O código, os testes, as fontes e as decisões explicitamente aprovadas são evidências complementares; conflito entre eles exige investigação e, se necessário, decisão do mantenedor.

## 2. DOC02A — inventário e baseline reproduzível

- Inventariar todos os Markdown da main em SHA fixado, incluindo raiz, prompts, audits, research e archive. Registrar caminho, domínio, tamanho, natureza (vigente, histórico/evidência, proposta ativa, supersedido, temporário), estado do PR correspondente, consumidores, referências, sobreposição, conhecimento único, destino recomendado e justificativa. Distinguir desconhecido de descartável.
- Reaproveitar o manifesto do DOC01 (link fixado no índice), reavaliar os 139 candidatos retidos sem presumir que se tornaram removíveis; verificar os documentos fora dos 176 candidatos originais.
- Identificar referências literais e dinâmicas, carregamento por glob, testes, scripts, workflows, documentação externa conhecida e PRs concorrentes. No início, #481, #483, #367, #365 e #287 estavam abertos; atualizar a lista antes de agir.
- Fixar conjunto de tarefas de avaliação (seção 7), metodologia de contagem de arquivos, bytes e tokens; produzir baseline antes de consolidar.
- **Gate A:** apresentar inventário, conflitos, plano de piloto e métricas; não remover nem consolidar em massa antes do aceite explícito do mantenedor.

## 3. DOC02B — piloto financeiro

Começar por um domínio de alto valor e risco: orçamento e hospedagem. Ler os prompts FIN em sequência, incluindo FIN02–FIN15B encontrados, auditorias, contratos e PRs integrados relevantes; não assumir que números mais altos substituem tudo. Rastrear o comportamento vigente a partir do índice, official_budget_model.py, unified_budget.py, money_units.py, housing_finance_model.py, quote_research_model.py, budget_sections_ui.py, testes e consumidores reais; completar mapa conforme a investigação.

Cobrir ao menos: fonte oficial de orçamento e ledger, valores privados versus referências públicas, moedas e unidades, datas e duração, fases Itália/França e dias férias/remoto/fim de semana, hospedagem (mensal versus total, encargos, amostras, faixa conservadora, validade), alimentação (preço versus consumo, cobertura parcial), passeios e logística, margem, caução, provisão, compromissos, evidência e tratamento de lacunas. Evitar codificar premissas históricas de uma viagem como regra geral. Não alterar cálculos ou valores.

Para cada regra, registrar texto vigente, referência a símbolo/arquivo/teste e, quando necessário, decisão histórica com permalink de commit ou PR. Identificar explicitamente escopo, incerteza e exceções. Consolidar em documentação existente ou criar o mínimo de páginas canônicas justificadas, com índice navegável. Separar evidência histórica e política vigente; não reproduzir tabelas de pesquisa, hashes, relatórios de QA ou cotações como se fossem contratos.

**Gate B:** demonstrar paridade semântica e comparação mensurável de recuperação de contexto antes/depois. Submeter piloto à revisão e ao aceite do mantenedor. Se ganho não demonstrado, corrigir abordagem ou interromper expansão; nenhuma exclusão automática.

## 4. DOC02C e DOC02D — expansão condicionada ao piloto

C: logística, destinos, cidades-base, roteiro e planejamento; preservar distinções de ida/retorno, habitual/operacional, observação/hipótese, candidato/base oficial, wishlist/TripPlan e cobertura/viabilidade. Usar política vigente e índice existente.
D: arquitetura, persistência, integrações, UX, pesquisa e qualidade de dados. Preservar contratos, provenance, limites de QA e privacidade; não duplicar regras compartilhadas.

Executar em lotes pequenos por domínio, com comparação regra a regra, revisão de consumidores e atualização do índice. Coordenar com PRs ativos; não editar ou excluir suas especificações. Avaliar se cada domínio merece PR independente; este PR é o piloto e plano mestre, não obrigação de incluir toda a expansão no mesmo diff.

## 5. DOC02E — entrada seletiva para agentes e destinação do histórico

Aprimorar AGENTS.md apenas após fontes canônicas verificadas: roteamento por tarefa para o índice e páginas relevantes; instruções essenciais curtas, sem replicar todas as regras. Manter fronteiras com políticas de pesquisa, CI, persistência e privacidade. Orientar agente a conferir código/testes e buscar histórico apenas quando necessário, nunca considerar prompt antigo automaticamente vigente.

Para cada documento proposto para remoção, registrar conhecimento extraído, destino verificável, evidência única preservada, referências reparadas, verificação dinâmica possível e seus limites, PRs concorrentes e permalink imutável de recuperação. Não mover dezenas de arquivos para archive só para reduzir visibilidade. Não excluir evidências únicas, datasets, snapshots, hashes, relatórios necessários a auditoria, decisões ainda ativas ou documentos com dependência incerta. Não reescrever snapshots históricos como atuais. Não criar um novo acúmulo de relatórios temporários: preservar manifesto completo em commit recuperável e índice conciso na entrega.

**Gate E:** aprovação explícita da lista individual de remoções, depois de demonstrada equivalência; executar apenas o conjunto aprovado. Revalidar main e dependências antes de cada lote. Preservar história Git (sem rewrite); documentar recuperação.

## 6. DOC02F — review formal e CI

- Comparar árvores com base sincronizada; blobs não Markdown devem permanecer idênticos, salvo escopo distinto expressamente aprovado. Verificar links, referências e dependências, inclusive casos dinâmicos identificados; declarar limites da análise.
- Revisar cada regra consolidada contra código, testes, evidência e histórico; registrar divergências e cobertura, sem fabricar certeza. Zero perdas conhecidas de informação única ou referências quebradas introduzidas.
- Executar validação padrão do repositório, incluindo checks e todos os shards de testes na CI do HEAD final. CI verde não prova equivalência documental nem qualidade semântica.
- Revisão formal com findings por severidade, correções e nova validação, métricas comparáveis e manifesto de recuperação. Não aprovar o próprio PR em nome do mantenedor. Manter draft até aceite; não mergear sem autorização explícita.

## 7. Avaliação dos ganhos (antes/depois)

Usar tarefas idênticas, mesma base funcional, mesmo protocolo de consulta e orçamento de contexto. Exemplos: identificar fonte de custo de hospedagem e evitar dupla contagem; explicar faixa versus cotação privada; adicionar cidade-base sem confundir evidência e viabilidade; encontrar estado canônico do roteiro; localizar restrições de UX e QA. No piloto medir ao menos as tarefas financeiras; ampliar apenas quando os respectivos domínios forem consolidados.

Registrar por tarefa documentos necessários de fato, bytes e tokens (mesmo tokenizer/modelo, ou estimativa explicitamente identificada), número de consultas/arquivos abertos, regras encontradas corretamente, contradições, omissões e referências válidas. Definir gabarito verificável por código/testes/contratos antes de avaliar. Não confundir tamanho total do repositório com contexto efetivamente lido, nem afirmar economia de tokens em produção a partir de proxy. Se possível, testar com contexto fresco e avaliação independente; se indisponível, declarar a limitação e usar protocolo manual reproduzível.

Critério de sucesso: reduzir contexto necessário ou esforço de localização com manutenção ou melhora da exatidão e cobertura, sem perda de informação única. Reportar números absolutos e relativos; sem meta arbitrária de exclusões. Se não houver ganho, manter documentos e ajustar a navegação.

## 8. Entrega e postura de execução

Questionar a proposta quando os fatos indicarem alternativa mais simples. Evitar refatoração por estética e duplicação de fontes de verdade. Entregar inventário, mapa de contratos, comparação do piloto, decisões pendentes e revisão formal. Propor sequência de PRs para C–F após Gate B, mantendo cada lote reversível. Não usar passagem da CI como substituto da autorização de exclusão ou merge. A proposta inicial adiciona apenas este arquivo; sua destinação ao concluir o trabalho seguirá a política DOC01.
