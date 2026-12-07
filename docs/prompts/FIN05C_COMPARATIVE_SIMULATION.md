# FIN05C — Simulação comparativa orientada a decisões

**Status:** proposta para avaliação. Não implementar nem mergear sem autorização explícita. Depende do FIN05A/B integrados à main. Base analisada: 7b9503d.

## Prompt de implementação
Atue como Staff Software Engineer Python/Streamlit, UX Designer e especialista em planejamento financeiro de viagens. Redesenhe a tela Simulações para que o casal compare o roteiro salvo com uma alternativa e entenda o impacto de escolher outra cidade-base, mudar a duração da viagem ou ajustar despesas. As capturas atuais mostram controles desabilitados, excesso de texto e expansores; o objetivo é uma experiência de decisão, não uma simples lista de variáveis.

## Experiência pretendida
1. Apresentar lado a lado o roteiro salvo e a alternativa, com cidade-base, dias na base, dias na Itália, duração total, subtotal parcial e reserva, além da faixa opcional quando aplicável e comparável.
2. Destacar diferença aritmética entre subtotais comparáveis, com sinais claros ("a alternativa considera R$ X a mais/menos"). Não chamar de economia confirmada, não tratar custos faltantes como zero e não ranquear cidades com escopos incompatíveis.
3. Editar a alternativa por controles imediatamente úteis: cidade-base, duração e hipóteses de moradia/alimentação/transporte/câmbio/reserva. Evitar uma página inteira de widgets desativados; apresentar ação clara para iniciar uma alternativa, controles ativos no modo correspondente e possibilidade de restaurar o roteiro salvo.
4. Mostrar "O que mudou?" por categoria, ordenando as diferenças relevantes. Mostrar provisões herdadas e evidência ainda não incorporada; igualdade de valores herdados não prova que duas cidades custam o mesmo.
5. Manter ajustes menos frequentes em seção de personalização; referências históricas e memória de cálculo ficam secundárias. Meta financeira opcional, sem restringir a projeção. Preservar funcionalidades FIN01/FIN02/FIN03A/FIN03B/FIN04A/FIN04B e handoffs REC04/REC08.
6. Duração italiana: permitir alternativa apenas se o fluxo de hipótese puder manter escopo, validação e composição coerentes. Investigar a integração com FIN03B; nunca aplicar automaticamente verba de 10 dias para 15 como se fosse preço ajustado. Se a adoção segura da hipótese italiana exigir trabalho adicional, mostrar divergência claramente e separar a implementação em subetapa revisável dentro do FIN05C, sem prometer precisão falsa.

## Arquitetura e reaproveitamento
- Inspecionar app.py (Simulações), route_budget_model.py (itinerary_projection_inputs, route_budget_projection, current_itinerary_projection), unified_budget.py, budget_composition_model.py, italy_budget_ui.py, rec04_simulation_ui.py, rec08_economic_comparison_model.py, ux_widget_state.py, contratos FIN03B e UX127.
- Reaproveitar as funções puras e componentes FIN05A/B. Criar modelo comparativo de apresentação somente quando necessário: recebe duas projeções reconciliadas, alinha grupos por chave semântica estável e calcula diferenças em Decimal/centavos. Não criar motor financeiro.
- Roteiro salvo permanece imutável; alternativa transitória mantém chaves de estado, isolamento por identidade/plano e continuidade da navegação. Separar duração total, duração da base, janela de hospedagem e etapa italiana. Respeitar validação do TripPlan salvo (65–75 dias, Itália 8–15 conforme main analisada) e o caráter exploratório dos limites atuais de simulação (40–80 dias na base). Não adotar automaticamente alternativa fora do domínio salvo.
- Reutilizar a projeção e hipóteses já calculadas para a alternativa; não recalcular por uma terceira fórmula nem renderizar widgets em duplicidade. Inicialização sem alteração deve reproduzir a projeção atual onde escopo/premissas forem iguais. Se o usuário chega por handoff de cidade, respeitar cidade, duração e premissas recebidas.
- Comparar subtotais e diferenças por categoria apenas com estados e escopos explicitados. Para dados indisponíveis ou categorias parcialmente conhecidas, mostrar "não comparável" ou "diferença parcial das parcelas consideradas" sem preencher lacunas. Explicar diferenças de moeda, datas, noites, quantidade de viajantes e cobertura de destinos.
- Não somar faixas adicionais duas vezes nem carregar hipóteses de passeio para outro escopo incompatível. Não exigir meta financeira nem alterar o plano salvo por navegar.

## Critérios de aceitação
- Ao abrir Simulações, o usuário entende a base atual, escolhe alternativa, vê os efeitos por categoria e restaura o cenário original sem perda do roteiro.
- Valores e diferenças reconciliados com o mesmo ledger, inclusive negativos/deduções, reserva, caução fora do total e alterações de câmbio.
- Alterações de base, duração, aluguel e passeios respeitam as condições de fonte e escopo; casos sem evidência não geram falsa economia.
- Preservar simulação avançada, FIN03B, restauração, conta/roteiro, referências históricas e handoffs REC04/REC08/LOG existentes.
- UI desktop e largura reduzida: comparação e controles principais visíveis, hierarquia clara, sem duplicação de cartões/avisos técnicos.

## Testes e entrega
Testes unitários da comparação (mesmo cenário delta zero, alterações por categoria, soma de deltas, None/indisponível, deduções, escopo incompatível e faixas opcionais); AppTest da navegação real, cenário inicial, alteração de base/dias/aluguel, restauração, FIN03B, cotações/hand-offs, meta opcional e imutabilidade. Preservar regressões FIN01–FIN05A/B, UX127, UX94, REC03/REC04/REC08 e CONS01. CI completa, revisão rigorosa e inspeção visual em navegador quando disponível. Registrar bloqueios e decisões.

## Fora do escopo
Adoção automática de novos dados (FIN05D), persistência de múltiplos cenários ou alteração da estrutura TripPlan/UX134, pesquisa externa, remodelagem total da navegação (FIN05E). Manter draft; atualizar com a main após FIN05A/B. Não começar sem aprovação.
