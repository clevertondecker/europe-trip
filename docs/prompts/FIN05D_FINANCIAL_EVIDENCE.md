# FIN05D — Evidências, cotações e evolução das provisões financeiras

**Status:** proposta para avaliação. Não implementar nem mergear sem autorização explícita. Depende do FIN05A/B/C integrados à main. Base analisada: 7b9503d.

## Prompt de implementação
Atue como Staff Software Engineer Python/Streamlit, especialista em modelagem de custos de viagens e qualidade de dados. Integre as pesquisas e cotações existentes ao dashboard e simulador FIN05, permitindo ao casal identificar e substituir provisões históricas por hipóteses mais fundamentadas. Preserve rigor financeiro: evidência de uma tarifa, anúncio ou cardápio não equivale a custo completo confirmado em 2027.

## Foco e ordem de trabalho
Primeiro auditar os dados e contratos atuais. Entregar uma matriz por categoria indicando o que já pode ser usado, o que exige transformação/reconciliação, o que é apenas referência e o que permanece desconhecido. Priorizar por impacto financeiro e qualidade real da fonte, não por quantidade de registros.
- Moradia: reaproveitar FIN02, cotações privadas e evidências REC08 (incluindo janelas, noites e condições de cobrança). Prioridade pela duração da viagem e impacto financeiro.
- Alimentação: referências de supermercado, cardápios e hipóteses de consumo do casal. Não transformar preço unitário de um produto ou prato em custo diário sem cesta/frequência explicitamente definida.
- Passeios: usar FIN04A e as atrações selecionadas. Reaproveitar referências tarifárias qualificadas, sem confundir tempo de viagem GTFS com preço, sem extrapolar tarifas de ida para volta não documentada, sem dupla cobrança por destino/agrupamento. Respeitar estratégia REC12 existente; integração futura não autoriza presumir economia.
- Itália: preservar FIN03B e o planejamento italiano; distinguir hospedagem, bilhetes e demais despesas, validade da duração escolhida. Evitar sobreposição com passagens/transportes entre etapas.
- Passagens e logística: reaproveitar referências LOG02/REC08 quando o escopo for compatível; não somar traslado/trecho já contido na verba de voos. Seguro, taxas e demais categorias continuam provisões se não houver evidência suficiente.
- Caução reembolsável: necessidade de caixa separada, nunca despesa do subtotal; taxas não reembolsáveis devem ser reconciliadas explicitamente.

## Experiência de adoção
Na categoria pertinente, apresentar provisão atual, evidência candidata, proveniência, escopo, data, moeda, composição/inclusões, condições e lacunas. Quando elegível, oferecer ação explícita "Usar nesta simulação", com prévia de substituição (antes, depois e delta) e desfazer. Se a evidência não for suficiente, mostrar como referência para pesquisa, sem permitir adoção enganosa. A adoção modifica somente a alternativa transitória por padrão; não alterar plano salvo, planilha histórica, arquivos de dados ou cotações sem ação de confirmação específica. Reutilizar o fluxo existente de cotações pessoais e isolamento de identidade/plano; não copiar cotações privadas para arquivos do repositório.

## Arquitetura e regras
- Investigar rec08_economic_comparison_model.py (housing_window, project_economics, planning_references, accepted_estimate, planning_entries, compare_stay_scenarios), quote_research_ui.py (private_quote_collection/render_quotes_summary/render_quotes_details), FIN02, FIN03B/italy_budget_ui.py, route_budget_model.py, budget_composition_model.py, unified_budget.py, handoffs REC04/REC08, catálogos e fontes tarifárias existentes. Reaproveitar modelos e validações antes de criar helpers.
- Implementar somente adaptadores de evidências e de substituição necessários, com contratos semânticos estáveis, sem novo motor de orçamento. O cálculo final continua nos componentes financeiros existentes, com reconciliação em centavos.
- Elegibilidade deve considerar categoria, base, escopo e datas, janela/noites/duração, quantidade de viajantes, unidade, moeda/câmbio, nível de evidência, inclusões e duplicação. Documentar origem e data de consulta; não promover nível por inferência. Preservar referências históricas e distinguir preço pesquisado, hipotético, adotado e confirmado/contratado.
- Prevenir adoção duplicada de cotações, sobreposição de taxas, reserva, alimentação e transporte. Invalidação quando o contexto mudar; revisão manual de evidências incompatíveis. Projeção sem fonte adequada permanece provisão/pendência. Nenhuma extrapolação automática de intervalos como probabilidade.
- Não aplicar uma média de Airbnb, diária de hotel ou cardápio sem metodologia e compatibilidade. Não substituir os modelos de decisão de cidade-base por uma ordenação de preço incompleto.
- Organizar a entrega em fatias por categoria (moradia primeiro; demais somente se a auditoria comprovar viabilidade) e registrar limitações/dados faltantes, sem inventar números para cumprir cobertura.

## Critérios de aceitação
- Usuário consegue entender de onde vem cada hipótese e seu impacto, adotar/reverter uma evidência elegível sem tocar no roteiro salvo e sem dupla contabilização.
- Subtotal e deltas reconciliam com FIN05A/C; qualidade FIN05B reflete origem real e estados mistos.
- Cenários com taxa incluída, taxa adicional, caução, mudança de cidade/dias/câmbio, preço por pessoa/casal, ida/volta, dados parciais, referências antigas e fontes ausentes são tratados com segurança.
- Cotações privadas e estado de simulação não vazam entre contas ou roteiros. Handoffs existentes continuam funcionando.
- Evidências não adotáveis aparecem com motivo acionável; sem falsa confirmação de preços 2027.

## Testes e entrega
Testes unitários de elegibilidade, escopo, moeda/unidade, janela, normalização, substituição, dedução, reversão e invalidação; fixtures de fontes reais representativas e casos negativos. AppTest de adoção/reversão, impacto na comparação, mudança de contexto e privacidade; regressões FIN02/03/04/05, REC03/04/08, CONS01. CI completa, revisão rigorosa, validação visual quando possível. Registrar matriz de viabilidade, mudanças e limitações.

## Fora do escopo
Coleta massiva de novos preços, scraping, reservas/contratações automáticas, cobertura artificial, persistência de múltiplos cenários UX134, novo motor financeiro ou alterações automáticas no orçamento salvo. Atualizar branch depois dos predecessores, manter draft e aguardar autorização.
