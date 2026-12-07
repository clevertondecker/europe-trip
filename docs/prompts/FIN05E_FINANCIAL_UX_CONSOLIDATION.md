# FIN05E — Consolidação da navegação e experiência financeira

**Status:** proposta para avaliação. Não implementar nem mergear sem autorização explícita. Depende das entregas FIN05A/B/C/D integradas à main. Base analisada: 7b9503d.

## Prompt de implementação
Atue como Staff Software Engineer Python/Streamlit e UX Designer especializado em arquitetura da informação. Consolide a experiência financeira do Europe Trip após FIN05A–D. O objetivo é que cada tela tenha uma finalidade clara, que as ações sejam fáceis de descobrir e que informações técnicas e históricas não disputem a atenção com decisões reais da viagem.

## Arquitetura da informação proposta
- **Visão financeira:** subtotal parcial, recursos sem/com reserva, distribuição, etapas e insights acionáveis. Próximas ações para simular, validar custos e abrir composição. Evitar duplicar listas extensas, formulários ou tabelas de origem.
- **Simulações:** comparação do roteiro salvo com alternativa, controles relevantes, efeitos por categoria, hipóteses adotadas e ações de restauração. Separar resultado atual e histórico; meta financeira sempre opcional.
- **Cotações e pendências:** pesquisas e cotações existentes, custos sem evidência suficiente, ações contextuais de validação/adoção e proveniência. Não misturar preço desconhecido com zero; separar custos, condições logísticas e necessidade de caixa. Carregamento privado continua explícito, com estados vazio, erro e acesso não disponível.
- **Memória de cálculo:** composição reconciliada, fontes, condições, hipóteses e referência histórica de R$60/70 mil. Explicar diferenças de escopo e reconciliação, com tabela completa e sem sugerir somar projeções. Preservar funções existentes e acesso à planilha.

Avaliar, com base no resultado de FIN05A–D, se Cotações e pendências e Memória de cálculo justificam tarefas públicas próprias ou funcionam melhor como páginas secundárias por CTA. Preferir menor número de níveis, evitar duplicação de rotas e não criar um segundo roteador. Documentar a decisão e os fluxos antes de alterar navegação; se houver mudança significativa em relação à proposta aprovada, registrar para avaliação do proprietário.

## Implementação e reaproveitamento
- Inspecionar app.py, ux64_navigation_model.py (PUBLIC_TASKS, TARGETS, public_task, select_public_task), ux_navigation.py e mecanismos atuais de estado/navegação; budget_sections_ui.py, route_budget_ui.py, quote_research_ui.py, financial_dashboard_model/UI e módulos FIN05B–D após integração. Identificar todos os CTAs, handoffs, deep links, rotas legadas, testes e consumidores antes de mover componentes.
- Manter um único modelo de apresentação e motor financeiro, com o mesmo subtotal parcial em todas as superfícies. Compartilhar componentes quando apropriado, sem montar widgets repetidos na mesma página.
- Reduzir seções expansíveis redundantes; agrupar tecnicalidades em seções coesas. Usar design system atual, tamanhos tipográficos, densidade, contraste e linguagem consistentes. Desktop e largura reduzida devem manter legibilidade; não depender somente de cor.
- Guiar o usuário por tarefas e decisões, não por códigos internos FIN/REC. Estados vazio/indisponível/parcial/erro, navegação de retorno, continuidade de hipóteses e restauração precisam ser explícitos.
- Preservar compatibilidade das rotas e handoffs legados, retorno de pesquisas de cidade-base, cotações privadas, grupos de passeios e configurações. Manter isolamento por identidade e roteiro; não adicionar persistência paralela.
- Remover somente wrappers, textos e componentes comprovadamente redundantes depois de mapear consumidores. Não eliminar alertas de validade e escopo, referências históricas ou funcionalidades existentes para simplificar visualmente.

## Critérios de aceitação
- Em uma leitura rápida, o casal entende o subtotal, suas maiores despesas, o que falta validar e o próximo passo. Cada tarefa financeira tem objetivo distinto.
- Não existe informação essencial escondida exclusivamente em um conjunto de expansores; memória de cálculo continua acessível e completa.
- Valores, proveniência, faixas e estados permanecem iguais entre telas e navegação de ida/volta; nenhuma ação exploratória altera o roteiro salvo.
- Navegação pública/legada, handoffs REC04/REC08 e ações contextuais funcionam sem atalhos quebrados, widgets duplicados ou perda de estado.
- Usuário pode acessar cotações e pendências sem expor dados privados, voltar à simulação e conferir a composição reconciliada.
- Interface consistente, responsiva e acessível; sem regressões funcionais.

## Testes e entrega
- Mapear fluxos e contratos de navegação antes da implementação; testes unitários de roteamento e AppTest de ida/volta por todas as áreas, deep links/rotas legadas, mudança de plano/identidade, estados vazios, continuidade da faixa e simulação.
- Reexecutar FIN04A/B, FIN05A–D, UX64, UX84, UX94, UX121/127, REC03/04/08 e CONS01; manter invariantes de paridade, sem enfraquecer testes para ocultar regressões.
- CI completa e review rigoroso. Inspeção visual de todas as telas financeiras em navegador desktop e largura reduzida, se disponível; registrar capturas e limitações, não alegar inspeção não realizada.
- Registrar antes/depois, arquitetura de informação final, funcionalidades preservadas e pendências reais. Documentar qualquer alteração de escopo.

## Fora do escopo
Novo motor de cálculo, novos preços pesquisados, persistência de múltiplos roteiros UX134, adoção automática, alteração das regras financeiras ou refatoração global do aplicativo. Não iniciar antes de aprovação; atualizar branch com main após predecessores. Manter draft até revisão e validação.
