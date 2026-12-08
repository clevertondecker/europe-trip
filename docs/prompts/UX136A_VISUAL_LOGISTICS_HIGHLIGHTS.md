# UX136A — Destaques logísticos visuais

## Objetivo
Após UX136 (#401), substituir a lista textual de Principais diferenças por uma síntese visual compacta. Base: screenshot Strasbourg × Mulhouse e proposta aprovada pelo usuário. Não alterar seleção, ranking, dados, modelos, matriz, orçamento, roteiro, demais áreas ou fontes. Sem coleta externa.

## Implementação
- Concentrar em practical_trip_comparison_ui.py. Reutilizar contrast_rows, prioridades, comparison_level/indicative_examples existentes. No máximo quatro cartões em grid responsivo (até dois quantitativos e dois indicativos; espaço livre pode ser usado por mais quantitativos). Identificar as duas bases do par, direção, duração e tipo da referência; manter bandeiras e imperdíveis. Não declarar vencedora geral.
- Usar barras horizontais com uma escala comum no conjunto exibido, números explícitos, texto acessível, cor favorável somente em vantagem quantitativa validada; referências limitadas com cores neutras, sem delta ou indicação de vencedora.
- Agrupar Interlaken, Wengen e Lauterbrunnen somente se houver vantagem quantitativa exatamente equivalente no mesmo par, sentido, semântica e diferença. Prioridades distintas não impedem agrupamento visual, mas identificar cada imperdível individualmente. Mostrar valores reais de cada destino, sem somar ou multiplicar diferenças. Reunir ida e retorno comparáveis do mesmo destino e par em um cartão, sem inventar o sentido ausente. Não duplicar a mesma comparação em cartões.
- Preservar a seção Todas as diferenças comparáveis recolhida e fontes existentes. Se não houver vantagens válidas, mostrar referências indicativas elegíveis ou mensagem breve; não gerar gráfico enganoso. Sem imagens externas nesta etapa: ocupar menos altura e manter comparação rápida. 
- HTML escapado, CSS escopado/local, responsividade, contraste, labels textuais. Sem novos widgets ou mutação de estado. Testar 2–5 bases, prioridades mistas, agrupamento legítimo, direções, limites, referências não comparáveis, ausência de dados, conteúdo escapado. Preservar paridade e benchmark existente.
- PR draft; CI integral, benchmark, revisão visual pelo usuário após deploy; não mergear sem autorização.
