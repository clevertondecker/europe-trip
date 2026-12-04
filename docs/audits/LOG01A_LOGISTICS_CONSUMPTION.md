# LOG01A — Auditoria de consumo logístico (04/12/2026)

## Objetivo e escopo
Depois de BASE03B, todas as 34 cidades são bases oficiais. A matriz antiga continua 4 origens × 18 destinos = 72 linhas; o produto das 34 origens pelos 18 destinos do catálogo principal é 612 pares dirigidos. Isso mede escopo, não evidência útil. Os 540 pares fora da matriz antiga passam pela projeção parcial. O catálogo de descoberta é maior; destinos suplementares com contrato UX62 e destinos apenas de descoberta são discriminados, sem chamar todo destino fora da matriz de inviável. Itália é outra etapa, excluída do universo de comparação da temporada europeia.

## Diagnóstico reproduzível
Executar `python tools/log01a_logistics_audit.py --summary-only`; sem a opção são incluídos os pares, referências, fonte, data quando disponível, campo primário e lacunas de consumidores. A CI executa `python -m unittest tests.test_log01a_logistics_audit -v` como parte da descoberta normal. Os logs LOG01A_TOTALS e LOG01A_BASE contêm a medição dinâmica, sem fixar contagens esperadas de evidência ou gerar cópia persistente dos dados.

A auditoria usa a matriz UX503, a projeção atual com REC06, `usable_time`, `time_evidence_disputed` e `select_integral_option` de REC10. A projeção de planejamento usa chaves canonical_place antes da resolução, como planning_route_reference; a projeção original UX503 é mantida separadamente para quantificar divergências de alias, sem escolher uma nova precedência. Testes de paridade abrangem todas as origens/destinos Luxemburgo, opções integrais, diferenças de projeção, exemplos disputados e serviços compostos, contra os resolvedores reais. Não cria outro seletor nem modifica os datasets. Cada par recebe exatamente uma categoria diagnóstica: local, ferroviário qualificado, integral não ferroviário qualificado, disputado ou não resolvido. A fonte e data são as disponibilizadas pela projeção, não uma nova revalidação. Ausência de data não é preenchida. Referência integral permanece distinta de trem.

## Consumidores revisados

| Consumidor | Evidência atual | Ação futura |
|---|---|---|
| Comparar bases / UX503 e REC10 | projeção compartilhada, opções qualificadas | preservar critérios e escopo |
| Troca de base / base_change_model.known_route | projeção histórica reduzida, diferente da referência live | medir paridade e alinhar em LOG01B sem apagar metadados |
| attractions_model.route_for | matriz congelada; projeção parcial para novas bases; nested planning_reference | preservar contrato legado até migrar consumidores |
| attractions_ui | filtro documentado/local, limite e métrica leem train_minutes_one_way; cartão mostra nested | separar tempo publicado, indicativo e integral; não esconder desconhecidos sem filtro explícito |
| explorer_dialog_ui | cabeçalho lê campo primário | mostrar referência com modalidade e fonte |
| outing_guide_model/ui | campo primário, rótulo de viabilidade e pendências; nested exibida separadamente | separar ida, retorno, última milha; revisar proxy 2× |
| destination_recommender | filtro, pontuação e razões dependem do campo primário | usar apenas evidências compatíveis, sem novo score |
| travel_advisor | ROUTE_UNKNOWN, long/moderate e alternativas usam campo primário | distinguir referência disponível de confirmação pendente |
| smart_calendar_model | guarda de duração e restrição de pernoite | admitir apenas propostas condicionais, manter bloqueios de agenda e revisão |
| travel_optimizer | guarda positiva, pernoite e proxy de penalidade | alinhar com calendário; não inferir retorno |
| package_cost / official_budget_model | tarifa primária, proxy de ida/volta, provisões financeiras | LOG01D: auditar preço e direção, preservar orçamento |
| Cobertura UX133A | cobertura documental, não consumo do planejamento | não promover nova nota ou duplicar indicadores |
| outing_base_coverage_model | prévia histórica das origens, escopo próprio | auditar consumidor legado separadamente na migração |

As métricas por consumidor são **pares potencialmente afetados pela guarda de entrada estática**, não contagem de sugestões ou falhas reais de AppTest. Filtros, preferências, horários e seleção de usuário mudam a saída; pernoites são excluídos da contagem de bloqueio de calendário/otimizador. Métricas sobrepõem-se entre consumidores e não se somam. Tarifas: contar somente presença do campo primário; não afirmar número de tarifas aproveitáveis fora dele (LOG01D). Fora do núcleo, nenhuma métrica de filtro oficial é atribuída; UX62 permite organizar alguns destinos suplementares. Comparabilidade, divergência, validade para 2027, retorno, acesso e custos seguem separados.

## Aceite e limites
Conservação dos pares, 34 origens, alias Luxemburgo, separação dos três escopos, evidência disputada não promovida, duração integral não vira trem, diferença entre campo primário e referência rastreável. Testes sintéticos e integração com dados reais; números da execução integral pendentes. Sem alteração no app, calendário, orçamento, catálogo, workflows ou TripPlan. Sem revalidar fontes externas ou executar CI local. Próximo PR LOG01B deve usar os resultados da CI para escolher o menor contrato compartilhado necessário, com testes de paridade e sem mover todos os módulos por estética.

## Correções após review
- Oportunidades ferroviárias e integrais são contabilizadas separadamente; ônibus não é ausência indevida em filtro exclusivamente de trem. As guardas de calendário/otimizador só contam candidatos do núcleo que não requerem pernoite; integração multimodal é oportunidade própria, não elegibilidade atual. Removido indicador redundante de filtro do recomendador. Contagens são diagnósticos estáticos, não previsão de resultado de agenda.
- Proveniência da duração histórica vem da observação UX503 selecionada; metadados de exibição são separados, inclusive quando ROUTES7 apresenta uma fonte distinta. Não imputar data histórica a outra referência. Diferenças de duração, fonte, data e escopo são sinais de revisão, não contradições provadas.
- As duas projeções compartilham dados e overlays, mas mantêm suas respectivas identidades; a diferença é explicitamente medida. O teste verifica não mutação dos objetos efetivamente fornecidos e compara o resolvedor de produção em amostra ampliada. Nenhuma mudança de lógica de produção, dados ou workflow. CI do novo HEAD pendente.

## Correção da CI 47404681701
A suíte executou 1.944 testes, 1 falha e 3 skips. Única falha: par local luxembourg_city → luxembourg, cuja célula não possui comparability. O resolvedor de produção devolve "unknown", enquanto a linha da auditoria devolvia None apesar de reference_view já normalizar a ausência. A linha agora reutiliza reference_view, com regressão sintética e manutenção da comparação real. Nenhuma promoção de evidência, duração local ou mudança de produção.

A execução anterior emitiu uma medição **provisória, não aprovada**: 2.006 pares (612 núcleo, 68 suplementares e 1.326 somente descoberta); 356 pares qualificados no núcleo, dos quais 341 sem duração primária (262 ferroviários e 79 integrais), 299 com referência aninhada; 188 candidatos ferroviários não-pernoite afetados pela guarda de duração do calendário/otimizador; 4 diferenças entre projeções no universo completo. A contagem é diagnóstica, não viabilidade nem disponibilidade em 2027. Confirmar na CI do novo HEAD antes de adotar como baseline LOG01B.
