# FIN10 — Realismo financeiro do roteiro agrupado

## Objetivo
Evoluir a projeção fundamentada para contabilizar os percursos, pernoites e saída final efetivamente planejados, em vez de substituir grupos por bate-voltas fictícios. Corrigir a lacuna constatada na auditoria integrada FIN09: um grupo de vários destinos pode ter despesas relevantes ainda não quantificadas, mesmo com reserva calculada.

Base de revisão: main 90626ca (FIN09D). Ler AGENTS.md e docs/POLITICA_CONECTIVIDADE_HABITUAL.md. Implementação em etapas dentro deste PR, sujeita à aprovação do escopo. Não mergear automaticamente.

## 1. Diagnóstico e contrato mínimo
- Auditar UX48/TripPlan, REC12C directed_strategy_legs, REC08 comparison_basket, LOG01D/DATA26B, outing_financial_projection, route_budget_model, itinerary_flow_model, calendário, adoções e FIN09D.
- Reutilizar a composição direcional do REC12C; distinguir grupo editorial, percurso contínuo, bate-voltas independentes e saída final sem retorno à base. A ordem da lista e as notas atuais não comprovam uma estratégia.
- Verificar primeiro se existe contrato de escolha estruturada. Se não existir, propor extensão opcional mínima da UX48 para estratégia explícita e atribuição de local/noites de hospedagem. Manter compatibilidade de leitura/exportação/restauração dos grupos antigos; sem inferência por texto livre, migração obrigatória ou escolha automática. Não duplicar o TripPlan.
- Grupos antigos sem decisão suficiente continuam pendentes; nome e notas não alteram o escopo financeiro. Alteração material de percurso, base, datas, noites ou hospedagem invalida hipóteses incompatíveis, sem perder escolhas não relacionadas.
- Antes de alterar schemas persistidos ou criar uma representação de saída final que exija mudança arquitetural relevante, documentar o contrato e obter aceite do mantenedor.

## 2. Percurso e tarifas
- Percurso contínuo explicitamente confirmado: base → primeira visita → trechos internos → última visita → base. Bate-voltas explicitamente independentes: ida e retorno por visita, em datas compatíveis. Não usar ordem editorial como confirmação.
- Reusar produtores e validadores direcionais existentes; consultar pares exatos, estações, moeda, classe, unidade, data da observação e condição. Não inverter tarifas, multiplicar ida para presumir volta, transformar duração em preço ou escolher automaticamente menor preço anunciado.
- Separar preços publicados, condicionais, descontos e passes. Só incluir passe se houver escopo, elegibilidade, período e cobertura demonstrados, sem cobrar novamente os trechos cobertos. Não implementar otimizador de passes.
- Datas incompatíveis, percurso incompleto, origem ou destino divergente e referências não qualificadas ficam explícitos como pendentes. Somente parcelas demonstravelmente não sobrepostas podem integrar o ledger parcial.
- Adoções anteriores incompatíveis com a estratégia passam a revisão, sem exclusão silenciosa.

## 3. Pernoites e alimentação
- Contabilizar o número de quartos/noites do grupo uma única vez, mediante atribuição estruturada a local e datas. Não cobrar uma noite por destino, nem escolher hotel arbitrariamente. Verificar quantidade de viajantes, categoria, janela sazonal, moeda, tributos, condições e disponibilidade.
- Reutilizar evidências FIN09B e faixa FIN09D; preço central é hipótese indicativa. Preservar comportamento para destino único, sem inventar quarto/diária, sem deduzir moradia principal já contratada. Caso o local esteja indefinido, indicar noites pendentes sem lançar valor zero.
- FIN09A já cobre alimentação durante a temporada. Somente diferencial de ocasião comparável e explicitamente selecionada poderá ser acrescentado; preservar cesta doméstica e não duplicar refeições.

## 4. Pesquisa focal e retorno
- Inventariar evidências existentes antes de coletar. Priorizar exemplos sintéticos representativos dos corredores Colmar–Jungfrau, Colmar–Luxemburgo/Vianden, Alsácia, Freiburg/Basel, conexão final a Paris e ingressos selecionados. Coletar apenas lacunas materiais; fontes oficiais de operadores/hospedagens/atrações, condições e datas de observação. Horários não comprovam preços. Preservar política de conectividade habitual; não prometer tarifa, serviço ou disponibilidade em 2027.
- Investigar o contrato existente de checkout, destino final, aeroporto, traslado Itália–França e verba aérea. Uma etapa final explicitamente escolhida precisa admitir deslocamento unidirecional e pernoites reais, sem retorno fictício à base.
- Não tratar destino obrigatório ou notas sobre Paris como reserva/itinerário confirmado. Não presumir que todos viajam via Paris. Validar calendário, janela de moradia contratada e escopo das passagens; não deduzir aluguel sem alteração contratual nem cobrar transferência duas vezes.
- Caso a etapa final exija mudança estrutural além do contrato atual, apresentar proposta e gate de aprovação, mantendo a lacuna visível. Não improvisar nova entidade paralela.

## 5. Integração financeira e UX
- Única composição FIN03A/FIN04A e produtor FIN09D. Usar rubrica de passeios ou rubrica canônica apropriada ao trecho final, com atribuição e proveniência inequívocas; não criar segundo ledger nem forçar toda despesa à mesma rubrica.
- Reconciliar valores por grupo/trecho com subtotal, moedas e centavos; preservar as despesas FIN07/08/09 fora do escopo. Provisão histórica residual não é evidência de cobertura; explicitar desconhecidos mesmo se a provisão for zero. Faixa FIN04A continua alternativa, sem duplicação; reserva e caução continuam distintas de despesas.
- Orçamento, Simulações e comparação de durações usam a mesma projeção. Cotações continuam por rubrica. Mostrar percurso escolhido, trechos incluídos/pendentes, pernoites, preço e fonte em apresentação compacta; não criar ranking de totais incompletos.
- Sem novos catálogos duplicados, motores, otimização, aumento arbitrário de margens, mudança de meta, ou reescrita das telas. Sem publicar arquivos privados, identificadores ou notas reais do usuário; fixtures sintéticas.

## 6. Validação e critérios de aceite
- Baseline antes de mudanças: FIN09B/D 45, 50 e 65 dias; subtotais R$ 88.974,90 / R$ 94.870,97 / R$ 103.457,34 no cenário de referência Sélestat, 15 Itália, 30 férias, EUR 6,30, CHF 7,10. Uma noite de Interlaken explicitamente atribuída acrescenta R$ 1.491 ao subtotal e R$ 213 de dispersão conservadora, sem duplicar hotel. Preservar baselines não afetados.
- Fixture sintética Colmar 15 Itália + 50 temporada, 20 férias totais, corredores representativos, escolhas explícitas e lacunas. Comparar antes/depois e informar subtotal, caixa recomendado, caução e despesas ainda desconhecidas; não rotular como orçamento privado real.
- Testar: grupo legado indefinido; contínuo vs independente; 0/1/2 noites; hotel único por grupo; mudança de estratégia, ordem, base, datas e noites; destino local, alias, grupo inválido/checkout; ida sem volta, referências concorrentes e passes; etapa final sem retorno fictício; adoções; restauração e privacidade; reconciliação e invalidação FIN04A; paridade entre consumidores; não mutação.
- Registrar evidências, decisões, replays observados, limitações e pendências em docs/audits/FIN10_GROUPED_ITINERARY.md. Rodar CI integral, benchmark aplicável, QA visual e review formal no HEAD final. Corrigir falhas antes do merge.

## Ordem de execução
A. Diagnóstico e contrato mínimo (sem alterar preços).
B. Escolhas estruturadas e composição direcional com testes.
C. Pesquisa focal, pernoites e integração ao ledger.
D. Etapa final/retorno: implementar somente se contrato aprovado e compatível.
E. UX, replays, revisão, correções e validação.

## Estado inicial
Este PR é um draft de proposta para revisão do mantenedor. Apenas documentação de escopo; implementação funcional ainda não iniciada. Gates de contrato e evidência são obrigatórios; CI verde de documentação não equivale a aceite funcional.
