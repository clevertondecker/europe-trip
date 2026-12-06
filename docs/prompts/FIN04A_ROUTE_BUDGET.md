# FIN04A — Estimativa financeira orientada pelo roteiro

Objetivo: responder quanto será necessário para a viagem escolhida, sem limitar o cálculo aos cenários históricos 60k/70k. Preservar UX127/FIN03A/FIN03B e planilha oficial.

## Entrega inicial
- Separar projeção histórica de subtotal baseado no roteiro em Orçamento → Resumo financeiro e Simulações.
- Reutilizar scenario_total como base de despesas, com dias reais na visão do plano; em simulação personalizada, preservar substituições efetivamente adotadas (moradia, Itália, alimentação, câmbio, reserva).
- Reutilizar planned_outing_costs / package_cost para destinos europeus selecionados; substituir integralmente a rubrica de passeios pela soma monetária disponível, não por max(verba, subtotal). Não acumular provisção com os mesmos bilhetes. Um retorno ilustrativo por destino, não por atração. Exibir condições, preços faltantes, pernoites a verificar.
- Não inferir preços ferroviários a partir de duração, nem assumir zero para custos desconhecidos. Exibir subtotal parcial com ressalvas e faixa opcional explicitamente informada pelo usuário para custos adicionais, sem alterar o plano. A meta é apenas comparação posterior.
- Quando o catálogo/seleção for inconsistente, não emitir subtotal de roteiro como se válido.
- Testar mudanças de destinos com valor abaixo da provisão anterior, remoção, ausência de preço, duração, câmbio, meta independente, deduplicação e não mutação. CI antes de merge.

## Pendências futuras (fora da entrega inicial)
Pesquisa automática de tarifas completas de ida/volta, última milha e hospedagem externa, validação de descontos, deslocamentos agrupados (REC12D), adoção automatizada das cotações por categoria, estimativa de Itália por duração com evidência suficiente e integração ampla de preços locais por base. Sem presumir que as 19 durações DATA50B2 sejam tarifas. A faixa manual não é uma previsão pesquisada nem intervalo probabilístico.
