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

## Revisão de integração
- FIN03A fornece as linhas e origens da composição FIN04A; total reconciliado obrigatório na UI. A rubrica de passeios retirada é explicitamente composta por provisão proporcional, ajuste manual anterior e excedente anterior. Ajustes não são transferidos automaticamente; faixa manual nova apenas para pendências dos passeios.
- Resumo prioriza FIN04A, histórico fica expansível. Simulações mantém controles e apresentação histórica por compatibilidade UX127, com FIN04A antes do detalhamento simulado. Nomes canônicos; desconhecido/sem passeio distinguido de zero; visita pública sem ingresso não implica transporte gratuito. Itália 15 dias com verba de 10 dias gera aviso; hipótese FIN03B preservada e verificada pela composição.
- Escopo da hipótese adicional usa conta, plano, base, duração, datas de passeio, atrações, condições e câmbio; ignora revisão, observações, meta e referência histórica quando não afetam o escopo dos passeios. Limpeza via REC03A em troca de conta/restauração. Sem persistência. Agrupamento permanece fora do escopo.
- Testes de modelo e AppTest adicionados; CI obrigatória. Neste ambiente conectado não foi executado navegador; nenhuma evidência visual real produzida. Não alegar validação visual ou responsividade concluída.

CI inicial 47702549597: única falha real em ARCH15B, helper `_money` com nome reservado à apresentação. Substituído por validação `money_units.amount`, ajuste `money_delta` e conversão `known_brl`; preservado arredondamento de conciliação. Não alterado o teste arquitetural.

## Estabilização final
- Mensagem de ajuste anterior depende da disponibilidade real da faixa adicional; sem destinos, mantém ajuste na projeção histórica e orienta selecionar destinos, sem link/controle inexistente.
- FIN03A fornece reference_italy_days a partir do cenário (fallback histórico de 10 dias); FIN04A consome o metadado reconciliado e usa a mesma duração no rótulo e aviso, sem alterar rubrica canônica nem valor.
- Hipóteses adicionais usam ux_widget_state.widget_state e chaves shadow de sessão, limpas pelo ciclo REC03A existente. Permanecem quando widgets são desmontados e remontados, desde que o escopo seja compatível. Sem persistência externa.
- Detalhamento simulado histórico recolhido em expander na tela de Simulações. Não alteradas fórmulas financeiras, nem removidos controles e valores.
- Validação visual local: Chromium disponível, mas Streamlit não instalado e checkout GitHub indisponível por DNS neste ambiente. Sem screenshots reais; não confundir AppTest com inspeção visual.

Validação anterior aos ajustes finais: HEAD f990d9c, workflow 47703803632, seis jobs aprovados. Testes novos: referência italiana 12 dias e fallback, orientação com/sem destinos, restauração de widgets após desmontagem, navegação real Visão financeira → Simulações → Visão financeira → Planejar → Visão financeira, valores da faixa, troca de meta, câmbio, revisão, destinos, conta e limpeza na recuperação real UX122. CI do novo HEAD exigida; não confundir aprovação anterior com aprovação final.
