# DATA43A — critérios e plano de implementação

Objetivo: submeter 100% dos pares e alternativas retornadas à auditoria técnica e de plausibilidade, sem prometer veracidade de horários. Preservar DATA42, REC06/10/11, recomendador, catálogo e política de uso do provedor.

1. Reutilizar inspect_batch/summarize; preservar estados de coleta e adicionar diagnóstico por par e alternativa. Separar local, faltante, pendente, inválido, inconclusivo, plausível não confirmado e revisão.
2. Distância geodésica aproximada e velocidade mínima necessária, caminhada, zero, duração longa, trocas numerosas, duplicatas e dominância. Limites heurísticos, sem veto automático.
3. Impedir manifests adulterados, metadados malformados e JSON ambíguo; manter denominador, não confundir ausência de resposta com ausência de serviço.
4. Comparar controles a partir de bytes originais com metadados, parâmetros equivalentes e janela explícita, usando inspect_capture/compare_control. Mesmo roteador não é confirmação independente.
5. Reutilizar medição DATA40A para contexto documental; não comparar tempo agregado desde consulta com referência ferroviária sem equivalência de métrica, data e endpoints. Não criar outra política de admissibilidade.
6. CI offline: testes positivos, negativos, históricos, denominador e bundle portátil. Nenhuma nova requisição ou alteração da cobertura. Próximo incremento DATA43B coleta; DATA43C corroboração documental; DATA43D admissão.
