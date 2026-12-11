# UX139 — Cobertura de transporte por modalidade

## Objetivo
Distinguir ausência real de pesquisa de uma referência integral (ônibus, trem + ônibus ou outras modalidades já aceitas). A tabela atual usa a cobertura ferroviária DATA24, de forma que Haut-Koenigsbourg, Riquewihr e Vianden podem apresentar 0% mesmo com opções integrais existentes.

## Contrato
- Reaproveitar a matriz canônica de DATA24 / UX132 / UX133A e a função REC10 select_integral_option; não criar novas regras de admissão.
- Preservar campos históricos e o denominador de pares não locais, sem alterar recomendações, orçamento, seleção ou roteiro.
- Exibir separadamente ferrovia, opção integral sem ferrovia utilizável, divergências e lacunas efetivas; opção integral não significa ferrovia nem viabilidade.
- Não contar um mesmo par duas vezes. Divergências devem continuar sinalizadas. Usar fontes e tempos já selecionados pelo contrato; não somar segmentos.
- Alinhar resumo, tabelas nos dois eixos, detalhes, filtros/ordenação e pendências sem esconder lacunas ferroviárias.
- Auditar as 34 bases × 59 destinos (ou população pública atual da main), com recortes idênticos. Mostrar antes/depois de cobertura ferroviária e cobertura de opções integrais; não vender mudança de indicador como nova pesquisa.
- Testes de denominador, local, disputa, dupla contagem, fonte, recortes vazios, navegação real e paridade da comparação. Benchmark e QA visual.
- Nenhum dado de transporte novo neste PR; DATA56 tratará a coleta residual.

## Critérios de encerramento
Projeção e UI consistentes, testes e CI aprovados, relatório por destino com lacunas reais e baseline disponível para DATA56. Sem merge automático.
