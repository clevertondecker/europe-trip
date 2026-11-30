# REC11A — auditoria de qualificação (sem alteração de produção)

Base de referência: main d2da3e1 após merge DATA39B #307. Overlay REC06 histórico reconstruído do DATA39A de5a1d4; projeção executada no motor/demais datasets atuais. Usa manifesto canônico data39b_fifth_scan_2026_11.json, sem fotografia duplicada. Nenhum dado REC06, REC10, REC02/REC07, orçamento, UI, limiar ou workflow alterado.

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

Usa projection_context/recommend_bases, validate_research e qualify existentes. A saída individual passa a ser opt-in em `python -m tools.audit_rec11_evidence --pairs` (REC11B/C); os testes mantêm a baseline agregada e o checksum de regressão do CI aprovado do #308. O relatório distingue fonte selecionada de anexos; REC11A_BASELINE reconcilia origens e confirmação cruzada de todos os utilizáveis (incluindo multimodais, outras projeções, vilarejos e local). Flags não exclusivas separam bloqueios da fonte selecionada e anexos, inclusive possível alternativa integral mascarada por trem disputado. Projeta overlay DATA39A e load_rec06() live separadamente; REC11A_LIVE_DELTA mostra ganhos/perdas de conjuntos, sem pressupor igualdade. REC11A_SCENARIO usa qualify com três durações hipotéticas, compara cobertura ponderada, proximidade e imperdíveis em duas prioridades, sem falsificar registros REC06. Não é nova política nem confirmação do nível B. O CI aprovado do #308 (46528559723) confirmou baseline 249/238/374 e cenário hipotético 241/374, sem promoção de dados. O overlay congelado é DATA39A; as demais projeções e o motor são os atuais.

## Próxima política a deliberar (REC11B–E)

A: evidência integral corroborada; distinguir segunda fonte independente e mesmo feed. B: amostra oficial integral, com identidades verificadas, data/calendário, pernas, acesso público, regras direcionais, margem de transferência explícita e ausência de conflito material; registrar limitações, não chamar de mínimo. C: opção integral secundária/legado, preservar origem, frescor, sem promoção automática a A/B. D: insuficiente, parcial, endpoints inválidos, conflito material, sem caminho integral. Local é categoria separada, não trem de zero minutos. Classificar confiança por evidência, não pelo simples fato de ter crosscheck; ausência não é corroboração. Definir elegibilidade por propósito: planejamento indicativo vs comparação ferroviária estrita vs confirmação operacional, sem nível numérico nem duplicação de motores. Avaliar conflitos reais antes de promover, inclusive acessibilidade, calendário, sazonalidade, modos e transferências. Preservar baseline histórica e medir nova cobertura indicativa em paralelo, explicitando delta metodológico, novos dados, regressões e categorias. Usar os três candidatos verificados de última milha como piloto; 17 restantes exigem análise de cada jornada, não admissão em lote. A decisão de política de produção e efeito sobre legado fica para REC11B, após medir este diagnóstico.

## Correções após review

Reaberto artefato 15428224083, SHA256 do relatório 7d1ff77caaf0bb33a306e3cc5f74540d47a5461a899858dc3da8a554fa13d7bb: candidatos, IDs, esperas e horários coincidem com manifesto canônico. Hash GTFS bruto declarado, não recalculado. Testes verificam origem e destino, ordem das pernas, duração, espera e última perna oficial. Proveniência multimodal testada com opções de mesma duração e fallback de vilarejo quando REC06 pendente. Transferências continuam hipóteses. Os resultados são logs de CI; nenhuma aceitação automática. REC11B precisa definir contrato, conflitos materiais e requisitos de evidência.
