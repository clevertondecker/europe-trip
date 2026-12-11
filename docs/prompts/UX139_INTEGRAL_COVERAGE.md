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

## Ajustes de review — cobertura e baseline
- Distinguir ferrovia documentada de ferrovia utilizável por `usable_time()`, `time_evidence_disputed()` e contratos vigentes. Reutilizar `rail_pending_state()` de UX133A, examinando suas limitações; não criar classificador paralelo nem alterar REC10. Se alternativa integral for qualificada pelo contrato vigente, contar uma vez mesmo com ressalva ferroviária; se o contrato rejeitar a alternativa, preservar a pendência.
- Agregados mutuamente exclusivos por direção (local separado, ferrovia utilizável, outra opção integral qualificada, divergente/inconclusiva, lacuna efetiva); flags documentais e de divergência independentes. Preservar denominadores históricos; ida, retorno e bilateral não são intercambiáveis. Testar disputa com e sem alternativa válida, ausência de retorno e paridade de filtros/detalhes/pendências.
- Baseline reproduzível pelo produtor existente: base, destino, sentido, referências, modalidade, opção integral, divergências e motivo da lacuna. Exportar diagnóstico sem novo catálogo; DATA56 consome o mesmo recorte. Demonstrar diferença documental/utilizável sem atribuir ganho a novas pesquisas; registrar limitações e gates CI/QA. Sem merge automático.
