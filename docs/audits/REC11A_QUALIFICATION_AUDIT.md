# REC11A — auditoria de qualificação (sem alteração de produção)

Base de referência: main DATA39A de5a1d4; auditoria do DATA39B #307 HEAD 1681306 consultada separadamente. O PR #307 ainda não estava mergeado ao iniciar este trabalho. Este PR independente não inclui o coletor nem reabre os 20 candidatos: contém apenas um teste diagnóstico, a pequena fotografia auditável de três candidatos do castelo e este documento. A fotografia é exclusivamente de teste e deve ser substituída por referência à evidência canônica quando o novo contrato for aprovado. Nenhum dado REC06, REC10, REC02/REC07, orçamento, UI, limiar ou workflow alterado.

## Diagnóstico

- REC06: `source_crosscheck_pending` bloqueia somente confirmação explicitamente pendente; ausência do campo não equivale a corroboração. 110 registros na baseline: 87 sem campo, 15 corroborados, 8 pendentes. Entre os 87 há 10 resumos não comparáveis e 2 capturas cache: não pressupor que todos sejam utilizáveis. Contar o que a projeção real seleciona, e não somar registros brutos.
- `_validate_legacy_reconciliation` exige serviço ferroviário direto para official_dated_rail_service, além de corroboração exata. Isso é legítimo para a reconciliação histórica que motivou o contrato; não reutilizar o tipo para jornadas com múltiplas pernas.
- `complete_nonrail_reference` e REC10 `_integral_option` dependem de no_time; um trem disputado pode mascarar uma alternativa integral. Não apagar nem sobrescrever o trem: avaliar alternativas fora da métrica exclusivamente ferroviária, uma vez por par.
- `_usable_time` exclui modalidade inconclusiva, cache não reproduzido, confirmação pendente, divergência histórica não reconciliada, conflito com legado e revisão não reproduzida. Manter os bloqueios materiais; separar diferença de métrica/data de um conflito real do mesmo serviço.
- REC10 cobertura simples e ponderada (menor), 80%/50%, todos imperdíveis avaliados, proximidade <=120 min, predominância >180 min: preservar. A cobertura de pares global não é a classificação individual da base. Nenhuma afirmação de 2027, retorno, frequência, tarifa ou viabilidade.

## Como reproduzir

```bash
PYTHONPATH=tests:. python -m unittest test_rec11a_qualification_audit -v
```

Usa projection_context/recommend_bases, validate_research e qualify existentes, reconstruindo a baseline histórica DATA39A a partir do snapshot DATA37 e promoções DATA39A. Imprime 374 linhas REC11A_PAIR (partição exclusiva REC10, flags diagnósticas não exclusivas, fonte selecionada, estado do REC06 anexo), REC11A_BASELINE (contagens reais por motivo) e dois REC11A_SCENARIO (prioridades uniformes e Paris imperdível). Não introduz motor ou ranking. Compara overlay ao live sem bloquear expansão futura por esse diagnóstico. O contrafactual injeta somente três durações na chamada de teste de _integral_option; nenhum tipo REC06 é falsificado, nenhum resultado é carregado pela aplicação. Conserva as células, comprova os três ganhos de pares e ausência de regressão ou mutação; os totais contrafactuais e categorias dependem da execução CI. Baseline esperada 249 documentados / 238 utilizáveis / 374; cenário condicional 241/374, não ganho real de pesquisa.

## Próxima política a deliberar (REC11B–E)

A: evidência integral corroborada; distinguir segunda fonte independente e mesmo feed. B: amostra oficial integral, com identidades verificadas, data/calendário, pernas, acesso público, regras direcionais, margem de transferência explícita e ausência de conflito material; registrar limitações, não chamar de mínimo. C: opção integral secundária/legado, preservar origem, frescor, sem promoção automática a A/B. D: insuficiente, parcial, endpoints inválidos, conflito material, sem caminho integral. Local é categoria separada, não trem de zero minutos. Classificar confiança por evidência, não pelo simples fato de ter crosscheck; ausência não é corroboração. Definir elegibilidade por propósito: planejamento indicativo vs comparação ferroviária estrita vs confirmação operacional, sem nível numérico nem duplicação de motores. Avaliar conflitos reais antes de promover, inclusive acessibilidade, calendário, sazonalidade, modos e transferências. Preservar baseline histórica e medir nova cobertura indicativa em paralelo, explicitando delta metodológico, novos dados, regressões e categorias. Usar os três candidatos verificados de última milha como piloto; 17 restantes exigem análise de cada jornada, não admissão em lote. A decisão de política de produção e efeito sobre legado fica para REC11B, após medir este diagnóstico.
