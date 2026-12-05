# REC12 — auditoria de lacunas da recomendação

## Objetivo
Reproduzir uma cesta regional de 13 destinos, com 3 imperdíveis (Interlaken,
Obernai, Strasbourg), através do mesmo motor e overlay REC06 usados pela
tela REC03A. A cesta é um exemplo anônimo e transitório, não um TripPlan.
O caso relatado na interface foi 0 recomendadas / 0 promissoras / 34 outras;
o resultado do código atual deve ser medido, não presumido.

## Diagnóstico estático confirmado
- REC03A chama `recommend_bases` com `current_projection_options()`.
- REC10 exige cobertura utilizável de 50% para promissora e 80% para
  recomendada, tomando o menor percentual simples/ponderado.
- Qualquer imperdível sem evidência utilizável veta ambas as categorias.
- Proximidade usa até 120 min por referência de ida ou destino local;
  predominância de referências acima de 180 min é sinal desfavorável.
- Os níveis REC11 não equivalem a confirmação de operação em 2027.
- O custo, retorno, frequência e última milha não são resolvidos pela
  classificação REC10.

## Execução e leitura
`python -m tools.audit_rec12_recommendations --pairs` produz JSON com:
- universo, escopo, classificação por base e motivos simultâneos de veto;
- cobertura simples, ponderada, imperdíveis, proximidade e trajetos faltantes;
- por destino, total de lacunas, veto obrigatório e ganho/perda REC06;
- evidência efetivamente selecionada, flags REC11 e referências anexadas;
- ablação com REC06 desligado, no mesmo motor e escopo (não é histórico);
- bases que passariam pelo menos a promissoras removendo exclusivamente
  o veto dos imperdíveis, hipótese diagnóstica sem alterar a política.

A suíte existente executa o caso real e imprime REC12_AUDIT para inspeção
dos resultados no log da CI, sem depender da contagem atual de recomendadas.
O CLI também inclui cada par, com fonte e flags, quando solicitado.
Não há rede, integração de interface, escrita no plano, dados inventados,
alteração de limiares ou classificação automática por proximidade geográfica.
Evidência anexada não significa que deveria ser promovida.

## Próximas decisões, somente após os resultados
1. Priorizar lacunas de imperdíveis nas bases já favoráveis.
2. Investigar perdas de projeção, conflitos e referências anexadas não usadas.
3. Se houver candidatas bloqueadas exclusivamente pelo veto obrigatório,
   avaliar uma categoria explicitamente condicional sem relaxar a recomendação forte.
4. Tratar grupos de passeios e custos em tarefas posteriores, sem alterar o
   significado de uma rota qualificada.
