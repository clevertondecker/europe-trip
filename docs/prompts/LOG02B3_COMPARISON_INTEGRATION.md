# LOG02B3 — Chegada e retorno da Europa na decisão de base

## Escopo e decisões
Reutilizar exclusivamente LOG02B1/B2 e o comparador UX135. Exibir apenas as bases selecionadas em Minha comparação > Logística, após a matriz, com resumo de Roma/Nápoles, aeroportos de retorno direto/com conexão/anunciado e sinalização de sazonalidade. Detalhes expansíveis: tempos por sentido e natureza da evidência, fontes, amostras, preços por pessoa e casal, corredores ferroviários gerais (sem inventar conexão à base). Não mostrar horários de voo nem estimar porta a porta. Aeroporto BSL/MLH/EAP é um só.

Em Orçamento > Simulações, usar a base hipotética e período/câmbio existentes. Mostrar somente referências de ida de pares aeroportuários com acesso documentado no sentido correto. Não transformar mercados urbanos/ida e volta em tarifas de trecho. Valores EUR podem ser exibidos em BRL pelo câmbio hipotético; sem conversão inventada de USD. Não há evidência integral de Brasil–Itália, Itália–base e retorno incluindo todos os traslados e bagagens. Portanto manter provisão agregada existente e orientar o ajuste manual de diferença já existente: nenhuma adoção automática, nova fórmula, estado privado ou dupla contagem. Sem novo painel no Resumo/Custos para evitar repetição da informação e trabalho em toda rerun. A pesquisa é independente da projeção econômica e falhas não bloqueiam matriz ou orçamento.

## Validação
Testes de seleção das 34 bases, sazonalidade, rota anunciada, correspondência de preços, câmbio, imutabilidade e renderização Streamlit. Estender integração UX135 para verificar presença apenas em Logística e sobrevivência à indisponibilidade econômica. CI e revisão final obrigatórias antes do merge. Não houve validação visual no Cloud nem execução local neste commit.
