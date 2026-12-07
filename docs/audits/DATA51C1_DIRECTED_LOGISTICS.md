# DATA51C1 — Qualificação logística dirigida: ida e retorno

## Estado inicial / entrega incremental
Main inicial e5b80b6741dbffc4bf8b649fd85d77391c98e808 (DATA51A #396 mergeada). Autorizado começar a implementação; merge não autorizado. Primeiro medir a baseline real e gerar o lote 1 antes de pesquisa externa. A CI integrada publica DATA51C1_BASELINE, DATA51C1_ORIGINAL e DATA51C1_RUNTIME. Não afirmar novas admissões, metas atingidas nem concluir coleta antes dos resultados.

## Escopo aprovado
34 cidades, 13 destinos da cesta pública REC12. Paris, Interlaken, Obernai e Strasbourg obrigatórios no cenário editorial de pesquisa; cesta original mantida para comparação. Todas as cidades conservam triagem do núcleo de 7 destinos. Grupos A (recommended, meta bilateral 85% por cidade), B (promising, 75%), ambos 100% de imperdíveis não locais; C (Angers, Freiburg, Lörrach, Luxembourg City, Nancy, se limites coletivos/baseline justificarem) seletivo. Grupo A/B deriva da classificação existente e é recalculado a cada rodada. Sem finalistas, pesos novos ou política nova.

Até 3 rodadas de 40 pares direcionais, até 120 pares externos distintos e 2 estratégias documentais por par. Contar tentativas improdutivas; recuperação interna não consome orçamento. A fila reserva imperdíveis e núcleo uniforme antes do aprofundamento não obrigatório. Retornos complementares, pares compartilhados e lacunas decisivas têm preferência dentro das faixas. Prioridade editorial da pesquisa não muda REC12B. Sem coleta de conexões exclusivamente entre destinos nesta etapa. Encerrar ao atingir metas, consumir orçamento ou esgotar fontes justificáveis; explicitar metas não atingidas.

## Reaproveitamento e limites
- DATA51A/REC12D1 já consulta todas as direções individuais. Reutilizar as referências não internas, inclusive recuperação esparsa, sem outra consulta ou nova seleção. Alias canônico somente nos cruzamentos.
- Status indicative (selecionado REC10) e recovered_reference (projection_qualified) são referências documentais, não confirmação operacional nem mesmo nível REC11. Exigir minutos positivos e URL HTTPS. Contexto, conflito, ausência e local não entram no numerador bilateral. Não tratar local como zero.
- DATA37 collect e DATA37 crossfeed aceitam escopos direcionais explícitos na função; as CLIs existentes têm recortes anteriores específicos. Usar fontes e calendários adequados e confirmar estações, sem chamar novo roteador. DATA49B demonstra amostras de ambos os sentidos; não converter amostras em mínimos nem elevar contextos à produção.
- REC06 validate_research exige origem no catálogo de bases e destino no catálogo de destinos, além de contratos de proveniência. Retornos que não se encaixam não podem ser admitidos por esse caminho. Investigar contrato vigente de evidência direcional antes de qualquer escrita; se não existir contrato adequado, registrar bloqueio. Não duplicar catálogo nem relaxar validador.
- O diagnóstico semântico exige estações cruzadas, modalidade, tipo, escopo, comparabilidade e data alinhados; mesmo ausência de bloqueios só indica revisão necessária. Sem somas de mínimos, comparação acumulada, horário de 2027 ou garantia de passeio.
- DATA49B_PILOT_DECISION mantém REC12D2/D4 condicionados a benefício decisório concreto.

## Execução
```bash
python -m tools.audit_data51c1_directed_logistics --format summary
python -m tools.audit_data51c1_directed_logistics --format json > /tmp/data51c1.json
python -m tools.audit_data51c1_directed_logistics --ledger /tmp/data51c1-attempts.json
```
Ledger opcional: lista de objetos com round (1–3), origin_id, destination_id, strategy (identificação da estratégia de fonte), outcome (candidate/admitted/context_only/rejected/no_evidence/source_unavailable/contract_blocked), sources (URLs HTTPS), notes. Registro auditável, não mecanismo de admissão. Próximo lote evita pares tentados; eventual segunda estratégia requer decisão explícita e consome capacidade da rodada. Nunca declarar sucesso só porque ledger diz admitted: a cobertura vem dos produtores.

## Próximo incremento
Ler baseline CI, medir viabilidade do orçamento (limite inferior otimista, não promessa), selecionar fontes para os primeiros pares e executar lote 1. Documentar tentativas e admissões reais, reexecutar auditoria e testes de paridade. Nenhuma pesquisa externa executada neste commit, nenhum novo dado produtivo. O resultado da DATA51A histórica aprovado (run 47870772036) está na descrição do PR #396; baseline 281/340 e 348/442 não equivale à cobertura bilateral.
