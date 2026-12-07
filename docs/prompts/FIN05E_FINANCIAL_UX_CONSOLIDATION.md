## FIN05E — Reserva condicional de consolidação

**Status:** planejamento em draft, não implementar como etapa obrigatória. Arquitetura de informação inicial migrou para FIN05A; tarefa Cotações e handoffs para FIN05D; comparação e navegação contextual para FIN05C. Nenhum deles depende deste PR.

### Jornada e decisão pós-entregas
Após FIN05A (#391), FIN05D (#394) e FIN05C (#393), executar validação real: Strasbourg, 15 dias Itália + 60 na Europa, casal, apartamento inteiro, trabalho remoto, passeios parcialmente precificados, alternativas Mulhouse/Colmar. Dados existentes ou hipóteses explícitas; não inventar preços.
- Visão financeira: entender subtotal, maiores despesas, estado, reserva/caução, prioridades.
- Cotações: referências públicas sem carregamento privado; carregar/gerenciar privadas opt-in; comparar imóveis compatíveis, selecionar um, revisar taxas e prévia, adotar no simulador existente.
- Simulações: comparar roteiro atual e alternativa, alterar base/duração, verificar deltas e desconhecidos, voltar à cotação sem perder seleção, revisar Itália, restaurar.
- Memória de cálculo acessível e reconciliada, como detalhamento secundário. Preservar rotas legadas e nenhum segundo roteador. Não criar quarta tarefa pública salvo necessidade demonstrada.

### Validação
Inspeção em navegador desktop e viewport estreito, screenshots antes/depois se ambiente permitir. Avaliar ações, trocas de página, repetição, campos simultâneos, cópia manual e compreensão. AppTest/CI não substitui navegador. Estados vazio/erro/indisponível/incompatível, privacidade, continuidade de faixa, conta/roteiro/restauração. Paridade em centavos, reserva única, caução fora, meta opcional, custos desconhecidos não zero, nenhuma mutação automática. Registrar bloqueios visuais.
Somente se houver problemas residuais relevantes, propor escopo mínimo com evidência e aprovação antes de implementar. Caso contrário, propor encerramento deste PR e FIN05B sem código redundante. Não abrir outra entrega por obrigação nem mergear sem autorização.
