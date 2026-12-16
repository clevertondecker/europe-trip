# UX150 — Simplificação conceitual e remoção de redundâncias financeiras

Atue como Staff Software Engineer, especialista em Python, Streamlit, UX de produtos financeiros, segurança de dados e arquitetura pragmática.

## 0. Estado e gate obrigatório

Este PR é inicialmente documental. O mantenedor aprovou a direção conceitual, não a implementação nem a eliminação de contratos internos. Leia AGENTS.md e a arquitetura atual. Antes de editar código produtivo, faça uma análise crítica com evidência de comportamento real, apresente opções e plano revisado no PR e aguarde aprovação explícita. Questione inclusive as sugestões deste documento: uma solução menor ou manter uma funcionalidade pode ser melhor. Não execute uma lista de alterações cegamente. Sem merge automático.

## 1. Objetivo de produto

Reduzir a carga cognitiva em Planejar > Visão financeira, Cotações e Simulações. A pergunta principal é quanto custa o roteiro atual, quais valores são fundamentados, quais são provisões e quais ainda faltam. A projeção fundamentada do roteiro deve ser o centro da experiência; consultar referências não é adotar preço, pagar ou reservar. Não impor um teto histórico de R$70 mil nem ajustar estimativas para caber em meta. A meta financeira, se útil, é opcional e separada do custo calculado.

Preservar a identidade visual da UX149, a simplificação UX143/145/146/147/148, os contratos FIN07/08/09/11/12/13 e a integridade do ledger. Não alterar o roteiro privado, bases, pesquisas, preços, câmbio, regras de consumo, lógica de cobertura ou escolhas do usuário para obter resultado visual mais conveniente.

## 2. Evidências e hipóteses iniciais

Capturas fornecidas pelo mantenedor em 15–16/12/2026:
- Cotações > Minhas cotações: grande espaço vazio, botão "Carregar / atualizar minhas cotações", instrução de carregar coleção privada, finalidade e ação principal pouco claras.
- Moradia > referências: estimativa exibida de R$21.609,00, Colmar/50 dias; controles "Incluir minhas pesquisas assistidas (HOUSING01)" e "Incluir minhas cotações privadas já carregadas". O código de financial_quotes_ui.py lê a estimativa antes de montar market/simple e passa essas coleções a load_housing_references; os controles são de consulta, não adoção automática. Não inferir origem do valor privado pela captura.
- Simulações > Detalhes financeiros e auditoria > Referência histórica e conciliação: "Total oficial" R$69.683,18, "Margem oficial" R$316,82 e "Teto oficial" R$70.000,00; referência de 70 dias versus roteiro de 65 dias; "Simulação da referência histórica" com -R$4.904,50 vs. oficial. A captura ilustra ambiguidade sem estabelecer causa de cálculo. Há aviso de duração italiana alternativa e parcelas pendentes.
- Os nomes e valores da captura servem somente para identificar problemas; não são fixtures de preço, metas nem acesso ao plano privado.

Inspeção estática inicial da main 1a67840826fc122a5678e36849bee135f3861101: financial_quotes_ui.py, quote_research_ui.py (private_quote_collection já aceita auto_load=False), housing_assisted_ui.py, official_budget_model.py, budget_composition_ui.py. UX147 explicitamente preservou carregamento privado não implícito; qualquer proposta de automatizá-lo exige avaliação de privacidade, desempenho e aprovação específica. Investigar também todos os demais consumidores, testes e fluxos de persistência, não limitar a estes arquivos.

## 3. Fase A — diagnóstico e proposta, sem implementação funcional

1. Fixar HEAD atual da main e inventariar PRs concorrentes, incluindo FIN15B #479. Ler prompts UX143/145/146/147/148/149, FIN07C, FIN08, FIN11C, FIN12A/B, FIN13 e contratos relevantes. Localizar produtores, consumidores, persistência, handoffs e testes de cada conceito. Executar a aplicação com fixtures públicas/sintéticas de roteiro ativo e alternativo; reproduzir capturas antes de concluir causa.
2. Mapear separadamente: provisão histórica, orçamento oficial legado, projeção fundamentada, simulação, meta/teto, margem, faixa, reserva/caixa/caução, adoção, cotações pessoais, pesquisas assistidas, referências públicas, pendências e reconciliação. Para cada conceito: origem, escopo, consumidores, finalidade atual, dependências e decisão manter/relabelar/recolher/descontinuar. Não confundir retirar da UI com apagar dados, remover fallback ou mudar cálculo.
3. Mapear jornada real: explorar moradia > consultar referências > salvar oferta > comparar > preparar hipótese > revisar > aplicar/adotar > desfazer > retornar à simulação/roteiro. Verificar funções duplicadas e diferenças substantivas entre HOUSING01 e coleção de cotações (modelo, identidade, autenticação, escopo, observações, atualização, concorrência, persistência, adoção). Avaliar se vale unificar somente a apresentação, manter separadas ou propor migração futura; não fundir stores nem eliminar funcionalidades automaticamente.
4. Avaliar tarefas, número de ações, legibilidade, foco, DOM/estilos, scroll, desktop/ultrawide/mobile, estados vazios, loading, erro e recuperação. Mostrar capturas reais antes e esboços da solução, identificados como tais. Não confundir hipótese com comportamento observado.
5. Entregar matriz de decisão versionada: achado, evidência, impacto, aceitar/adaptar/rejeitar/já resolvido/inconclusivo, alternativa, risco, contrato/teste e plano incremental. Explicitar o que não fazer. Se não for possível executar navegador/fixtures, documentar bloqueio e não simular evidência. Aguardar aprovação do mantenedor antes de fase B.

## 4. Cotações — Minhas cotações

Hipóteses para avaliar:
- Tornar a finalidade e ação principal visíveis: "Minhas cotações", descrição curta e "+ Nova cotação" quando permitido; lista compacta com preço total/unidade/moeda, datas, categoria, fonte e estado de incidência no orçamento. Sem duplicar ações de outras telas.
- Estado inicial distingue coleção ainda não carregada, coleção vazia, ausência de autenticação/permissão e falha de leitura. Um estado vazio não pode afirmar que não há cotações se a leitura não ocorreu.
- Reduzir necessidade de carregar manualmente em cada navegação; preferir reutilizar coleção válida da sessão e oferecer atualização discreta. Avaliar carregamento automático apenas na aba selecionada, condicionado a autenticação válida e consentimento/contrato atual. Comparar com manter carregamento explícito único e melhor rotulado. UX147 proíbe carregamento privado implícito: não alterar essa decisão sem aprovação explícita de abordagem, validação de escopo, isolamento e custo. Não carregar dados privados em abas não selecionadas; sem requisições repetidas por rerun ou em cada widget.
- Preservar criar/editar, comparar equivalentes, revisar/adotar/remover adoção, excluir com confirmação, conflitos de geração/CAS, credenciais, rascunhos, filtros, handoff, avisos de coleções indisponíveis ou adoções órfãs. Revalidar identidade e plano na troca de contexto e impedir vazamento de cache. Falha de carregamento nunca equivale a coleção vazia nem autoriza sobrescrita.
- Não criar novo módulo ou segunda coleção privada. Reutilizar os produtores e componentes existentes.

## 5. Moradia — fontes de pesquisa

- Substituir nomenclatura interna por termos úteis: "Referências do aplicativo", "Minhas pesquisas de hospedagem", "Minhas cotações salvas". Preservar pesquisa pública como base da consulta. Explicar que os filtros afetam quais referências aparecem; não recalculam automaticamente o orçamento e não adotam oferta.
- Avaliar agregar fontes disponíveis por padrão e manter filtros sob demanda em seção compacta ("Fontes de hospedagem"); usar apenas fontes acessíveis na sessão ou após ação permitida. Não ativar carregamento privado por efeito colateral. Mostrar contagem de referências distintas e status por fonte se deriváveis sem inventar preço, duplicar imóveis ou criar novo cálculo. Indicar fonte não carregada de forma discreta e oferecer caminho seguro.
- Não confundir referência mensal com total da estadia, disponibilidade com preço, observação com cotação integral, depósito reembolsável com despesa. Preservar município real, compatibilidade com janela, condições, taxas, evidência, critérios de elegibilidade e adoção explícita.
- Investigar unificação visual de HOUSING01 e Minhas cotações quando realmente reduz complexidade. Se houver necessidade de migração de schema ou persistência, separar em proposta futura com plano de migração/rollback e autorização; nenhum descarte neste PR.

## 6. Projeção fundamentada, referência histórica e simulação

- Dar primazia à estimativa do roteiro e datas atuais, faixa quando disponível, composição, cobertura, despesas pendentes, valores adotados/provisionados e condição de completude. Valor desconhecido não é zero. Não afirmar que projeção parcial é custo total definitivo.
- Retirar o protagonismo de "Total oficial", "Margem oficial", "Teto oficial" e "Simulação da referência histórica" na experiência principal. Se a referência histórica continuar útil para auditoria, mostrá-la recolhida, claramente identificada como legado, com duração original e distinção explícita do roteiro atual. Não usar rótulo "oficial" ambíguo para valores históricos; preservar conceito contratual interno enquanto necessário.
- Avaliar se a segunda simulação histórica tem tarefa legítima hoje, dependências e risco de remoção. Preferir descontinuar exposição redundante somente se não perder capacidades de comparação/reconciliação, fallback, restauração ou navegação. Não apagar planilha, valores antigos, histórico nem caminhos internos por conveniência visual.
- Uma meta financeira opcional/configurável, se já suportada ou demonstrada como necessária, deve comparar com projeção atual e deixar claro quando incompleta. Não inventar meta de R$80 mil, confundir margem com saldo livre, trocar automaticamente o teto legado nem introduzir configuração persistente nova sem avaliação/aprovação. Se exigir mudança financeira/schema, separar proposta.
- Organizar detalhes por "Composição da estimativa", "Despesas pendentes", "Confiabilidade e fontes", "Histórico e auditoria" ou alternativa mais simples demonstrada. Evitar cartões de métricas redundantes, expansores aninhados sem necessidade, avisos repetidos e explicações internas. Preservar acesso ao diagnóstico completo, memória de cálculo e conciliação.
- Preservar avisos acionáveis sobre duração italiana incompatível, parcelas pendentes e rascunhos; orientar para corrigir a distribuição sem sobrescrever plano ou descartar escolhas. Não recalcular com roteiro inventado.

## 7. Consistência transversal e integração

Revisar Visão financeira, Cotações (quatro abas), Simulações, Despesas/distribuição italiana, planejamento de moradia, agenda de revisão, alternativas de roteiro e navegação/handoff. Usar vocabulário único para consulta, preparação, simulação, aplicação e adoção. Uma fonte canônica por valor; nenhuma segunda conta no componente visual. Reusar tema/componente UX149. Evitar CSS global frágil, redesign de telas não afetadas e abstrações prematuras.

FIN15B #479 é responsável pela coleta, qualificação, faixas e confiabilidade de hospedagem. UX150 não deve duplicar pesquisa, mudar critérios de amostragem, tocar catálogos ou alterar produtores financeiros desse PR. Conferir diffs concorrentes antes de cada incremento; compatibilizar por contratos existentes e repetir validação após eventual merge da FIN15B. Pesquisa logística italiana e comparação de bases são escopos independentes. Se for inevitável alterar cálculo ou contrato financeiro, parar, registrar impacto e propor PR separado ou obter autorização expressa.

## 8. Fase B — implementação incremental (somente após aceite da fase A)

B1: vocabulário, fontes e estados de Cotações; B2: hierarquia e acesso a histórico/auditoria; B3: consistência entre consumidores, navegação, regressões e acabamento. Ordem sujeita ao diagnóstico. Mudanças mínimas, commits pequenos, sem refactor genérico. Não alterar dados do plano real. Manter draft até gate final e decisão do mantenedor.

## 9. Critérios de aceite e validação

- Baseline financeiro antes/depois nas mesmas fixtures, câmbio, datas, roteiro e decisões: 15 dias Itália + 50 França (65 dias totais, 49 noites francesas quando aplicável), cenário legado de 70 dias, durações alternativas, projeção completa e incompleta, fallback, adoções manuais, revisão e remoção de adoção. Preservar resultados monetários, cobertura, unidade, incidência, provisões, taxas, reserva/caução e reconciliação; comparar ledger e consumidores. Qualquer delta material inesperado bloqueia aceite. Sem esconder divergência mudando expectativa de teste.
- Testar filtro de fontes (isoladas/combinadas), sem fontes pessoais, fontes duplicadas/inaplicáveis, coleção não carregada/vazia/erro, usuário não autenticado, troca de sessão/plano, cache inválido, refresh, concorrência e preservação de rascunho. Garantir que toggles/navegação não efetuam mutação nem adoção, chamadas privadas não implícitas e nenhuma escrita sem ação explícita.
- Testar jornada de cotação completa, compatibilidade de datas, preço, persistência e handoffs entre Cotações, Simulações e Visão financeira. Testar recuperação de pendências italianas e retorno à alternativa sem perder seleção.
- Testar terminologia e visibilidade do histórico; confirmar acesso aos detalhes de auditoria, ausência de conflito entre valores históricos e projeção atual, inexistência de saldo livre enganoso. Não desabilitar fallback legítimo.
- AppTest, testes unitários e de integração relevantes (FIN03/07/08/09/11/12/13, UX38/127/143/145/146/147/148/149 e HOUSING01 conforme inventário), replays existentes e CI completa no mesmo HEAD. Capturas antes/depois inspecionadas em desktop, ultrawide e mobile; avaliar tema, foco/teclado, contraste, hierarquia, largura, scroll e estados de erro. Medir reruns/requisições e benchmark quando pertinente. Não alegar validação por mera existência de artefatos.
- Review formal técnico/UX/financeiro/segurança após implementação, corrigir achados e repetir checks. Relatório final: matriz de aceite, arquivos, decisões, limitações, resultados de testes e evidências. Sem merge automático.

## 10. Entrega esperada da fase A

Documento de diagnóstico e proposta revisada no PR, com comparação de alternativas e esboços. Responder especificamente: quais conceitos históricos ainda são indispensáveis e por quê; se HOUSING01 e Minhas cotações realmente devem compartilhar a interface; como reduzir ações de carregamento sem romper privacidade; quais telas precisam mudar; o que manter; como provar que não houve alteração financeira. Aguardar aprovação explícita antes de iniciar B1.

## 11. Revisão do mantenedor — 16/12/2026 (precedência)

Leia a [revisão crítica preliminar da fase A](../audits/UX150_PHASE_A_CRITICAL_REVIEW.md), que incorpora os 19 itens da revisão e tem precedência em conflitos com esta proposta original. Em particular: não habilitar auto_load, não ativar market_inputs automaticamente, separar leitura autoritativa de gestão, distinguir indisponibilidade de adoção efetivamente ausente, corrigir a semântica do aluguel/moradia pelo housing_snapshot, preservar modo histórico funcional e cálculo necessário até demonstrar equivalência, meta sem valor imposto. Incrementos B1 histórico/vocabulário, B2 cotações, B3 moradia, B4 integração. O diagnóstico estático não substitui reprodução de navegador; workflow de baseline isolado adicionado para esse fim. Gate A aberto: inspecionar artefatos e completar diagnóstico antes de solicitar aceite da abordagem. Não iniciar código produtivo nem mergear.
