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

## Review da baseline e correções (07/12/2026)
CI 47877011286, HEAD bca3e81, seis jobs aprovados. Shard 0 146831288296: DATA51C1_BASELINE, 438 combinações não locais; ida 344, retorno 72, bilateral 72 (16,44%). A: 21/102 bilaterais, 6/31 imperdíveis; B: 20/90, 7/28; C: 10/64; uniforme: 21/182. Runtime 0,365 s. 235 pares candidatos, primeiro lote antigo dominado por retornos sem contrato REC06. A estimativa anterior de 71 era excessivamente otimista e não deve orientar a coleta. A auditoria anterior também aplicava Paris obrigatório à cesta original: esse comparativo de imperdíveis não é válido.
- Metas finais mantidas (A 85%, B 75%, imperdíveis 100%); metas intermediárias editoriais (A 80%, B 60%, imperdíveis 100%), sem alterar REC12. Novo limite inferior usa compartilhamentos direcionais reais, adiciona núcleo obrigatório fora do grupo e considera capacidade restante das rodadas. Limite inferior ainda otimista, não garantia.
- Prioridade A antes de B dentro das mesmas faixas; estado e dependência DATA51A preservados. Reabertura explícita somente para núcleo uniforme, imperdível A/B ou meta bilateral ainda pendente A/B. Outras lacunas condicionadas não entram automaticamente no lote.
- Ledger agora usa objeto JSON com attempts e closed_rounds; lista antiga corresponde a rodada 1 aberta. Exemplo: {"attempts": [], "closed_rounds": []}. Fechar rodada explicitamente após registro das tentativas; não consumir rodada por coleta parcial. Retentativas são opções explícitas, não consultas automáticas; pares únicos por rodada e total continuam limitados. Nova estimativa considera capacidade de rodadas restantes, inclusive retentativas.
- Admissão: DATA10/13 e DATA9 também restringem origem/base e destino. DQ3.0 aceita observação direcional, mas o adaptador apresenta amostras como tempo histórico selecionado; não é adequado usar esse contrato menos rigoroso como atalho. Estendido REC06 para direction_scope=destination_to_base somente quando IDs exatos pertencem aos catálogos inversos. Mantida precedência de base_to_destination e validação de moradia/urbano. Para novo retorno: composição ou multimodal oficial com validadores existentes, ou serviço ferroviário datado corroborado com estações, relógios e identificador do serviço; sem preço, sem validade 2027, sem mínimo inventado. Teste sintético verifica chegada à recuperação esparsa e ausência de inversão. Não existem novos registros produtivos neste incremento. Caminho de admissão é potencial, ainda depende de revisão documental e paridade real.
- Prioridades do relatório determinam imperdíveis; original e Paris obrigatório permanecem separados. A nova CI deverá confirmar números corrigidos, contratos e regressões antes da coleta externa.

## Baseline corrigida e regressão de fixture (07/12/2026)
Run 47879137856, HEAD 9b5552a, shard 0 (146839056649) aprovado: cobertura documental inalterada (344/438 idas, 72/438 bilaterais). A 21/102 e 6/31 imperdíveis, B 20/90 e 7/28. Cesta original preserva Paris como interested: A 6/23, B 7/21 imperdíveis. Fila: 235 candidatos, 211 executáveis e 24 condicionados. Limite inferior corrigido: 128 ocorrências focadas, zero compartilhamentos efetivos nas lacunas focadas, mais 14 pares requeridos fora do foco = 142 pares distintos, acima do teto 120 mesmo se todas as admissões tivessem sucesso. Metas finais permanecem objetivos editoriais; metas intermediárias e cobertura obrigatória têm prioridade. Não ampliar orçamento automaticamente.
CI completa não aprovada: shard 1 (146839056486) falhou exclusivamente nos dois testes positivos do novo contrato, porque o fixture sintético declarava uma baldeação. O contrato preexistente official_dated_rail_service exige serviço direto (transfers=0) em _validate_legacy_reconciliation. Corrigido fixture para serviço direto; adicionado teste negativo para observações e amostra coerentes mas com uma baldeação. Nenhum validador flexibilizado. Itinerários com baldeações devem passar pela composição revisada ou contrato multimodal oficial aplicável. Nenhuma nova coleta externa ou admissão; rodada 1 ainda não iniciada, aguardando validação integral do novo HEAD.

## Rodada 1 — lote inicial (07/12/2026)
Baseline 726a7bc, CI 47882416499: seis jobs aprovados. Fila validada de 40 pares, 211 executáveis, 24 condicionados. Sub-lote agrupado por fonte: 9 pares prioritários efetivamente consultados, todos dentro da fila, rodada 1 mantida aberta (31 vagas, 111 pares distintos restantes no orçamento global). Consultas de segmentos usadas somente para validar composições, não contabilizadas como pesquisas de outros pares base/destino. Ledger versionado: data51c1_round1_attempts_2026_12.json. Duas admissões propostas, sete candidatos sem promoção. O estado admitted no ledger registra inclusão documental no overlay; o ganho depende do teste de integração, ainda não executado.

| Sentido | Data da grade | Horário local | Min | Evidência |
|---|---|---|---:|---|
| Obernai → Colmar | 08/12/2026 | 19:27–20:51 | 84 | TER 31631 + 96269, espera 22 min Strasbourg |
| Obernai → Mulhouse | 08/12/2026 | 19:27–21:14 | 107 | Mesmos serviços, espera 22 min Strasbourg |

Fontes diretas SNCF: https://www.sncf-connect.com/train/horaires/obernai/strasbourg (08/12, L21–23 e L320–327), https://www.sncf-connect.com/train/horaires/strasbourg/colmar (08/12, L21–23 e L196–200), https://www.sncf-connect.com/train/horaires/strasbourg/mulhouse (08/12, L21–23 e L227–232). Página integral Obernai–Colmar confirma 08/12 L300–311. Página integral Obernai–Mulhouse abriu 07/12 L323–335; NÃO utilizada como evidência da data 08/12. Composição de Mulhouse baseia-se exclusivamente nas duas opções diretas da mesma data. As capturas preservam estações e identificadores de serviço; as três novas linhas de REVIEWED_RAIL_SERVICES correspondem exatamente aos serviços/direções observados. Não equiparar aos 50/73 min do domingo histórico de DATA49A. Amostra de terça, não pesquisa sistemática de fim de semana, operação, preço ou validade 2027. Duas rotas correlacionadas, não fontes independentes. Nenhum dado anterior substituído. Manifesto data51c1_round1_admissions_2026_12.json. Ganho esperado A 21→23/102, geral 72→74/438, sujeito à CI; sem mudança esperada de classificação REC12B ou orçamento.

Sete candidatos: Obernai→Sélestat, Obernai→Strasbourg, Strasbourg→Mulhouse, Paris→Colmar/Metz/Mulhouse/Strasbourg. A tabela de Paris–Mulhouse em fr-lu abriu 02/12, não corrobora 08/12. Não misturar datas nem tratar duas páginas do mesmo operador como fontes independentes. Para os diretos do novo contrato, buscar corroboração exata (serviço/estações/data/relógios); não fabricar composição para substituir um direto. Registro de fontes e linhas no ledger. Próximo sub-lote: confirmar admissões na CI e continuar retornos obrigatórios do grupo A (Interlaken e demais pares de Paris/Obernai), usando calendários e fontes adequados. Não fechar rodada nem mergear automaticamente.

## Rodada 1B — sete retornos adicionais (07/12/2026)
Consulta de fontes oficiais, mesma data 08/12/2026; reaproveitada captura Obernai→Strasbourg TER 31631, reobservada L320–327. Novo vínculo editorial Paris Est (estação oficial https://www.garesetconnexions.sncf/fr/gares-services/paris-est L30,48), sem inferir equivalência a outras estações de Paris. Linha direta Paris→Strasbourg DB SNCF 9579 17:53–19:38, https://www.sncf-connect.com/train/horaires/paris/strasbourg L21–23,120–123. Linhas diretas complementares: Strasbourg→Kehl TER 87457 L126–130, Strasbourg→Offenbourg mesmo serviço L209–216, Strasbourg→Sélestat TER 96269 L706–709, Strasbourg→Saint-Louis mesmo serviço L200–206; todas com cabeçalho 08/12 L21–23. As três páginas integrais desde Obernai não abriram; Paris→Kehl e Paris→Saint-Louis exibiram 03/12 e 29/11, excluídas. Composições limitadas às linhas diretas da mesma data e estações exatas, esperas >=15 min. Não são mínimos nem serviço confirmado; evidências correlacionadas.

| Par | Saída–chegada | Min | Espera Strasbourg |
|---|---|---:|---:|
| obernai → kehl | 19:27–20:32 | 65 | 23 |
| obernai → offenburg | 19:27–20:52 | 85 | 23 |
| obernai → saint_louis | 19:27–21:30 | 123 | 22 |
| paris → kehl | 17:53–20:32 | 159 | 44 |
| paris → offenburg | 17:53–20:52 | 179 | 44 |
| paris → selestat | 17:53–20:39 | 166 | 43 |
| paris → saint_louis | 17:53–21:30 | 217 | 43 |

Ledger acumulado: 16 pares únicos, 9 registros no overlay, 7 candidatos. Rodada aberta, 24 vagas restantes, 104 pares no orçamento global. Ganho projetado acumulado +9 bilaterais (A 21→30/102, geral 72→81/438); validar pela CI. Nenhuma mudança esperada em REC12B, seleção de ida ou orçamento. As consultas de segmentos são suporte à composição dos sete pares, não novas pesquisas independentes. Manifesto separado data51c1_round1b_admissions_2026_12.json; teste preserva sub-lote anterior e valida delta próprio. A CI do primeiro sub-lote ainda estava em andamento ao iniciar esta pesquisa. Não mergear nem declarar cobertura confirmada antes da validação.

## Rodada 1C — retorno de Interlaken West (07/12/2026)
CI do lote 1B 47886434333 aprovada integralmente (seis jobs). DATA51C1_ROUND1B confirmou A 23→30/102, imperdíveis A 8→15/31, global 74→81/438. Sem regressão na baseline de ida. Novo lote: 5 pares de Interlaken prioritários, todos no lote inicial de 40.

Grades anuais suíças oficiais 2026: https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf p.9 (Interlaken West 16:34, Bern 17:25, saída Bern 17:33, IC61 628); https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf p.14 (mesmo IC61 628, Bern 17:33, Basel SBB 18:29). Páginas e legendas 310 pp.12–13, 500 pp.17–18 verificadas visualmente: notas 17/20 de bicicletas, sem restrição de dia nos relógios do serviço. 08/12/2026 dentro da validade da edição. BLS https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost L18–20 informa interrupção West–Ost de 19/10 a 12/12 e ônibus substitutos; não inferir continuidade desde Ost nem horários reais durante obras. Registro de células revisadas separado da captura, usando contrato anual existente. Em Basel SBB, conexão de 22 min com TER 96272 18:51; cinco páginas diretas SNCF, mesmo cabeçalho terça 08/12, preservam cada chegada exata. Primeira abertura Basel–Sélestat retornou 07/12; descartada, nova abertura exibiu 08/12, linha 202–208. Fontes correlacionadas, não cinco serviços independentes.

| Par | Saída–chegada | Min |
|---|---|---:|
| Interlaken West → Saint-Louis | 16:34–18:59 | 145 |
| Interlaken West → Mulhouse | 16:34–19:13 | 159 |
| Interlaken West → Colmar | 16:34–19:34 | 180 |
| Interlaken West → Selestat | 16:34–19:47 | 193 |
| Interlaken West → Strasbourg | 16:34–20:09 | 215 |

Ledger acumulado 21/40 na rodada e 21/120 total; 14 registros no overlay (9 validados em CI anterior, 5 novos pendentes) e 7 candidatos não promovidos. Ganho esperado A 30→35/102, imperdíveis A 15→20/31, global 81→86/438. Estações e escopos não necessariamente comparáveis com idas; nenhum total de viagem, mínimo, frequência de fim de semana, validade 2027 ou operação confirmada. Manifesto data51c1_round1c_admissions_2026_12.json. Teste exige delta exato, paridade de ida e conservação de evidências. Rodada aberta, 19 pares restantes; não mergear automaticamente.

## Rodada 1D — Interlaken West, Kehl/Offenburg/Metz (07/12/2026)
Três pares adicionais do lote inicial de 40; páginas integrais SNCF indisponíveis. IC61 976 (310 p.9, 500 p.13, ambas legendas verificadas visualmente) West 15:04, Bern 15:56/16:04, Basel SBB 17:00; notas 17/20 bicicletas e 38/53 restaurante. TER 96234 Basel SBB 17:21–Strasbourg 18:39 (SNCF tabela 08/12 L21–23/229–236). Kehl TER 87455 19:22–19:32 (L121–125); Offenburg TGV INOUI 9531 19:18–19:39 (L196–199). Alternativa 20:22 após chegada 20:09 rejeitada por espera de 13 min. Para Metz reutilizado IC61 628 e TER 96272, Strasbourg 20:09, TER 30318 20:49–22:16 (L164–171). A conexão TGV 5500 às 20:21 (12 min) foi rejeitada; página Basel–Metz em 23/11 não serve para 08/12. Identidade Metz validada em https://www.garesetconnexions.sncf/fr/gares-services/metz L30/48.

| Par | Saída–chegada | Min | Esperas Basel / Strasbourg |
|---|---|---:|---|
| Interlaken West → Kehl | 15:04–19:32 | 268 | 21 / 43 |
| Interlaken West → Offenburg | 15:04–19:39 | 275 | 21 / 39 |
| Interlaken West → Metz | 16:34–22:16 | 342 | 22 / 40 |

As composições são referências de 08/12/2026, não mínimos, horários reais durante obras, frequência de fim de semana, tarifa ou operação futura. Não equivalem a Ost. Ledger 24/40 e 24/120, 17 registros propostos acumulados, sete candidatos sem promoção. Projeção A 38/102, imperdíveis 23/31, geral 89/438, sujeita à CI. Rodada aberta, 16 vagas restantes. Manifesto data51c1_round1d_admissions_2026_12.json; teste de ganho exato preserva ida e impede inversão. Nenhuma alteração de política, ranking ou orçamento.

## Rodada 1E — Paris e triagem obrigatória (07/12/2026)
Sete novos pares distintos pesquisados; 31/40 na rodada e 31/120 total (34 tentativas, 3 pares com duas estratégias). Dois retornos adicionais do grupo B: Paris Est→Haguenau 173 min (17:53–20:46, DB SNCF 9579 + TER 30564, 32 min em Strasbourg) e Paris Est→Baden-Baden 203 min (11:07–14:30, DB SNCF 9591 + 9583, 52 min em Strasbourg). SNCF Paris–Strasbourg 08/12 L21–23/77–80/120–123, Strasbourg–Haguenau L21–23/450–459, Strasbourg–Baden-Baden L21–23/153–155. Paris–Haguenau integral abriu 02/12; não usada. Paris–Baden integral mostra outras opções, com DB genérico e esperas variáveis; não utilizadas no contrato. Paris→Belfort (07/12, 245 min direto) e Dijon (08/12, 99 min direto) candidatos sem corroboração exata; não misturar datas ou estações.

Triagem geral (3 pares P1): tentadas página oficial integral (indisponível) e fontes secundárias. Arras→Interlaken West: 01/12, 423 min, 3 trocas, sem estações de troca/serviços. Trier→Interlaken: Rome2Rio 486 min via Mannheim/Basel SBB até West, sem grade datada; Trainline aponta Ost. Aachen→Obernai: Rome2Rio 373 min via Köln/Karlsruhe/Strasbourg, sem relógios datados. Nenhum atende ao contrato, sem nova cobertura uniforme; duas estratégias registradas para cada par, bloqueio explícito, não repetir automaticamente. Os quatro diretos Paris do lote inicial continuam sem corroboração independente.

Projeção acumulada A 38/102 (imperdíveis 23/31), B 22/90 (imperdíveis 9/28), global 91/438. 19 registros no overlay, nove candidatos sem promoção e três pares de triagem sem admissão. Aguardar CI; nenhum resultado operacional/2027. Rodada aberta, nove pares distintos restantes no lote inicial, 89 no orçamento global. Manifesto e teste de integração preservam ganhos anteriores e baseline de ida.

## Rodada 1F — nove pares finais (07/12/2026)
CI 47889994523 shard 0 confirma cobertura A 38/102 (imperdíveis 23/31), B 22/90 (imperdíveis 9/28), global 91/438. Nove pares restantes do lote inicial, amostras oficiais de 08/12. IC61 964: 310 p.7 / 500 p.11, West 09:04–Basel 11:00; IC61 620: 310 p.8 / 500 p.12, West 12:34–Basel 14:29. Legendas visualmente revisadas; notas de amenidades e bicicletas não restringem relógios. Reutilizadas capturas existentes para demais trechos. SNCF direto da mesma data, todos os intervalos >=15 min, estações exatas. Para Dijon rejeitada troca de 3 min em Mulhouse 17:43–17:46; para Haguenau rejeitadas trocas de 1/11 min em Strasbourg antes do TER 30564. Não inferir serviço Ost, mínimo, disponibilidade ou operação de 2027. Saídas antecipadas não demonstram retorno após um dia de passeio.

| Par | Horário local | Min | Trocas |
|---|---|---:|---:|
| obernai → metz | 19:27–21:09 | 102 | 1 |
| interlaken → baden_baden | 09:04–14:30 | 326 | 2 |
| obernai → baden_baden | 12:37–14:30 | 113 | 1 |
| interlaken → belfort | 16:34–20:10 | 216 | 2 |
| obernai → belfort | 17:45–21:00 | 195 | 2 |
| interlaken → dijon | 12:34–17:58 | 324 | 2 |
| obernai → dijon | 12:15–15:11 | 176 | 1 |
| interlaken → haguenau | 16:34–20:53 | 259 | 2 |
| obernai → haguenau | 19:27–20:53 | 86 | 1 |

Ledger 40 pares distintos / 43 tentativas (19+9=28 registros propostos, nove candidatos e três bloqueios de triagem). Projeção A 39/102, imperdíveis 24/31, B 30/90, imperdíveis 17/28, geral 100/438; baseline de ida preservada. Lote de 40 esgotado, manter rodada aberta até validar a CI e reavaliar orçamento, não iniciar rodada 2 automaticamente. Nenhuma mudança de ranking, orçamento ou política de admissão.

## Rodada 1 encerrada; rodada 2A (07/12/2026)
CI 47891478491 integralmente aprovada. 40 pares / 43 tentativas; 28 ganhos bilaterais, A 39/102 (imperdíveis 24/31), B 30/90 (imperdíveis 17/28), geral 100/438; 9 candidatos e 3 bloqueios. Encerramento explícito [1]. Limite inferior otimista 114 novas resoluções (sem ledger, inclui retentativas) excede 80 vagas restantes; não ampliar orçamento. Priorizar nove novos retornos P1 para Karlsruhe, Saverne, Thionville; sem retentativas neste lote. SNCF horários Strasbourg–Karlsruhe, Strasbourg–Saverne e Metz–Thionville abriram inicialmente em 07/12, foram descartados e reabertos em 08/12 (cabeçalhos 21–23). Paris–Metz 08/12. Reaproveitadas capturas datadas dos feeders; 9579 de Paris a Karlsruhe é o mesmo trem, não admitido como composição com troca fictícia. A composição de Paris para Karlsruhe parte cedo; Thionville desde Interlaken chega tarde e tem 3 trocas, sem afirmação de conveniência. Amostras não mínimas, nem operação real/futura, nem garantia de bate-volta.

| Par | Horário | Min | Trocas |
|---|---|---:|---:|
| interlaken → karlsruhe | 15:04–20:35 | 331 | 2 |
| obernai → karlsruhe | 17:45–20:35 | 170 | 1 |
| paris → karlsruhe | 11:07–14:50 | 223 | 1 |
| interlaken → saverne | 16:34–21:13 | 279 | 2 |
| obernai → saverne | 19:27–21:13 | 106 | 1 |
| paris → saverne | 17:53–20:38 | 165 | 1 |
| interlaken → thionville | 16:34–23:14 | 400 | 3 |
| obernai → thionville | 19:27–21:56 | 149 | 2 |
| paris → thionville | 19:40–21:56 | 136 | 1 |

49 pares distintos, 52 tentativas, rodada 2 9/40, 71 novos pares no orçamento global, 37 admissões propostas acumuladas. Projeção B 39/90 (imperdíveis 26/28), geral 109/438; A inalterado. Validação pendente. Não mergear.

## Rodada 2B — triagem Vianden e Thionville–Freiburg (07/12/2026)
CI 47892877294 integralmente aprovada: 37 ganhos bilaterais, A 39/102 (24/31 imperdíveis), B 39/90 (26/28 imperdíveis), global 109/438. Cinco novos pares P2 do núcleo uniforme. Quatro origens para Vianden (Kehl, Offenburg, Saint-Louis, Sélestat): duas estratégias por par, sem admissão. Páginas Rome2Rio integrais indisponíveis; buscas alternativas não retornaram os pares exatos. SNCF para Luxemburgo: Kehl cache de oito meses, outras três indisponíveis. https://www.mobiliteit.lu/fr/ligne/bus-181-rgtr/ L10–54 e https://www.visit-vianden.lu/en/faq/ confirmam ônibus final até Vianden; obras Tandel Schoul 02/11–18/12 e desvio Diekirch. Nenhum tempo integral observado; não somar mínimos nem tratar Ettelbruck como destino final. O contrato multimodal datado atual vincula serviços ativos e transferências a GTFS retido, não admite combinação manual SNCF+RGTR. Não flexibilizar contrato. Para outros pares semelhantes, priorizar consulta integral via planejador multimodal com evidência auditável antes de repetir a abordagem improdutiva; sem prometer resultado.

Thionville→Freiburg (ida): 08/12/2026, TER 88743 Thionville 16:04–Metz 16:27 (https://www.sncf-connect.com/train/horaires/thionville/metz L21–23/246–251, reaberta após cache 07/12); TER 30311 Metz 16:42–Strasbourg 18:10 (https://www.sncf-connect.com/train/horaires/metz/strasbourg L21–23/100–106); TGV INOUI 9531 Strasbourg 19:18–Freiburg Hbf 20:26 (https://www.sncf-connect.com/train/horaires/strasbourg/fribourg-en-brisgau L21–23/396–401). Primeiros dois trechos corroborados pela opção integral Thionville–Strasbourg L133–144, mesma família de operador. Página Thionville–Freiburg integral indisponível. Esperas 15 e 68 min; 262 min total. Referência histórica de 168 min pendente, preservada integralmente no manifesto, não comparável a esta composição e não promovida a mínimo. Não implica retorno, disponibilidade, calendário futuro ou viabilidade de bate-volta.

Ledger 54 pares distintos, 61 tentativas; rodada 2 14/40, 66 pares globais restantes. 37 ganhos bilaterais confirmados anteriores, mais uma ida proposta (projeção 345/438 idas; B 69/90 idas; bilateral inalterado 109/438). Quatro novos bloqueios de Vianden documentados, não repetir as mesmas estratégias. Manifesto/teste exigem ganho exato de uma ida sem perda bilateral, preservação do original e controle de orçamento. CI pendente, sem merge.

## Correção da rodada 2B — preservação de semântica (07/12/2026)
CI 47894783073 falhou em seis testes nos shards 2/3. A composição Thionville→Freiburg de 262 min substituiu a referência histórica de 168 min, mudando a categoria de Thionville de promising para insufficient (B 39/90 → 34/77; uniform 21/182 → 26/195, sem perda bilateral global). A classificação é dinâmica e não deve ser congelada para ocultar dados melhores. Porém uma única composição de 262 min, com 68 min de espera em Strasbourg, não é evidência suficiente de um tempo representativo de proximidade, e não corrobora o mínimo histórico. Decisão conservadora: retirar a promoção produtiva, preservar a referência anterior integralmente, manter a composição e capturas no manifesto 2B como context_only (sem entrada nova no registro operacional), sem alterar ranking, validadores ou expectativas dos testes históricos. O ledger mantém 54 pares distintos e 61 tentativas; uma estratégia usada para Thionville–Freiburg, duas para cada par Vianden. Nenhum ganho de ida ou bilateral na rodada 2B. 37 ganhos bilaterais anteriores confirmados, global 109/438; A 39/102, B 39/90. Novos testes verificam preservação do original, aritmética e identidade da composição retida e contabilidade; nova CI pendente. Não ampliar coleta até validar esta correção.

## Rodada 2C — corroboração de retornos diretos de Paris (07/12/2026)
Segunda estratégia em seis pares da rodada 1, autorizada continuidade de pesquisa pelo usuário. CI corretiva 47899655794 ainda queued ao preparar lote; validar conjunto no novo HEAD, sem merge. Cinco opções integrais diretas na data 08/12: Paris Est→Colmar TGV 2377 18:55–21:20 (145), Strasbourg TGV 2425 18:23–20:08 (105), Metz TGV 2625 18:40–20:10 (90); Paris Gare de Lyon→Mulhouse TGV 6711 18:52–21:51 (179); Paris Bercy→Dijon TER 17781 19:27–22:25 (178). SNCF e Trayn concordam em serviço, data, estações e relógios de extremos; calendário explicitamente enumera 08/12; usar destinos terminais, sem inferir chegada por relógio de partida de parada intermediária. 2625/6711/17781 alternativas aos candidatos 2833/9223/6741, estes últimos não confirmados integralmente na data. Trayn é mesma família de dados SNCF, não confirmação independente. Não afirmar mínimos, operação, preços ou 2027. Belfort permanece candidato: SNCF 39551 vs Trayn 839551 sem equivalência documentada e sem relógio de chegada exato para 08/12. Manifesto retém locators e identidades. 54 pares distintos (sem novo par global), 67 tentativas; rodada 2 20/40, 66 novos pares no limite global, 20 vagas nesta rodada (retentativas contam na rodada). Projeção A 43/102, B 40/90, global 114/438, sem mudança de ida/classificação. 37 ganhos confirmados + 5 propostos; CI pendente. Não alterar contratos ou testes históricos.

## Rodada 2D — seis retornos de Colmar (07/12/2026)
Uma admissão proposta: Basel SBB→Colmar, TER 96272 de 07/12, 18:51–19:34 (43 min), SNCF última perna publicada na opção Genève–Colmar e Trayn tabela datada de paradas com chegada separada de partida 19:36. A página direta de 08/12 não é corroboração de 07/12. Mesmo feed, sem operação ou 2027. Cinco pares contextuais: Amsterdam opção integral de 06/12 via Paris Nord/Est 430 min e cadeia de 08/12 via Bruxelas/Strasbourg 581 min (Eurostar não aceito e conexão interstation não comprovada); Lauterbrunnen interrupção West–Ost e captura histórica; Riquewihr ônibus 816 32 min secundário datado, operador aberto na direção inversa; Haut-Koenigsbourg L500 calendário laranja de 08/12 (PDF p.1 visualizado), 15:35–16:05 + TER 16:41–16:51, 76 min e espera nominal 36 min, não admitido sem evidência GTFS; Vianden resumo começa Luxemburgo e opção integral antiga. Não mudar contrato. 60 pares distintos, 73 tentativas, rodada 2 26/40; 60 novos pares no teto global, 14 vagas nesta rodada. 37 ganhos validados no último HEAD verde anterior, 5 propostos 2C + 1 2D; ganho geral projetado 115/438 caso todos validados. CI de 2C ainda sem run retornado ao consultar; sem merge.

## Rodada 2E — seis retornos de Kehl/Offenburg e três retentativas (07/12/2026)
CI 47910819236 integralmente aprovada: 43 novos bilaterais, A 44/102 (28/31 imperdíveis), B 40/90 (27/28 imperdíveis), global 115/438. Seis novos pares prioritários com tabelas oficiais de 08/12. Colmar e Belfort são bases e Kehl/Offenburg são destinos do catálogo: precedência base_to_destination, embora sejam retornos na análise pública de Kehl/Offenburg. Não rotular artificialmente como explicit return. Nenhuma referência anterior substituída; exigir ausência de mudança no escopo público de ida e verificar delta na CI. Basel→Strasbourg TER 96234 (L229–236); Colmar→Strasbourg TER 96234 (L181–184, saída 18:06, não chegada 18:04); Belfort→Mulhouse TER 30429 (L150–157); Mulhouse→Strasbourg TER 96238 (L227–232). Mesma data para todas as tabelas. Conexões em Strasbourg 39/43 min, em Mulhouse 36 min. Alternativas com 9/13 min não usadas. Três retentativas dos diretos pendentes: Obernai→Sélestat/Strasbourg sem página Trayn reproduzível; Strasbourg→Mulhouse 08/12 operador confirmado mas Trayn só explicita chegada intermediária em 07/12, link datado sem tabela. Não afirmar corroboração 08/12. Não substituir diretos por desvios artificiais. 

| Par | Horário | Min | Trocas |
|---|---|---:|---:|
| basel → kehl | 17:21–19:32 | 131 | 1 |
| basel → offenburg | 17:21–19:39 | 138 | 1 |
| colmar → kehl | 18:06–19:32 | 86 | 1 |
| colmar → offenburg | 18:06–19:39 | 93 | 1 |
| belfort → kehl | 17:36–20:32 | 176 | 2 |
| belfort → offenburg | 17:36–20:52 | 196 | 2 |

66 pares distintos, 82 tentativas; rodada 2 35/40, 5 vagas nesta rodada, 54 novos pares no teto global. 43 ganhos confirmados + seis propostos; projeção A 50/102, geral 121/438, sujeita a CI. Não mergear.

## Rodada 2F — cinco retornos de Basel (07/12/2026)
CI 47914807232 integralmente aprovada: 49 ganhos bilaterais, A 50/102 (28/31 imperdíveis), B 40/90 (27/28), global 121/438. Duas admissões propostas: Basel→Metz 205 min (18:51–22:16, 08/12, TER 96272 + TER 30318 via Strasbourg, 40 min; alternativa 138 min com 12 min rejeitada pelo limiar editorial); Basel→Strasbourg 78 min direto TER 96272 (18:51–20:09, 08/12), SNCF tabela datada e Trayn calendário que enumera explicitamente 08/12 com relógios dos extremos. Mulhouse 22 min, Saint-Louis 8 min, Sélestat 56 min candidatos: SNCF tabelas diretas 08/12, Trayn tabela intermediária 07/12, link 08/12 abre busca genérica; páginas localizadas alternam datas e não sustentam uma corroboração exata das chegadas intermediárias. Não misturar datas. Freiburg ficará para próxima rodada; priorizamos a série Basel para aproveitar o serviço comum. 71 pares distintos, 87 tentativas; segunda rodada 40/40, ainda aberta até validação. 49 pares distintos restantes no teto global, mas apenas 40 novas vagas na rodada 3 por conta das retentativas em rodada 2. 49 ganhos confirmados + 2 propostos; projeção A 52/102, geral 123/438. Não alterar idas nem classificação, sem merge.

## Rodada 3A — Freiburg (07/12/2026)
CI 47925754354 integralmente aprovada: 51 ganhos bilaterais, global 123/438, A 52/102 (28/31 imperdíveis), B 40/90 (27/28). Rodada 2 formalmente encerrada (40 vagas usadas); rodada 3 iniciada. Duas propostas para Metz e Sélestat de Freiburg via TGV 9530 06:36–07:40 Strasbourg, TER 30304 08:49–10:16 Metz (220 min, espera 69), TER 96211 08:21–08:39 Sélestat (123 min, espera 41), todas tabelas SNCF 08/12. Saída cedo, não é retorno após passeio comprovado. Catálogo base_to_destination, papel retorno na análise das bases Metz/Sélestat. Quatro contextos: Kehl CFF genérico e relógio intermediário, Offenburg sem tabela direta, Mulhouse opção 60 min via Müllheim com DB não habilitado, Colmar 135 min via Strasbourg não promovido por representatividade e alternativa via Müllheim. Sem flexibilizar contrato. Ledger 77 distintos, 93 tentativas, rodada 3 6/40, 34 vagas efetivas restantes; 51 ganhos validados + 2 propostos. Projeção A 54/102, global 125/438. Sem merge.

## Rodada 3B — quatro retornos vespertinos de Belfort/Colmar (07/12/2026)
CI 3A 47931765294 ainda em andamento (checks verdes, shards pendentes), validar conjunto no novo HEAD. Quatro novos pares P1, todos tabelas SNCF 08/12 e sem substituições: Belfort→Metz 213 min (17:36–21:09, TER 30429 + 96238 + TGV 5500, esperas 36/42); Belfort→Saint-Louis 84 min (17:36–19:00, TER 30429 + 96233, espera 37; estação central, não La Chaussée); Belfort→Sélestat 101 min (17:36–19:17, TER 30429 + 96238, espera 36); Colmar→Metz 123 min (19:06–21:09, TER 96238 + TGV 5500, espera 42). Reabertas e verificadas: Belfort–Mulhouse L150–157; Mulhouse–Strasbourg L227–232; Strasbourg–Metz L161–163; Mulhouse–Saint-Louis L257–259; Mulhouse–Sélestat L169–172 (primeira captura 07/12 descartada, reabertura 08/12); Colmar–Strasbourg L199–202 (19:06 saída, não 19:04 chegada). Páginas integrais Belfort–Metz/Saint-Louis/Sélestat e Colmar–Metz antigas, não usadas como prova datada. Alternativa Belfort→Strasbourg de 93 min usa conexão 6 min, não usada; Belfort→Strasbourg/Colmar não pesquisados como pares neste lote para evitar alteração simultânea de seleção de idas no escopo público. As quatro composições são retornos no escopo, base_to_destination no catálogo. 81 distintos, 97 tentativas, rodada 3 10/40, 30 vagas efetivas restantes. 51 ganhos confirmados no último HEAD verde + 2 propostos 3A + 4 propostos 3B; projeção A 58/102, geral 129/438 se validados. Sem merge.
