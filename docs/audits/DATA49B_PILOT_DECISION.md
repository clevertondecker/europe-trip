# DATA49B — Decisão pós-review: um único piloto
Referência: main 41cc9917d5cc21a809174211a18420291686cc6b. Revisão de 06/12/2026. Nenhuma mudança em REC10/REC11, orçamento, TripPlan ou evidência produtiva.

## Baseline reconstituído
CI DATA49A #368 (run 47588268960, job 145888339806): 34 bases, 13 destinos, 870 pares únicos; 428 consultas externas (60 recuperadas, 4 inutilizáveis, 364 desconhecidas); 12 pares contextuais; 55/204 hipóteses sem ausência documental, 0/204 com todos os trechos selecionados/recuperados. Comparação semântica e operação não foram avaliadas por esses contadores. A main permanece no mesmo SHA; recálculo da auditoria no PR de correção #371 solicitado. REC12 audit do mesmo run, job 145888339404: 334/442 pares avaliados; 7 recomendadas, 5 promissoras, 20 insuficientes, 1 mista, 1 baixa. Nenhuma mudança de catálogo.

## Execução reproduzível e escopo
GitHub Actions run 47672149513, SNCF job 146153514644 e Fluo job 146153514826, sucesso. SNCF 12/12 pares candidatos, Fluo 2/6, total 14/18. Não são admissões. Os 4 pares externos de Riquewihr continuam inconclusivos; os dois diretos confirmam CG68:130 ↔ CG68:575 em 06/12/2026, sem incorporar nova evidência. Interromper expansão paralela de corredores: foco Strasbourg–Obernai, bases Mulhouse, Colmar e Strasbourg.
Arquivo de observações selecionadas: data49b_strasbourg_obernai_pilot_2026_12.json; origem, destino, ID exato de parada, serviço, sequência, horários em segundos GTFS, data, arquivo arquivado e SHA-256 preservados. Mesma fonte, dia, modalidade TER, identidade exata. Os quatro pares com troca foram selecionados pelo melhor candidato do coletor limitado a uma baldeação/partidas 06–20 e margem hipotética de 20 min; as seis direções diretas usam a primeira amostra TER da janela manhã ou fim da tarde, sem TGV/ICE. Essa seleção não é estatisticamente representativa; a análise de sensibilidade abaixo apenas varia as amostras diretas observadas, mantendo as transferências fixas. Não mistura mínimos históricos com horários datados. Não sincroniza os relógios de trechos distintos, não calcula duração do passeio, nem assegura conexão ou 2027. Não substituir referências de REC11/REC06 nem contornar uma rejeição. Compare apenas o experimento independente.

| Par | Minutos selecionados | Alternativas diretas observadas (min) |
|---|---:|---:|
| Mulhouse → Strasbourg | 54 | 54–67 |
| Strasbourg → Mulhouse | 53 | 53–55 |
| Mulhouse → Obernai | 100 | não coletadas |
| Obernai → Mulhouse | 103 | não coletadas |
| Colmar → Strasbourg | 33 | 33 |
| Strasbourg → Colmar | 30 | 30–33 |
| Colmar → Obernai | 74 | não coletadas |
| Obernai → Colmar | 80 | não coletadas |
| Strasbourg → Obernai | 29 | 29 |
| Obernai → Strasbourg | 30 | 30 |

As amostras de troca do GTFS (25/36 min em Sélestat) diferem da anterior referência dinâmica de 7 min; o scanner aplica margem de 20 min, logo não se trata de contradição nem demonstra inexistência da alternativa rápida. A pesquisa antiga permanece contextual. Usar essas observações apenas para o teste de esforço relativo.

## Resultado indicativo (minutos de amostras independentes)
| Base | Individual | Strasbourg primeiro | Obernai primeiro |
|---|---:|---:|---:|
| Mulhouse | 310 | 186 | 183 |
| Colmar | 217 | 142 | 134 |
| Strasbourg | nulo | nulo | nulo |

Para Strasbourg a própria cidade integra o grupo. Acesso local não documentado: não atribuir zero nem criar total. As duas estratégias agrupadas de Mulhouse/Colmar têm três trechos intermunicipais em vez de quatro, com mesmos dois destinos. As reduções indicativas 124/127 e 75/83 min não são economia real; não estimar custo ou pernoite.

Sensibilidade limitada às alternativas diretas efetivamente observadas, mantendo as amostras com troca fixas:
| Base | Individual | Strasbourg primeiro | Obernai primeiro |
|---|---:|---:|---:|
| Mulhouse | 310–325 | 186–199 | 183–185 |
| Colmar | 217–220 | 142 | 134–137 |

São limites de somas de amostras, não janela ou itinerário possível. Não se sobrepõem entre as duas bases na mesma estratégia neste recorte. Colmar permanece melhor no recorte; a diferença diminui (93 min individual, 44/49 min agrupado nas amostras selecionadas), mas sem inversão. Strasbourg permanece incomparável em tempo total. REC12B já classifica as três bases como recommended, 13/13 avaliadas, 3/3 imperdíveis: proximidade do escopo Colmar 542/780 (69,49%), Strasbourg 540/780 (69,23%), Mulhouse 539/780 (69,10%). O piloto não modifica nem explica o ranking global: dois destinos não representam os 13. Prova de benefício logístico local, não prova de alteração da escolha da base.

## Decisão de produto — alternativa D
Transferir a otimização detalhada para Organizar. Não implementar REC12D2/D3/D4 conforme roadmap original. Se uma comparação estrutural ou indicativa em outro recorte demonstrar impacto decisório concreto, consolidar uma D2 mínima na prévia REC12C, sem D4 separado; D3 fica em Organizar/UX48. Não fechar/mergear os drafts existentes sem autorização. O piloto é suficiente para interromper a coleta massiva; ainda não autoriza indicador geral na aplicação. Comparação offline reproduzível: python -m tools.data49b_gtfs_pilot --compare docs/audits/data49b_strasbourg_obernai_pilot_2026_12.json --output pilot.json. Testes exercitam números, direção, estações, transferências e nulos. CI final pendente.

## Demais prioridades do review
- #371: diagnóstico de completude separado de comparabilidade, consolidação mínima da observação contextual e proteção de direção, metadados individuais. Não altera a autoridade de seleção. Comparabilidade semântica específica demonstrada apenas no piloto, não motor genérico. Sensibilidade REC12B de contribuição plena até 120/110/100 min, mantendo cobertura e demais gates, é diagnóstico offline do mesmo audit; não mudar a política antes de ver resultados.
- #370: resumo de retorno de LOG02B3 passa a receber mês de retorno e sinalizar janela observada/desconhecida, preservando os tipos de rota e os valores. Testes e benchmark pendentes.
- Hospedagem: DATA48A adicionou 3 qualificadas e 2 preliminares, 15/34 cidades continuam cobertas; rodadas 5–6 zero novas qualificadas. Não repetir buscas em MorningCroissant, Airbnb ou catálogos residenciais sem novo sinal. Priorizar pedidos direcionados a Homenhancement (Saint-Louis; unidade privativa, capacidade, preço integral/59 noites, coworking), Cœur de Ville ou O Sohno (Saverne; tarifa e prazo), Gîtes du Pâtissier (Sélestat; permanência contínua e tarifa para 59 noites). Usar propostas/termos escritos para duas pessoas e datas, aluguel e encargos/limpeza/taxa turística, depósito separado, internet e dois postos ou custo de coworking. Dois dormitórios alternativa, não exigência. Nenhum contato enviado, nenhuma pesquisa massiva, nenhuma cotação simulada.
- UX48 já aceita create_group(state,plan,catalog,...), valida destinos incluídos, identidade outing_destination_id, conflitos e datas, retorna novo draft sem mutar TripPlan; UI _open_editor(plan_id, destinations=...) permite pré-preenchimento. Se surgir necessidade concreta, oferecer ação explícita em Organizar para abrir editor de hipótese como estudo sem data, somente destinos já incluídos, sem sobrescrever agrupamentos; não criar novo sidecar. Backlog, sem implementação.
- Preservar REC12A/REC12B, REC08/FIN02/UX44 e políticas de evidência. Não fazer merge automático. Limitações: nova CI/benchmark, sensibilidade global e revisão final de integração pendentes. Não declarar todas as hipóteses qualificadas nem todas as sugestões resolvidas.
