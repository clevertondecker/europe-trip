# FIN04B — Estimativa do roteiro em primeiro lugar

## Objetivo
Eliminar a predominância visual do teto histórico de R$ 60/70 mil. Usar o subtotal parcial FIN04A nas superfícies Planejar → Visão geral, Orçamento → Visão financeira e Simulações (roteiro atual, sem personalização). Diferenciar alternativa hipotética do plano salvo.

## Implementação e critérios
- Reaproveitar o mesmo modelo FIN04A e composição FIN03A, sem novo motor nem alteração de dados financeiros.
- Mostrar subtotal e pendências, sem tratar despesas desconhecidas como zero ou afirmar custo final.
- Referência histórica, gráfico e seleção de premissas históricas recolhidos nas simulações; preservar cálculos oficiais e testes de paridade histórica.
- Meta de comparação apenas por opção explícita na simulação, sem alterar o subtotal.
- Testar navegação real, paridade com e sem passeios e invariância à meta; preservar estado e restauração das hipóteses.

## Limites
O orçamento continua parcial, com provisões herdadas, e não representa cotação final. Não expandir pesquisa de preços neste PR. Validação automatizada e inspeção visual ainda necessárias. Não mergear sem autorização.

## Revisão e correções
- CI anterior: falhas confirmadas em dois testes UX121 por legenda antiga e mock do modelo substituído.
- Detalhamento legado usa a mesma composição do roteiro, com a referência histórica separada; o acesso compacto aponta para a Visão financeira pública.
- Resultado resumido acima dos controles; composição, distribuição e referências em seção própria abaixo dos controles.
- Duração padrão igual à etapa real do roteiro, sem alterar o cálculo histórico preservado.
- Sem contagem enganosa de pendências; estado vazio separado, alertas locais e custos condicionais preservados.
- Preparação compartilhada, testes de duração não padrão, paridade no detalhamento e ordem da apresentação.

## Ajustes finais
- Excedente de bilhetes e seus avisos recolhidos em seção explicitamente histórica; controle manual de variação de passeios identificado como histórico.
- Faixa hipotética válida exibida junto ao subtotal, sem duplicar a soma; campos vazios, faixa inválida e opção desativada não exibem resultado antigo.
- Testes cobrem posição, invalidação, restauração e independência do subtotal ao alternar o excedente histórico.

## Integração com CONS01
- Mantida a API compartilhada itinerary_projection_inputs/current_itinerary_projection de CONS01, sem helper concorrente.
- Subtotal em métrica nas quatro superfícies, sem teto/margem no resumo; reconciliação histórica completa preservada no detalhamento recolhido, com aviso de não somar as projeções.
- Mantidos os contratos de consistência e demais mudanças da main. Nova CI obrigatória no merge commit.
