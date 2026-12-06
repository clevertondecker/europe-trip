# DATA50B2 — Registro de pesquisa

## Rodada 01 — 06/12/2026

HEAD inicial 9f9560bdfce3a9ce6e71186cf0ba9e083eee19ad; CI 47694487238 aprovada. Cesta pública REC12: Esch 2/13, Namur 4/13, Arlon 5/13, Liège 5/13, Trier 5/13, todos utilizáveis. Catálogo: respectivamente 11, 18, 19, 19, 18 de 58 elegíveis. Nenhuma alteração produtiva nesta rodada.

| Par | Fonte consultada | Resultado e decisão |
|---|---|---|
| Namur → Basel SBB | https://www.thetrainline.com/en/train-times/namur-to-basel-sbb | Resumo 353 min; tabela 15/12/2026 mostra opções de 382–413 min (ex. 13:46–20:08, 3 trocas). Operador listado Flixbus, modalidade não comprovada. Variante https://www.thetrainline.com/train-times/namur-to-basel-sbb mostra 01/12/2026 14:45–20:38, 353 min, 3 trocas. Não são fontes independentes; não admitir. |
| Esch → Basel | https://www.thetrainline.com/en/train-times/basel-to-esch-sur-alzette | Sentido inverso, 216 min; não reutilizar como ida. |
| Esch → Colmar | https://www.sncf-connect.com/train/horaires/esch-sur-alzette/colmar | URL inacessível na consulta; não prova ausência de serviço. |
| Arlon → Belfort | https://www.sncf-connect.com/train/horaires/arlon/belfort | URL inacessível; estação TGV da referência anexada não equivale automaticamente ao centro. |
| Trier → Colmar | https://www.sncf-connect.com/train/horaires/trier/colmar | URL inacessível. |
| Namur → Basel | https://www.sncf-connect.com/train/horaires/namur/bale | URL inacessível. |
| Liège → Belfort | https://www.sncf-connect.com/train/horaires/liege/belfort | Captura histórica 23/07/2026: Liège-Guillemins 09:32, Eurostar 9426, Paris Nord 12:05, Paris Gare de Lyon 14:22, TGV Lyria 9215, Belfort-Montbéliard TGV 16:38. 426 min incluindo troca entre estações; não é chegada ao centro, transferência urbana não qualificada. Manter como pista, não promover. |

Fontes auxiliares: https://www.sncf-connect.com/train/horaires/colmar/belfort apresenta 06/12/2026 Colmar 07:25–Mulhouse 07:46 TER 96151, Mulhouse 07:52–Belfort-Montbéliard TGV 08:15 TGV 12181/5521; conexão de 6 min não deve ser automaticamente aceita em composição. https://www.thetrainline.com/en/train-times/basel-to-colmar mostra 06/12/2026 Basel SBB 06:21–Colmar 07:04 TER 96206, sentido inverso ao necessário para chegar a Basel via Colmar. https://www.sncf-connect.com/train/horaires/belfort/liege é sentido inverso. Nenhuma soma de mínimos realizada.

Próxima rodada: buscar horários oficiais CFL Esch–Luxembourg/Bettembourg e Luxembourg–Metz/Strasbourg na mesma data; verificar se há opção integral oficial ou composição elegível com estações e espera explícitas. Investigar DB Trier–Colmar/Freiburg e SNCB Arlon/Namur–Luxembourg. Não repetir URLs inacessíveis sem variante de fonte/data. Priorizar estações centrais, especialmente Belfort Ville. Manter 13 pares iniciais como fila; nenhum foi admitido, não confundir pesquisa com cobertura. Meta permanece 8/13 por base.

## Rodada 02 — 06/12/2026 — lote manual Transitous, 07/12/2026

Quatro respostas completas fornecidas pelo usuário. Consulta informada: 07/12/2026 07:00 CET, numItineraries=5, minTransferTime=15, realtimeMode=OFF. requestParameters vazio em todos os arquivos; parâmetros não comprovados pelo JSON. Coordenadas START/END correspondem às consultas solicitadas. Todos os trechos motorizados dos 20 itinerários declaram scheduled=true, realTime=false e cancelled=false; não prova operação. 15 itinerários só ferroviários (com caminhadas), 5 com ônibus/coach. Atribuição https://transitous.org/sources/ e https://transitous.org/api/; feeds originais e respectivas licenças ainda não reproduzidos. Não armazenar geometrias ou IDs opacos.

| Arquivo | Bytes | SHA-256 |
|---|---:|---|
| transitous-esch-basel.json | 375200 | 87723e62c0e8b490a2176d0f69e09c61c887c4fb31d73b71a8dd558cf0ede0ef |
| transitous-esch-colmar.json | 264756 | a98df809e118b00728a2ea86b21a0ce33e4492f446bd44d5de309e581e89198d |
| transitous-esch-freiburg.json | 340324 | 2bbdd3689d0aafe50d58571e326144dff0ef523d51e515f330d809d548cac4c4 |
| transitous-namur-basel.json | 368814 | 7909df5921ea6bfb9ca4daeead6ff49d30e4e3eb067417460ea1cbd2e0e52d9e |

Inventário na ordem original: total com acesso / elapsed entre primeiro e último trecho motorizado (min); R=ferroviário, M=misto. Os M não são tempos ferroviários.
- Esch–Basel: 295/293 R; 355/353 R; 378/376 M; 260/258 R; 700/697 M.
- Esch–Colmar: 250/246 R; 310/306 R; 203/199 R; 250/246 R; 250/246 R.
- Esch–Freiburg: 320/317 R; 335/332 M; 391/385 M; 273/270 R; 366/361 M.
- Namur–Basel: 417/415 R; 366/364 R; 417/415 R; 444/442 R; 417/415 R.

### Melhores amostras ferroviárias retornadas (CET)
| Par, opção | Trechos programados | Esperas | Elapsed |
|---|---|---|---:|
| Esch–Basel, 4 | Esch-sur-Alzette Gare 10:32 RE 6836 Luxembourg Gare Centrale 11:00; Luxembourg 11:15 TGV 9879 Mulhouse 13:54; Mulhouse 14:19 TER 96123 Basel SBB 14:50 | 15/25 | 258 |
| Esch–Colmar, 3 | Mesmo RE; Luxembourg 11:15 TGV 9879 Strasbourg 12:58; Strasbourg 13:21 TER 96253 Colmar 13:51 | 15/23 | 199 |
| Esch–Freiburg, 4 | Mesmo RE e TGV a Strasbourg; Strasbourg 13:22 TER 87431 Offenburg 13:55; Offenburg Bahnhof 14:32 ICE 371 Freiburg Hbf 15:02 | 15/24/37 | 270 |
| Namur–Basel, 2 | Namur 08:46 IC 2107 Luxembourg (LU) 10:49; mesmo TGV a Mulhouse e TER a Basel | 26/25 | 364 |

Proveniência declarada pelo roteador, não replay independente:
- RE 6836: trip 20261207_10:07_lu-administration-des-transports-publics_24890761; lu_administration-des-transports-publics.gtfs.zip/stop_times.txt:74635:74652; 000220402046 → 000200405060 (prefixo lu-administration-des-transports-publics_).
- TGV 9879: trip 20261207_11:15_fr-horaires-sncf_FR:ServiceJourney::SN9879FERRE_13528230; fr_horaires-sncf.netex.zip/sncf_netexfr_20261204_2122.xml:646792469:646792469; LMU:c24c10e0-fa0b-11e9-b755-b1228bd14244 → LMU:aff85880-cb0a-11e8-8bfa-f784c1c7c611 (Mulhouse) ou LMU:6a30e1a0-cb0a-11e8-8bfa-f784c1c7c611 (Strasbourg).
- TER 96123: trip 20261207_14:19_fr-horaires-sncf_FR:ServiceJourney::SN96123FERRE_13555586; mesmo arquivo Netex :641786036:641786036; Mulhouse → LMU:a25be970-337a-11e9-b154-294c36c22c4f (Basel).
- TER 96253: trip 20261207_13:21_fr-horaires-sncf_FR:ServiceJourney::SN96253FERRE_13513770; mesmo arquivo :643258101:643258101; Strasbourg → LMU:b00f3be0-cb0a-11e8-8bfa-f784c1c7c611 (Colmar).
- TER 87431: trip 20261207_13:22_fr-horaires-sncf_FR:ServiceJourney::SN87431FERRE_13556238; mesmo arquivo :586026618:586026618; Strasbourg → LMO:71df2fa0-3a69-11e9-8417-bb1d8a705241 (Offenburg).
- ICE 371: trip 20261207_08:43_de-DELFI_3509094750; de_DELFI.gtfs.zip/stop_times.txt:55770645:55770656; de-DELFI_de:08317:14506:1:1 → de-DELFI_de:08311:6508:7:3.
- IC 2107: trip 20261207_07:33_be-sncb_88____:007::8814001:8200100:16:1049:20261211; be_sncb.gtfs.zip/stop_times.txt:323333:323348; be-sncb_8863008 → be-sncb_8200100.

Caminhadas internas modeladas de 15 min já incluídas na espera: Esch–Luxembourg interface de feeds 96 m, sem folga adicional; Mulhouse/Strasbourg 0 m; Offenburg interface 206 m, 22 min de folga; Namur via Luxembourg 192 m, 11 min de folga. Acessos inicial/final respectivamente 1/1, 1/3, 1/2, 1/1 min. Não somar duas vezes.

### Corroboração documental
- CFL tabela anual https://www.mobiliteit.lu/wp-content/uploads/horaires-new/cfl/2025-12-14/60c.pdf?v=20251120 página 2, conferida visualmente: validade 14/12/2025–12/12/2026, RE 6836 Esch 10:32 → Luxembourg 11:00, símbolo segunda a sábado exceto feriados, 07/12 segunda e não consta da lista de feriados na mesma página. RE 6835 09:32–10:00 também publicado (alternativa com maior intervalo, não retornada no lote selecionado). Identidade da estação Esch https://www.cfl.lu/fr-fr/network/station/gare-de-esch-sur-alzette.
- SNCF https://www.sncf-connect.com/train/horaires/luxembourg/mulhouse tabela aberta de segunda 07/12 (linhas 21–23/96–101): TGV 9879 direto 11:15–13:54; https://www.sncf-connect.com/train/horaires/luxembourg/strasbourg linhas 21–23/98–103: mesmo TGV 11:15–12:58.
- SNCF https://www.sncf-connect.com/train/horaires/mulhouse/bale linhas 21–23/216–224: TER 96123 14:19–14:50; https://www.sncf-connect.com/train/horaires/strasbourg/colmar linhas 21–23/122–126: TER 96253 13:21–13:51. Ambos diretos na mesma data. Esch–Basel e Esch–Colmar têm horários de todos os trechos corroborados, não operação ou bilhete único. Não são mínimos publicados. Não há promoção nesta rodada: REC06 anual usa registro suíço revisado com calendário próprio; CFL exige registro explicitamente revisado de fonte/calendário e ligação de estação. Não falsificar origem SNCF ou Swiss. Próximo passo: avaliar extensão estritamente declarativa do registro anual, sem flexibilizar checagens, e testar mutações e delta exato. Preferir margem superior a 15 min se usar composição alternativa, sem confundi-la com o JSON.
- SNCF https://www.sncf-connect.com/train/horaires/strasbourg/offenbourg linhas 104–110 confirma TER 87431 13:22–13:55. DB https://www.bahn.de/reisen/view/verbindung/offenburg/freiburg.shtml mostra opções de 14/12, não confirma ICE 371 na data 07/12. Esch–Freiburg permanece parcial.
- SNCB https://www.belgiantrain.be/-/media/files/pdf/support/riv/lines-leaflets/fr/l162-dec2024-fr-v2.ashx#page=8 texto da tabela de dias úteis indica IC 2107 Namur 08:47, Luxembourg 10:49 (diferença de 1 min, não reprodução exata). A captura visual da página específica não foi concluída; TrainConnect mostra 08:46–10:49 para calendário posterior (15/12). Não misturar calendários. Namur–Basel permanece parcial; verificar tabela datada ou alternativa oficial.

### Decisão e métricas
4 pares candidatos, 2 com todos os horários corroborados e 2 parciais; zero admissões efetivas nesta rodada. Cesta REC12 continua Esch 2/13, Namur 4/13, Arlon/Liège/Trier 5/13. Catálogo 11/58, 18/58, 19/58, 19/58, 18/58, respectivamente, conforme baseline anterior; recorte privado de 14 destinos não identificado. Potencial +2 Esch se o contrato de evidência for satisfeito e CI validar. Não repetir consultas Transitous deste lote. Priorizar admissão das duas composições documentadas antes de expandir; depois verificar DB e SNCB e usar corredor Luxembourg–Strasbourg para outros pares. Nenhuma mudança de política, dado produtivo ou confirmação de 2027.


## Rodada 03 — admissão proposta Esch–Basel e Esch–Colmar

Reabertura e conferência dos quatro JSONs: hashes e itinerários da rodada 02 reproduzidos. Conferência visual CFL 60c página 2: RB 6885 Esch-sur-Alzette 10:02 → Luxembourg 10:30, segunda a sábado exceto feriados, 07/12/2026 dentro da validade e não listado como feriado. Optamos por esse alimentador anterior (45 min em Luxembourg) em vez do RE 6836 do Transitous (15 min), para evitar conexão no limite. É uma composição alternativa, não reprodução do itinerário retornado.

SNCF tabelas abertas na mesma data: TGV INOUI 9879 11:15 → Strasbourg 12:58 / Mulhouse 13:54; TER 96253 13:21 → Colmar 13:51 (23 min); TER 96123 14:19 → Basel SBB 14:50 (25 min). URLs na rodada 02. Origem confirmada pela página oficial CFL Esch/Alzette; identidade Luxembourg já revisada no registro e na página CFL https://www.cfl.lu/fr-FR/network/station/Gare-de-Luxembourg. Composição Esch–Colmar 229 min; Esch–Basel 288 min. Registro anual CFL separado e restrito ao serviço/calendário efetivamente revisados; mesmas validações de estações, horários e conexões, sem flexibilizar REC10. Manifesto data50b2_esch_rail_admissions_2026_12.json preserva as duas opções rodoviárias integrais DATA44C substituídas. Isso aumenta cobertura de trem, não necessariamente total de pares avaliados (as opções integrais já podiam contribuir). Teste exige delta ferroviário +2, nenhuma perda de pares avaliados nem mudança em mínimos comparáveis; CI pendente. Cesta de 13: Esch projetado 4/13 ferroviário; catálogo 13/58. Demais cidades inalteradas. Não é mínimo, disponibilidade 2027, retorno, garantia de operação ou de conexão.

## Rodada 04 — dois imperdíveis Esch e correção estrutural

CI 47696647105 job checks 146231148259 falhou na validação de stops anuais: captura CFL continha campo service indevido na chegada. Removido somente esse campo, sem alterar o contrato ou os horários. Revisão visual CFL 60c p.2 confirma 10:02–10:30 RB 6885; tabelas SNCF anteriores reconferidas. Esch–Obernai: reutiliza CFL e TGV 9879 até Strasbourg 12:58, TER 31712 direto 13:15–13:54 (https://www.sncf-connect.com/train/horaires/strasbourg/obernai, 07/12, linhas 197–209). Esperas 45/17 min, 232 min. Esch–Interlaken West: reutiliza composição até Basel 14:50 e IC61 627 15:30–17:22, captura anual já revisada de 07/12 e reconferida visualmente (500 p.5, 310 p.4); https://www.bls.ch/de/unternehmen/projekte-und-hintergruende/bauprojekte/interlaken-ost confirma suspensão West–Ost nessa data. Esperas 45/25/40 min, 440 min. Não há referência anterior REC06 para estes dois pares. Sem nova política, sem inferir Ost ou 2027. Manifesto data50b2_esch_mandatory_admissions_2026_12.json; testes do delta +2 adicionais, sem mudança de mínimos. Projeção acumulada Esch 6/13, catálogo 15/58; confirmação condicionada à CI. Freiburg segue pendente: a tabela SNCF oferece TGV 9531 direto 19:18–20:26, mas espera de 380 min torna essa alternativa pouco representativa; buscar conexão diurna mais adequada, sem promover apenas para cobertura. Namur segue pendente.

## Rodada 05 — Belfort-Ville e regressões de consumidores

CI 47696908629: checks e shards 1/3 aprovados; testes DATA50B2_ESCH_DELTA e DATA50B2_MANDATORY_DELTA confirmaram 4/13 → 6/13 e 13/58 → 15/58 para os respectivos contrafactuais, inclusive delta e paridade. Dois testes LOG01C1/C2 falharam na expectativa de 272 referências ferroviárias core (observado 275). Catálogo core data/attractions_2027.json inclui Colmar/Basel (excursion, antes integral) e Interlaken (overnight, antes pendente), mas não Obernai/Belfort. Ajuste exato esperado: rail 272→275, integral 83→81, total 355→356, ordinary 189→191; invariantes de consumidores e finanças permanecem. Esch usa rota parcial com planning_reference, não muda recovered_legacy. CI final ainda pendente.

Belfort: SNCF https://www.sncf-connect.com/train/horaires/mulhouse/belfort, tabela aberta de segunda 07/12/2026 linhas 21–23 e 110–116, TER 30420 Mulhouse 14:23 → Belfort-Ville 14:56 direto. Composição com RB 6885 e TGV 9879 já revisados na mesma data, 10:02–14:56 (294 min), esperas 45/29 min. Estação central explicitamente nomeada, não TGV. Sem REC06 anterior. Manifesto data50b2_esch_belfort_admission_2026_12.json, teste de delta +1 em ambos os recortes, nível C, sem alteração de mínimos ou política. Esch projetado 7/13 e 16/58. Freiburg: https://www.sncf-connect.com/train/horaires/strasbourg/fribourg-en-brisgau, mesma data, linhas 236–246 mostram TER 87431 13:22–13:55 e DB 5 14:01–14:31; espera 6 min abaixo do gate, não admitir. Outras opções com intervalos de 4–14 min na tabela não qualificam automaticamente; ICE 371 do Transitous ainda sem fonte oficial direta datada no contrato. Manter pendente, procurar alternativa com margem e identidade explícita. Sem consulta Transitous nova.

## Rodada 06 — Esch–Freiburg, via Basel

Revisão do HEAD 735b0a9: checks aprovados na CI 47697714074, demais shards em andamento. Offenburg–Freiburg https://www.sncf-connect.com/de-de/bahn/abfahrtszeiten/offenburg/freiburg apresenta calendário de domingo 06/12; DB https://www.bahn.de/reisen/view/verbindung/offenburg/freiburg.shtml mostra 14/12. Não usar como reprodução da amostra de 07/12. Mulhouse–Freiburg https://www.sncf-connect.com/train/horaires/mulhouse/fribourg-en-brisgau aberto em 06/12 (resultado indexado de 07/12), via Müllheim exige novos vínculos; não misturar datas. Alternativa via Basel: https://www.sncf-connect.com/train/horaires/bale/fribourg-en-brisgau, tabela aberta 07/12, linhas 21–23 e 123–127: CFF 104 Basel SBB 15:16 → Freiburg Hbf 15:52 direto, parada Basel Bad Bf 15:23. Quadro oficial DB https://db.info/downloads/schedule/Regeltafel_424.pdf, página 9, conferido visualmente na edição 12/10/2026: ICE 104 Basel Bad Bf 15:25 → Freiburg Hbf 15:52, sem restrição de dia indicada. Corrobora modalidade/número no trecho final, não confirma de forma independente a viagem desde Basel SBB. Outra edição visual via bahnhof.de datada 14/06 não usada para calendário. Extensão do validador restrita à identidade CFF 104, par, data e evidência DB específica, sem aceitar prefixo CFF genérico. Composição via CFL e TGV 9879, TER 96123 até Basel 14:50, CFF 104 15:16–15:52, 350 min, esperas 45/25/26. Não é mínimo nem reprodução do itinerário Transitous; opção integral rodoviária anterior preservada no manifesto data50b2_esch_freiburg_admission_2026_12.json. Ganho esperado +1 ferroviário, sem aumento do total avaliável REC10 nesta substituição. Core rail 275→276, integral 81→80, ordinary 191→192; total permanece 356. Testes específicos de mutação e delta; CI pendente. Meta ferroviária Esch projetada 8/13 (61,5%), catálogo 17/58. Próxima prioridade Namur; verificar SNCB fonte datada antes de reaproveitar corredor. Sem novas chamadas Transitous.
