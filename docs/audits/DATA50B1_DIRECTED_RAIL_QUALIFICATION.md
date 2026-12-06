# DATA50B1 — Rodada 1 — 2026-12-06

Base: DATA50A #373 mergeado em e11423c9814676ad45661a68e4a250f090c24ad7. Baseline confirmada DATA50A: 270/340 requisitos, 202/238 pares essenciais, 14 pares imperdíveis pendentes, 70 tarefas. Não houve nova admissão nesta rodada. A nova CI deverá confirmar a paridade.

## Recuperação e revisão

O arquivo data50b1_rail_candidate_review_2026_12_06.json conserva o resultado JSON integral dos logs dos jobs 146181513438 (run 47680277158) e 146180529503, 146180529468, 146180529384, 146180529509 (run 47680610459). São seis feeds, cinco relatórios, seis amostras candidatas em cinco pares distintos; 9/14 pares sem candidato na busca limitada. Todos os calendários cobrem 06/12. Os hashes foram recuperados do log, não recalculados a partir dos arquivos nesta rodada. Os testes verificam estrutura e aritmética, não independência, operação ou segurança da conexão.

| Par | Amostra(s) em minutos | Decisão inicial |
|---|---:|---|
| Reims → Obernai | 173 (Swiss) | Mesmo dia, duas conexões 41/20 min. Primeiro TER corroborado; falta confirmação completa dos serviços e da data para os outros dois trechos, sem substituir mínimo anterior de 138 min. |
| Baden-Baden → Interlaken West | 242 (Germany long), 287 (SNCF/Swiss) | A opção mais curta via Basel tem espera 42 min e segundo serviço sem número comercial inequívoco. Não equivalem ao mínimo histórico pendente 197 min. |
| Kehl → Interlaken West | 268 | Registro pendente existente termina em Ost, 210 min; estações diferentes, sem substituir. |
| Dijon → Interlaken West | 315 | Espera de 82 min em Basel; mínimo anterior 201 min, não corroborado pelo candidato. Evitar admitir amostra mais lenta como representação única da rota. |
| Nancy → Interlaken West | 368 | Via Strasbourg e Basel, partida 14:14 e chegada 20:22, não é validação de viabilidade de passeio. Corroborar horários e opções mais representativas. |

As amostras são unidirecionais, hipotéticas, sem tarifa e sem validade operacional para 2027. Nenhuma promoção REC06/REC11. Os nove pares sem candidato permanecem explicitamente no JSON; Alemanha regional, Luxemburgo e Bélgica não retornaram candidatos nesta execução. A abrangência de feeds não demonstra ausência de transporte internacional.

## Revalidação independente de contexto
- BLS: https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost, consulta em 06/12/2026, seção Aktuelles, L18–20 e Auswirkungen für Reisende L116–125. Trens terminam em West na interdição 19/10–12/12/2026; ônibus substitutivos. O cronograma também anuncia substituição Spiez–Ost de 30/03 a 15/05/2027. Não inferir inexistência de serviço a Ost em setembro/novembro de 2027; usar data sem interdição e edição correta, separando modo e estação. A fonte confirma a obra, não os itinerários completos.
- Reims → Champagne-Ardenne TGV: https://www.sncf-connect.com/train/horaires/reims/champagne-ardenne-tgv, cabeçalho domingo 06/12, L21–23, L37–42; TER 39726, 12:36–12:48, mesmo relógio que a amostra Swiss cujo trip_short_name é 839726. Não presumir equivalência de IDs comerciais além da corroboração dos horários e extremos.
- Champagne-Ardenne TGV → Strasbourg: URL oficial https://www.sncf-connect.com/train/horaires/bezannes/strasbourg abriu segunda 07/12, TGV 2421 às 13:54–15:05 (L21–23, L56–59), não o candidato dominical 13:29–14:40. Índice da estação TER indica partida 13:29, mas página aberta não reproduziu data/linha. https://tchou-tchou.com/train/2421?date=2026-12-06 indica chegada a Strasbourg 14:40 e passagem 13:26 na origem intermediária; fonte derivada de GTFS SNCF, não independente; passagem não é partida. Não misturar datas nem inferir evento.
- Strasbourg → Obernai: https://www.sncf-connect.com/train/horaires/strasbourg/obernai abriu segunda 07/12, não domingo. Índice https://www.sncf-connect.com/train/horaires/mulhouse/obernai indicava domingo e TER 31676 15:00–15:29, mas abertura não reproduziu a linha. Conservar a evidência Swiss como candidato.
- Alternativa histórica já retida: data44c-rei-tgv-39708 e data44c-tgv-str-2407, 03/12, 08:05–08:17 e 08:41–09:59; data44b-str-ob, 11:11–11:44. Composição possível de 219 min, espera 72 min Strasbourg. Não admitir apenas para fechar lacuna: existe amostra candidata dominical de 173 min e mínimo pendente ainda menor, com semântica distinta. Buscar alternativa mais representativa e revisar contrato, sem copiar capturas.

## Próximos lotes
1. Kehl/Baden-Baden/Dijon/Nancy: obter itinerários completos e equivalentes, preferencialmente após reabertura e em fim de semana, usando calendário e arquivo próprios; confirmar conexões sem inventar duração Ost a partir de West.
2. Reims: recuperar horários oficiais de mesma data dos dois serviços não corroborados; se não for possível, procurar composição datada representativa com o contrato REC06 atual.
3. Nove pares restantes: priorizar vias internacionais compatíveis (Belgium/Luxembourg/Germany → hubs revisados), consultar itinerários de operadoras e alternativas de data. Não repetir busca idêntica nos seis feeds.
4. Recalcular auditoria somente após admissões; 70 tarefas não mudaram nesta rodada. A cobertura de grupos continua distinta da cobertura de pares e o gate de REC12D2 segue condicionado à prova de benefício conforme DATA49B_PILOT_DECISION.

Sem alterações em dados produtivos, regras, orçamento ou UI. Nenhuma alegação de nova cobertura qualificada. Testes novos pendentes de CI.


## Rodada 2 — 2026-12-06 — primeira proposta de admissão

A consulta a 06/12 retornou tabelas publicadas para segunda-feira 07/12/2026 em três páginas direcionais oficiais da SNCF. Não se trata de operação observada, nem de revalidação da amostra dominical. As opções diretas da mesma data permitem composição de 167 min, com esperas editoriais de 24 e 23 min.

| Trecho | Serviço | Horário | Fonte / localizador |
|---|---|---|---|
| Reims → Champagne-Ardenne TGV | TER 39708 | 08:05–08:17 | https://www.sncf-connect.com/train/horaires/reims/champagne-ardenne-tgv, L21–23, L43–48 |
| Champagne-Ardenne TGV → Strasbourg | TGV INOUI 2407 - TGV INOUI 12113 | 08:41–09:59 | https://www.sncf-connect.com/train/horaires/bezannes/strasbourg, L21–23, L26–30 |
| Strasbourg → Obernai | TER 31614 | 10:22–10:52 | https://www.sncf-connect.com/train/horaires/strasbourg/obernai, L21–23, L142–149 |

Esta composição é mais curta que a amostra dominical candidata de 173 min, sem validar ou invalidar o mínimo pendente de 138 min. O mínimo anterior permanece no manifesto data50b1_rail_admissions_2026_12.json. A composição de segunda-feira segue o contrato REC06 existente: apenas duas novas vinculações serviço/sentido, estações já revisadas, três capturas factuais e nenhuma mudança de limiar. Não confirma conexão, retorno ou 2027, nem é duração mínima, média, horário de fim de semana ou itinerário completo publicado pela operadora. Não confundir cobertura com viabilidade operacional.

A linha REC06 foi atualizada no branch; teste integrado exige delta de exatamente um par avaliado no mesmo escopo REC12, nível C, nenhum ganho de mínimo comparável e nenhuma alteração nas qualificações das outras 33 cidades. Projeção condicionada à CI: 203/238 pares essenciais, 271/340 requisitos (79,71%), 69 tarefas, 13 pares obrigatórios pendentes. Sem alegar cobertura confirmada antes da CI e revisão. Os demais candidatos permanecem pendentes, inclusive as conexões internacionais via Basel. Não iniciar REC12D2.


## Rodada 3 — 2026-12-06 — Kehl e alternativas via Basel

Revisão de segunda-feira 07/12/2026 (horário programado):
- Kehl 07:24 → Strasbourg 07:34, TER 87408, tabela SNCF https://www.sncf-connect.com/train/horaires/kehl/strasbourg L21–35.
- Strasbourg 07:51 → Basel Sbb 09:08, TER 96209, tabela SNCF https://www.sncf-connect.com/train/horaires/strasbourg/bale L21–23, L65–72.
- Basel Sbb 09:30 → Interlaken West 11:22, IC61 615: grade anual suíça 500 p.2 e 310 p.2, legendas 500 pp.17–18 e 310 pp.12–13 conferidas visualmente. Revisão explícita de segunda-feira: notas de bicicleta 20/17 não restringem circulação. Aviso BLS https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost L18–20 confirma interdição West–Ost. Sem garantia operacional. Estação ferroviária Kehl distinta de Rathaus/Kork: https://www.bahnhof.de/en/kehl/departure.
- Total 238 min, esperas editoriais 17/22 min. 30 min abaixo da amostra dominical de 268 min; não compara mínimos. Registro anterior de 210 min até Ost preservado integralmente, sem declarar equivalência West/Ost. Admitir apenas referência indicativa para destino municipal Interlaken pelo contrato atual, sem promover a mínimo comparável nem confirmar acesso a Ost. Teste exige exatamente dois novos pares avaliados no escopo REC12, nível C, sem perdas, e paridade das demais 32 cidades. Projeção 272/340 (80%), 204/238 pares essenciais, 68 tarefas, 12 imperdíveis pendentes; CI ainda necessária.
- Baden-Baden → Basel SBB: DB https://www.bahn.de/reisen/view/verbindung/baden-baden/basel.shtml L39–45 publica ICE diretos de 90–92 min para 14/12/2026 (06:15–07:47, 18:15–19:47, 21:39–23:09). Não combina com grade suíça que expira 12/12; buscar edição posterior e serviço completo. A amostra 242 min de 06/12 permanece candidato.
- Dijon → Basel SBB: SNCF https://www.sncf-connect.com/train/horaires/dijon/bale abriu domingo 06/12 (L21–43), TGV Lyria 9211 12:01–13:26 e 9213 14:01–15:26 diretos de 85 min. Conexão de quatro minutos para IC61 às 13:30/15:30 não atende margem editorial de 15 min (nem os seis minutos indicados para Basel na grade 500). Não somar segmentos nem admitir automaticamente. O caminho anterior via Mulhouse 10:07–12:08 também confirmado na tabela (L26–34), mas conexão subsequente às 13:30 implica 82 min de espera. Buscar alternativa via Bern ou edição posterior.


## Rodada 4 — 2026-12-06 — Nancy e reavaliação de Baden-Baden/Dijon

Nancy → Interlaken West: três horários publicados para segunda-feira 07/12/2026, consultados em 06/12.
- Nancy 12:26 → Strasbourg 13:29, TGV INOUI 5537, https://www.sncf-connect.com/train/horaires/nancy/strasbourg L21–23 e L107–109. Estação Nancy (não Lorraine TGV), https://www.garesetconnexions.sncf/fr/gares-services/nancy.
- Strasbourg 13:51 → Basel Sbb 15:08, TER 96221, https://www.sncf-connect.com/train/horaires/strasbourg/bale L21–23 e L145–152.
- Basel Sbb 15:30 → Interlaken West 17:22, IC61 627, https://widgets.oev-info.ch/publikation/jahresfpl/500.pdf p.5, https://widgets.oev-info.ch/publikation/jahresfpl/310.pdf p.4; imagens das páginas e legendas 500 pp.17–18, 310 pp.12–13 conferidas. Notas 20/17 sobre bicicletas, sem restrição de dia no relógio do serviço. BLS confirma interdição West–Ost até 12/12/2026 (https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost L18–20).
- 296 min, duas conexões editoriais de 22 min, contra 368 min da amostra anterior de domingo. Não é mínimo, nem comparação de desempenho no mesmo dia, nem confirmação de retorno, operação ou viabilidade de passeio. Não existia linha REC06 para esse par; manifesto registra original nulo. Admissão proposta nível C, sem elegibilidade a mínimo comparável. Teste atualizado exige ganho de três pares sem perda e paridade das outras 31 cidades. Projeção 273/340 (80,29%), 205/238 pares essenciais, 67 tarefas, 11 imperdíveis pendentes. CI do conjunto ainda pendente.

Baden-Baden → Interlaken West: fonte secundária https://www.pickthetrain.com/trains/baden-baden-to-interlaken/ L54–62 e L82, baseada em feeds de 14/11, aponta ICE 107 15:20–18:53 (213 min), sem troca, dias até 11/12 exceto 5 e 6/12. Entretanto a grade oficial anual 500 p.5 e 310 p.5 aponta ICE 107 para Brig via Bern/Spiez, não Interlaken; fontes de alterações de circulação devem prevalecer, mas não foi confirmado um itinerário completo com calendário no mesmo contrato. A pista de 242 min por ICE 101 na fonte secundária (L35–42) também precisa confirmar continuidade do serviço, dado que amostra GTFS anterior contém duas viagens distintas. Não admitir nem confundir ausência de trem direto com ausência de transporte.

Dijon → Interlaken: SNCF confirma TGV Lyria 9211/9213 de 85 min até Basel no domingo 06/12 (https://www.sncf-connect.com/train/horaires/dijon/bale L21–43). A conexão imediata de quatro minutos permanece inadequada. A grade anual 500 p.4 e 310 p.4 aponta ICE 279 Basel 13:58–Interlaken West 15:53, mas as alterações de serviço no período exigem confirmação para o dia, e não se deve tratar os quatro minutos anteriores como conexão válida. Manter candidato de 232 min apenas como hipótese de pesquisa, sem alteração REC06. Priorizar itinerário integral com data posterior à troca anual e às obras.

Sem alteração da política de qualificação, ranking por regras, orçamento ou TripPlan. Não promover amostras a mínimos nem declarar cobertura antes da CI.


## Rodada 5 — 2026-12-06 — escopo restante e nova edição anual

Pesquisa documental ampliada para as sete cidades restantes, preservando todos os nove pares dessas cidades como pendentes. As referências abaixo são pistas, não novas admissões. Não confundir consulta em dezembro com data da tabela histórica.

| Par | Observação | Fonte / decisão |
|---|---|---|
| Aachen → Obernai | 373 min, via Köln/Karlsruhe/Strasbourg | https://www.rome2rio.com/s/Aachen/Obernai L77–107; coincide com resumo inconclusivo REC06 existente, sem itinerário datado completo. |
| Arlon → Interlaken | 543 min mínimo, 662 min média no resumo indexado | https://www.rome2rio.com/Train/Arlon/Interlaken; diverge do registro anterior de 437 min; estação e modalidade ainda não reconciliadas. Não trocar o registro. |
| Arras → Interlaken West | mínimo 394 min, média 631 min; tabela 01/12/2026, 10:19–17:22, 423 min e três trocas | https://www.thetrainline.com/it/orari-treni/arras-a-interlaken-west L200–209, L247–257. Confirma o mínimo anunciado do resumo já retido, não a duração de um serviço equivalente. Manter pendente até revisar o motivo histórico de não comparabilidade. |
| Esch → Interlaken | opção 450 min, inicia com ônibus e embarque ferroviário em Thionville | https://www.rome2rio.com/s/Esch-sur-Alzette/Interlaken L91–104. Não é itinerário exclusivamente ferroviário partindo de Esch. |
| Esch → Obernai | nenhuma opção integral confirmada | Página exata https://www.rome2rio.com/s/Esch-sur-Alzette/Obernai inacessível; resultado homônimo é um imóvel em Strasbourg, descartado. |
| Liège → Interlaken Ost | mínimo 461 min, média 578 min, tabela 15/09/2026 11:18–18:59, 461 min e três trocas | https://www.thetrainline.com/en/train-times/liege-guillemins-to-interlaken-ost L145–155, L159–181, L200–219. Estações nomeadas, lista geral contém operadores rodoviários; revisar modalidade e possibilidade de admissão indicativa sob contrato vigente. |
| Namur → Obernai | opção de 385 min via Bruxelas, Paris Nord/Est e Strasbourg, resultado indexado | https://www.rome2rio.com/s/Namur/Obernai. Necessário confirmar transferência entre estações e duração integral; não somar trechos. |
| Namur → Interlaken West | 626 min via Liège, Frankfurt e Basel | https://www.rome2rio.com/s/Namur/Interlaken L84–114, estimativa sem tabela datada; sem promoção. |
| Trier Hbf → Interlaken Ost | mínimo 422 min, média 484 min, tabela 10/11/2026 12:01–19:03, 422 min e três trocas | https://www.thetrainline.com/en/train-times/trier-hbf-to-interlaken-ost L164–187, L235–249. Referência secundária com estações nomeadas, sem confirmação independente ou de operação; candidata a revisão de nível C. |

Nova fonte oficial: https://data.opentransportdata.swiss/de/dataset/timetable-2027-gtfs2020 L28–32, L315–346; edição GTFS_FP2027_20261202.zip, publicada 03/12/2026, cobertura declarada 13/12/2026–11/12/2027. Recurso e tamanho 115,1 MB em https://data.opentransportdata.swiss/de/dataset/timetable-2027-gtfs2020/resource/e93d2bc1-9f11-44dc-a159-fe303112879d. Download binário não inspecionado pelo navegador; execução delegada ao workflow de pesquisa explicitamente criado neste PR.

tools/data50b1_post_change_scan.py reutiliza collect e validadores DATA37, data fixa domingo 20/12/2026, 11 pares restantes após as três propostas de admissão (incluindo Baden-Baden/Dijon). Duas fontes: nova edição suíça e arquivo alemão de longa distância de 29/11 com calendário observado até 28/12. Verifica recurso/redirect, calendário ativo, hash alemão conhecido, calcula hash suíço para revisão e separa Ost/West por endpoint; não usa GTFS suíço anterior a 13/12. Limite de duas baldeações no mesmo feed e parada, sem equivalência de redes. Ausência de candidato não demonstra inviabilidade. Não expandir aliases ou relaxar restrições de identidade para obter ganhos. Workflow independente em .github/workflows/data50b1-post-change.yml, teste de escopo e redirect; resultados ainda pendentes. A seleção de 20/12 é uma amostra posterior à obra e à troca anual, não comprovação de horários nas datas reais da viagem.

Nenhuma nova linha REC06 nesta rodada; cobertura projetada permanece 273/340, condicionada à CI. A CI intermediária 47683309113 foi cancelada por novos commits e o agregador falhou por cancelamento de checks/testes, não por falha de teste demonstrada. Não confundir esse resultado com aprovação da suíte. Próximo passo: inspecionar resultados do novo arquivo, revisar referências Trier/Liège/Arras e os gates existentes, medir delta real e parar a rodada se não houver admissões proporcionais ao esforço.


## Rodada 6 — piloto Transitous fornecido pelo usuário

Arquivo local transitous-baden-interlaken.json, 256111 bytes, SHA-256 c1b62fc40b2e3b84425de8f02bc095d374a4eb45f18a3cf314b17eebb92ec075. Resposta fornecida pelo usuário, sem nova chamada pelo aplicativo. Coordenadas START 48.790328,8.191269; END 46.690424,7.869029; cinco itinerários de 20/12/2026. requestParameters vazio; parâmetros originais informados na conversa, não reproduzidos pelo próprio arquivo. Todos os trechos observados sem realtime; horários convertidos de UTC para UTC+01:00. Não reter geometria ou IDs opacos de itinerário no catálogo.

| Primeiro serviço | Últimos serviços | Partida/chegada locais (inclui acesso) | Minutos totais | Trocas |
|---|---|---|---:|---:|
| ICE 273 | IC61 615 | 07:14–11:30 | 256 | 1 |
| ICE 275 | Trenitalia 63 / BLS 4068 | 08:13–12:51 | 278 | 2 |
| ICE 101 | IC61 619 | 09:14–13:30 | 256 | 1 |
| ICE 277 | Trenitalia 65 / SBB 818 | 10:13–15:01 | 288 | 2 |
| ICE 103 | IC61 623 | 11:14–15:31 | 257 | 1 |

Primeira opção: Baden-Baden 07:16 → Basel SBB 08:47 ICE 273 (DB Fernverkehr AG, de_DELFI.gtfs.zip); Basel SBB 09:30 → Interlaken Ost 11:28 IC61 615 (SBB, ch_opentransportdataswiss27.gtfs.zip). 252 min entre estações, 43 min de intervalo em Basel, incluindo perna WALK de 15 min/352 m modelada. Não confundir tempo de transferência modelado com mínimo oficial. Último trecho chega a Ost, não West. 31 min abaixo dos 283 min da amostra Germany long de 20/12 (mesmo destino e data), sem alegar mínimo global. Alternativas incluem feeds it_trenitalia.gtfs.zip, não necessariamente novas fontes independentes. A origem DELFI é um sinal concreto de ampliação de cobertura: https://www.opendata-oepnv.de/ht/en/organisation/delfi/start ; download oficial exige cadastro. Transitous agrega os feeds e não comprova independência ou circulação.

Fonte e atribuição: https://transitous.org/sources/ ; política https://transitous.org/api/ permite teste leve de protótipo e exige aplicação não comercial/open source para integração, identificação com contato no User-Agent, atribuição e coordenação para uso automatizado significativo. Sem agendamento, chamadas em CI, importação automática ou gravação do JSON bruto. Não foi verificada licença individual de todos os feeds. Nenhuma nova admissão produtiva: validar proveniência, identidade, calendário e compatibilidade com contrato REC06 antes de qualquer promoção. Priorizar poucas consultas manuais dirigidas se conforme a política, não coletar catálogo inteiro pela API pública. Cobertura projetada continua 273/340, sujeita à CI.


## Rodada 7 — consolidação e decisão de escopo

Resultados retidos integralmente em data50b1_post_change_2026_12_20.json (run 47683723010, ambos jobs aprovados) e data50b1_post_change_crossfeed_2026_12_20.json (run 47684124242, cinco jobs aprovados, join 146191976626). Os hashes dos três arquivos são agora fixados no coletor. A nova busca integrada de 20/12 tem dois candidatos do mesmo par Dijon–Interlaken, um para cada estação. TGV 9213 (número inferido do identificador SNCF, não comercial verificado pelo coletor) 14:01–15:26 até Basel SBB; IC61 977 15:58–17:59 Ost, passagem/chegada a West 17:53. Intervalo 32 min, identidade do hub revisada, transferência hipotética. Duração 238/232 min. Não somar as duas alternativas como dois pares. A fonte SNCF https://www.sncf-connect.com/train/horaires/dijon/bale, aberta em 06/12/2026, L21–43, confirma os horários de 9213 para domingo 06/12, não 20/12. https://network.sbb.ch/en/station/BS/target/IO confirma serviço direto com minuto de partida :58, sem confirmar a data e o número individual. As fontes secundárias também não estabelecem o itinerário integral de 20/12; sem promoção. 

Baden-Baden: o piloto Transitous foi conferido novamente contra o arquivo local integral e seu SHA-256. Não há contrato produtivo existente para importar uma composição GTFS crossfeed ou itinerário de roteador externo como evidência REC06; o contrato de composição revisada exige capturas direcionais e calendário anual explicitamente revisado. Não contornar esse limite com resumo secundário artificial, nem estender o contrato neste PR. Conservar as duas cidades como pendentes, com candidatos mais ricos para DATA50B1A. Liège também permanece pendente. 

As buscas pós-mudança (8 candidatos single-feed e 2 crossfeed, três pares distintos) não são admissões. Teste de regressão adicional confere escopo, hashes, calendário, relógios, conexões e ausência de promoção dos relatórios retidos. Os únicos novos registros produtivos propostos continuam Reims, Kehl e Nancy. A cobertura de 273/340 (80,29%) é projetada até o gate CI e não confirmada por este relatório. 

Decisão de escopo acordada com o usuário: encerrar DATA50B1 após CI completa e revisão, sem tentar fechar todas as lacunas nem criar importador Transitous aqui. DATA50B1A deve tratar ingestão local, proveniência, normalização, deduplicação e revisão sob contrato explícito, sem chamadas automatizadas à API pública. Não declarar aprovação de testes cancelados por novos commits, nem fazer merge com CI pendente.


## Rodada 8 — correções após CI 47684855342

A suíte detectou seis falhas: delta REC10 não comprovado para Nancy–Interlaken; contagens LOG01C1/C2 anteriores ao lote; DATA41A/DATA44B esperavam linhas históricas intactas sem restaurar as substituições documentadas, e DATA44B também esperava ausência de Nancy. Não se alterou a política de qualificação para satisfazer testes. Nancy–Interlaken West (296 min) foi retirada do overlay e da registry produtiva; o manifesto retém sua linha proposta, estações, capturas, composição e revisão anual sob `deferred`, para investigação da discrepância. A ausência de delta não identifica por si só a causa: não alegar ganho nem relaxar o gate. O escopo pós-mudança de 20/12 continua congelado conforme a pesquisa efetivamente executada, quando Nancy era proposta de admissão; atualmente 12 pares imperdíveis seguem pendentes.

Os dois registros restantes (Reims e Kehl) apresentaram o delta esperado no teste que falhou exclusivamente por Nancy. Os testes históricos agora restauram apenas as duas substituições com verificação de igualdade integral do registro novo e original explicitado no manifesto. Os testes de planejamento foram ajustados para a expectativa de um novo par do núcleo (Kehl–Interlaken); a CI deverá confirmar também a paridade entre consumidores e ausência de alterações nos demais pares. Projeção revisada: 272/340 = 80%, 204/238 pares essenciais, 68 pendências totais. Não declarar CI aprovada antes da execução completa do novo head.
