# DATA54 — Primeiro lote de investigação (10/12/2026)

Baseline comum com UX139A: 2a0da49879d3f63798c069a9c542ab103fffb0dc.
As capturas mostram uma cesta privada de 15 destinos, não o fixture REC12 de 13.
Usar a ferramenta audit_data54_logistics com escopo público fixo e, separadamente, arquivo de IDs/prioridades explícitos quando disponível.

## Evidências secundárias consultadas

| Par dirigido | Mínimo / média min | Exemplo histórico da mesma página | Fonte |
|---|---:|---|---|
| Annecy → Wengen | 327 / 410 | 15/09/2026 07:44–13:11, 327 min, 4 trocas | https://www.thetrainline.com/en/train-times/annecy-to-wengen L140–155,192–197 |
| Belfort-Ville → Lauterbrunnen | 230 / 317 | 29/09/2026 09:06–12:56, 230 min, 3 trocas | https://www.thetrainline.com/en/train-times/belfort-ville-to-lauterbrunnen L150–172,193–196 |
| Annecy → Lauterbrunnen | 312 / 391 | 22/09/2026 05:44–10:56, 312 min, 3 trocas | https://www.thetrainline.com/en/train-times/annecy-to-lauterbrunnen L139–173,197–203 |
| Wengen → Strasbourg | 266 / 308 | 25/08/2026 13:11–17:39, 268 min, 3 trocas | https://www.thetrainline.com/en/train-times/wengen-to-strasbourg L134–160,188–200 |

Consultadas em 10/12/2026; exemplos de terça-feira, não horários atuais nem de 2027.
Annecy/Wengen e Belfort/Lauterbrunnen são candidatos a resumo indicativo de ida conforme o contrato DATA53. Annecy/Lauterbrunnen lista também operadores de ônibus; confirmar modo integral antes de propor admissão ferroviária. Não admitir retorno Wengen/Strasbourg por resumo comercial (contrato explícito de retorno exige evidência datada corroborada ou composição revisada).
Nenhum dos quatro pares consta no catálogo REC06 bruto da main consultada; isso não prova ausência em outras fontes. Confirmar precedência e projeção efetiva.

## Retornos de Wengen

DATA53 já tem cadeia oficial revisada para Wengen → Colmar, em 20/12/2026:
WAB 366 → R62 168 → IC61 984 → TER 96250, 17:11–22:04.
O trip ID TER 96250 termina em Strasbourg no feed, mas a retenção DATA53 só documenta o endpoint Colmar. Reutilizar as três pernas suíças revisadas, reter linhas originais das paradas Mulhouse/Strasbourg, validar calendário, sequência, permissões e regras da mesma composição. Não inferir horários das outras paradas do identificador de serviço. Se a composição for válida, registrar os dois retornos separadamente.

## Estado

- Inventário inicial implementado, não executado localmente.
- 4 candidatos documentados, zero novas admissões produtivas confirmadas.
- Tentativa de atualização do catálogo REC06 pelo conector falhou; consulta posterior confirma zero linhas DATA54. Manter candidatos no ledger e resolver a publicação de forma verificável.
- Metas: 80% de ida utilizável no escopo geral; 100% dos imperdíveis; 90% de retornos gerais e 100% dos imperdíveis em bases prioritárias. Não tratar meta como resultado.
- Próximo lote: inventário público completo, retenção oficial dos dois retornos de Wengen, demais lacunas por ordem de prioridade; testes e relatório antes/depois.

## Lote 1 — reabertura e publicação (10/12/2026)

A auditoria pública inicial passou no run 48663591987, job 149570707833, HEAD 32f8f73: 349/442 idas utilizáveis, 109/192 retornos classificáveis em 15 bases e 180 pares únicos na fila (inclui divergências). Não é a cesta privada.

As páginas foram reabertas e passaram a exibir tabela de terça-feira 15/12/2026. Não combinar média de setembro com tabela de dezembro. Substituir as propostas de ida anteriores pelos snapshots coerentes:

| Par | Mínimo / média min | Exemplo datado | Estado |
|---|---:|---|---|
| Annecy → Wengen | 319 / 374 | 10:44–16:11, 327 min, 4 trocas | publicado, CI pendente |
| Belfort-Ville → Lauterbrunnen | 230 / 307 | 10:06–13:56, 230 min, 3 trocas | publicado, CI pendente |
| Annecy → Lauterbrunnen | 304 / 359 | 10:44–15:56, 312 min, 3 trocas | retido: página lista também ônibus |
| Wengen → Strasbourg | 266 / 323 | 14:11–18:39, 268 min, 3 trocas | retido: contrato de retorno não satisfeito |

Fontes: mesmas URLs do primeiro lote; Annecy/Wengen L129–155,192–200; Belfort/Lauterbrunnen L133–158,199–205; Annecy/Lauterbrunnen L137–155,203–211; Wengen/Strasbourg L129–158,189–200. As amostras são indicativas, não confirmação de serviço.

Publicação do catálogo contornou falha de conteúdo grande pela API de objetos Git. Commit baeed308: comparado ao pai, exatamente um arquivo alterado, 52 adições e zero remoções. Nenhuma alteração de critério, retorno ou preço; validação produtiva pendente.

## Lote 2 — retornos Wengen e pesquisa de idas (10/12/2026)

Run 48664056038, artifact 16462938072, ZIP SHA256 25144ab827dc87e4b3e066d9a404dab3b93821c789297b4b85b215d1bf835445 conferido. Feed SNCF SHA256 f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350, mesmo feed DATA53; trip TER 96250, service_id 000161, calendar_dates 20261220 exception_type 1, route type 2, sem frequências, boarding Basel permitido, desembarque permitido nos quatro pontos. Basel 21:21; Saint-Louis 21:29 (seq 1); Mulhouse 21:43 (seq 2); Sélestat 22:17 (seq 4); Strasbourg 22:39 (seq 5). Reuso das três pernas Swiss revisadas WAB 366 / R62 168 / IC61 984, com transferências 36/35/21 minutos; nenhuma mudança na composição DATA53 Colmar. Quatro retornos publicados: 258/272/306/328 min respectivamente; não representam horários de 2027, mínimos gerais ou retorno pós-passeio confirmado.

Novas idas secundárias (capturas coerentes, sem prova de operação):

| Par | mínimo/média | amostra | fonte |
|---|---|---|---|
| trier → interlaken | 422/484 | 2026-11-10 12:01–19:03, 422 min, 3 trocas | https://www.thetrainline.com/en/train-times/trier-hbf-to-interlaken-ost |
| baden_baden → amsterdam | 308/448 | 2026-12-15 14:04–19:29, 325 min, 3 trocas | https://www.thetrainline.com/en/train-times/baden-baden-to-amsterdam-centraal |
| baden_baden → lauterbrunnen | 250/308 | 2026-12-15 09:16–13:26, 250 min, 2 trocas | https://www.thetrainline.com/en/train-times/baden-baden-to-lauterbrunnen |
| nancy → lauterbrunnen | 342/456 | 2026-12-15 14:14–19:56, 342 min, 4 trocas | https://www.thetrainline.com/en/train-times/nancy-to-lauterbrunnen |

Dijon/Lauterbrunnen (265/423 min) e Freiburg/Lauterbrunnen (200/244 min) retidos para confirmação de modalidade; páginas listam Flixbus. Sélestat/Lauterbrunnen e Arras/Interlaken Ost: páginas diretas indisponíveis; pesquisar composição oficial/identidade Ost versus West. Annecy/Lauterbrunnen mantido em triagem. A CI deve medir ganho no mesmo denominador e testar os registros; não declarar cobertura atingida até resultado real.

## Lote 3 — reuso da cadeia a partir de Lauterbrunnen

R62 168 possui embarque permitido às 18:01 em Lauterbrunnen, como comprovado pelo registro original DATA53. IC61 984 e TER 96250 mantêm as conexões revisadas de 35 e 21 min. Novos pares: Saint-Louis 18:01–21:29 (208 min), Colmar 18:01–22:04 (243 min), Sélestat 18:01–22:17 (256 min). Dois transbordos; nenhuma duração de Wengen reutilizada indevidamente. Colmar usa o endpoint DATA53 original; os outros dois usam o artifact 16462938072. Sem substituição de retornos existentes de Metz, Mulhouse ou Strasbourg.

## Lote 4 — integração UX139A e novos destinos imperdíveis

Main 7db52ec incorporada via merge 80cc308; apenas os três arquivos UX139A foram trazidos. Auditoria do HEAD 27cc387 (run 48665532422, ZIP 16465325943, SHA256 3220bee38af79941081efd0eaa97d4ed1b986e214c0c3bb44989df4a608d913d): cenário público fixo 354/442 idas e 112/192 retornos (base 349/442, 109/192), 172 pares pendentes. Cenário expandido de 16 destinos (não privado): 380/544 idas, 123/237 retornos, 282 pares pendentes. Comparação antes/depois expandida ainda exige baseline da main com mesmo escopo.

Quatro novos resumos indicativos consultados em 10/12/2026; exemplos e estatísticas de cada captura preservados, inclusive datas passadas; não extrapolar para 2027.

| Ida | Mínimo/média (min) | Exemplo | Fonte |
|---|---|---|---|
| karlsruhe → wengen | 275/335 | 2026-10-27 10:01–14:41, 280 min, 3 trocas | https://www.thetrainline.com/en/train-times/karlsruhe-hbf-to-wengen |
| dijon → wengen | 250/447 | 2026-08-18 11:01–15:11, 250 min, 3 trocas | https://www.thetrainline.com/en/train-times/dijon-ville-to-wengen |
| offenburg → lauterbrunnen | 236/302 | 2026-10-06 09:30–13:26, 236 min, 2 trocas | https://www.thetrainline.com/en/train-times/offenburg-to-lauterbrunnen |
| baden_baden → wengen | 265/323 | 2026-12-15 09:16–13:41, 265 min, 3 trocas | https://www.thetrainline.com/train-times/baden-baden-to-wengen |

Karlsruhe/Lauterbrunnen: https://www.thetrainline.com/en/train-times/karlsruhe-to-lauterbrunnen L158–181, 265/333 min, lista também Flixbus; mantida pendente de confirmação de modalidade. Sélestat/Lauterbrunnen e Sélestat/Wengen: Rome2Rio https://www.rome2rio.com/s/S%C3%A9lestat/Lauterbrunnen e https://www.rome2rio.com/fr/s/S%C3%A9lestat/Wengen-Canton-de-Berne-Suisse são pistas; sem composição revisada, não admitir. SNCF https://www.ter.sncf.com/grand-est/se-deplacer/prochains-departs/S%C3%A9lestat-87214056 confirma estação, Wengen Tourismus https://wengen.swiss/en/destination/getting-here.html confirma último trecho WAB, não horários integrais.

## Lote 5 — Transitous e revisão da CI

Piloto manual: ver DATA54_TRANSITOUS_PILOT_LOT1.md. Seis consultas, 34 itinerários; nenhum promovido diretamente por conter conexões abaixo da margem editorial. A coleta independente no sentido de método (não de origem dos dados) run 48666500838, artifact 16463954596 (SHA256 7c68b52490207b81e6cc87841c3ad6e415e980f0d0cebc7c8707cf201db91a7b), encontrou dois candidatos Sélestat → Lauterbrunnen de 255 min, sábado 06:11–10:26 e domingo 08:11–12:26. Domingo TER 96209 / IC61 615 / R62 159; conexões 22 e 36 min. Próximo passo: reter linhas oficiais exatas, verificar calendário e permissões, procurar WAB posterior sem reduzir margem, sem inferir simetria. A opção Transitous de 225 min entre estações usa conexão de 6 min em Interlaken Ost e permanece candidata.

CI 48666507539: falhas nos checkpoints históricos DATA50B2/DATA51 e totais LOG01C1/C2, não nos testes específicos das sete novas composições (aprovados). Commit 81b1244 isola os 17 pares DATA54 exatos dos checkpoints antigos e mantém teste de consumidores vivos (298 referências ferroviárias recuperadas, em vez de 289). Validação pendente no HEAD corrigido. Não alterar contrato produtivo nem os valores históricos para esconder regressões.

## Lote 6 — novas idas documentais conservadoras

Run 48669142501; artifacts SNCF 16466706722 (SHA256 9c326f3b58ffe92650be779342d2cf63eb4c0583d602ddcb56a708b5eeb4ab8f) e Swiss 16464944404 (SHA256 d5aa637235cd6638b9a383de05b204a07fae370629b2424f6e509189afec2c62). Mesmos feeds fixados. Verificados trips, calendários/exceções, permissões e estações. TER 96209 ativo por exceção 001244 positiva; IC61 615 normalmente seg–sex, positivo em 20/12/2026; R62 159 ativo diariamente; WAB 361 .66 TA+5o ativo, a variante .49 TA+5p tem exceção negativa e foi descartada. Basel 09:08–09:30, Interlaken Ost 11:28–12:04 (regra direcional 5 min), Lauterbrunnen 12:26–13:00 (sem regra exata publicada no artefato, margem editorial 34 min). Nenhum tipo 3 nas regras retidas para essas conexões. Não confirmar operação/conexão protegida/2027.

- Sélestat → Lauterbrunnen 08:11–12:26, 255 min, 2 trocas.
- Sélestat → Wengen 08:11–13:11, 300 min, 3 trocas.
- Saint-Louis → Wengen 09:01–13:11, 250 min, 3 trocas.

Somente os três pares realmente pendentes na auditoria ampliada (artifact 16463144995) foram incluídos. Strasbourg/Mulhouse/Colmar já possuíam referências classificáveis no escopo e não foram substituídas. Validador compartilhado recebe papel outbound apenas no registro explicitamente aprovado; os registros de retorno existentes preservam o default. Não alterar a margem de 20 minutos. Admissões totais: 20, sujeitas à CI e nova auditoria.

## Lote 7 — Belfort e revisão Transitous 2

Admitida ida Belfort-Ville → Wengen, 07:36–13:11, 335 min, quatro trocas de 31/22/36/34 min. SNCF artifact 16466902804 SHA256 592b539fd6779b983ab01ca8139fef97e8bc4728532b1bd0dc2cfc5f3be9f5e8: TER 830447 trip com sufixo 20270530, service_id 000010, exceção positiva 20261220, route type 2, embarque Belfort-Ville seq 0, desembarque Mulhouse seq 9 permitido, sem frequências. Variante com service_id 000012 não ativa nessa data. TER 96209 usa parada Mulhouse seq 3 às 08:46 e Basel seq 5 às 09:08 (artifact 16466706722); mesma parada física para transbordo, nenhuma restrição de transferência nas linhas retidas. Demais pernas já qualificadas. Sem confirmação de mínimo geral, operação, retorno ou 2027. Total 21 admissões.

Coleta Swiss lote 2 falhou por exceder limite de variantes ao buscar números genéricos; substituída por nove trip IDs exatos das respostas do Transitous (duas alternativas Wengen→Metz), mantendo reporte explícito de IDs ausentes. Nenhuma admissão automática. Retornos a Belfort continuam pendentes (alternativas multimodais ou pernoite). 

## Lote 8 — divergência de identificadores entre versões Swiss

Run 48671292141, artifacts Swiss 16467596508 SHA256 66d12235385f1c1c8145e2e91daa30cf3ba17a976a949b639d5b4f5da8f8aa0d e SNCF 16467328909 SHA256 5443abd7266054a9310d5960f4986431df7204beb49252164bb6058e9ef2a1c1. Conferidos com ZIPs originais. A presença dos nove IDs suíços não comprova a identidade dos serviços: .154 no feed fixado é WAB 346 12:11, não WAB 358 15:11; .62 é R62 158 15:31, não R62 160 16:01; .18 ICE 100 não ativo no domingo; .13 RE 4231 tem exceção negativa; .42 IC6 é 648, não 982. Não admitir nenhum desses itinerários integralmente por ID. SNCF TER 96242 20:21–20:44 e TGV 9896 21:12–23:01 (Mulhouse→Metz) ativos por exceções positivas (000161, 011477); Lyria 9234 19:33–19:55 (não 19:53 da API) ativo via SNCF 010946. Próxima retenção: linha + número comercial Swiss, serviço ativo na amostra, depois conferir relógios/estações/permissões; não relaxar margem. Auditoria 48671292145: 356/442 idas e 112/192 retornos (escopo público), 388/544 idas e 123/237 retornos (expandido), 274 pares pendentes. A meta de retorno continua não atingida.

## Lote 9 — retorno Metz/Thionville após reconciliação de fontes

Run 48671798171 aprovado; ZIP Swiss 16467507002 SHA256 5f8412cb1a6b6e52238ef36f16977d86edd736a5e95fc7960764978be0ea3173, SNCF 16467059881 SHA256 bec2fd5650c1bdd3aa22a311035a493aa96e7620fca4ffa14fdb26d4902eb9e2. Sete serviços Swiss ativos, nenhum ausente. WAB 360 .150 (TA+5o diário) 15:41–15:55, seq 4→6, flags 0/0. R62 162 .59 16:31–16:54, RE9 4231 .14 17:29–17:48 (TA+9y domingo), IC6 982 .139 18:22–20:00. Mesmas linhas DATA53 rechecadas. Regras direcionais Interlaken 300s, Spiez 240s, nenhuma proibição nas conexões revisadas. SNCF TER 96242 20:21–20:44, TGV 9896 21:12–23:01 Metz, 23:23 Thionville seq 12, service_id 011477 exceção positiva 20261220; variantes inativas 23:30 descartadas. Embarque/desembarque permitidos, sem frequências.

Quatro pares antes pendentes (audit 48671292145), sem substituir registros: Wengen→Metz 440min; Wengen→Thionville 462min; Lauterbrunnen→Thionville 412min; Kandersteg (oeschinen)→Thionville 369min. Conexões Wengen 36/35/34/21/28 min, Lauterbrunnen 35/34/21/28, Kandersteg 38/21/28. Kandersteg não é o lago. Saídas antecipadas e chegadas tardias: amostra documental, não retorno pós-passeio confirmado nem horário 2027. Total 25 novas admissões, sujeito à CI. Retornos Belfort permanecem pendentes, alternativas ônibus/pernoite sem contrato integral revisado.

## Lote 10 — primeiras nove admissões do Transitous 3

Run 48673607656, SNCF artifact 16468527565 SHA256 d12a8fde8418aec7647c480881ab018b5a3754124e5000bd74664b756b5063c8, Swiss artifact 16469137371 SHA256 42cada5f0d95fefc472f33e2259408912379aa1fb8184cacab96ff3149669de9. Arquivos originais inspecionados. Todos os serviços usados ativos em 20/12/2026 (ICE 279 por exceção positiva), sem frequências, tipo ferroviário 2/102/106 ou WAB 116 exato, embarque/desembarque permitidos e estações vinculadas pelos pais. Regras Interlaken Ost 300s; sem proibição ou conexão abaixo de 20 min. Lyria 9211 sai de Mulhouse 13:05 no SNCF (13:06 no roteador), margens revisadas 21/27 min. Fonte SNCF utilizada para Lyria em vez de aceitar tipo Swiss 101 sem revisão. Não inferir mínimo ou operação.

| Par | Minutos | Margens |
|---|---:|---|
| haguenau → lauterbrunnen | 352 | 22/21/32/35 |
| haguenau → wengen | 397 | 22/21/32/35/34 |
| saverne → lauterbrunnen | 365 | 28/27/32/35 |
| saverne → wengen | 410 | 28/27/32/35/34 |
| dijon → lauterbrunnen | 295 | 32/35 |
| lauterbrunnen → haguenau | 382 | 35/51/37 |
| wengen → haguenau | 432 | 36/35/51/37 |
| lauterbrunnen → saverne | 397 | 35/51/45 |
| wengen → saverne | 447 | 36/35/51/45 |

Total 34 novas referências. Obernai→Sélestat: TER 831780 16:34–17:05, seq 6→14, service_id 002392 exceção positiva, route type 2, sem frequências, endpoints SNCF 87214288/87214056. Candidato direto confirmado no feed, não promovido até atender contrato de corroboração de retorno direto. Thionville, Alemanha e tram/Kehl seguem pendentes; nenhuma classificação automática.

## Lote 11 — Thionville

Dois pares adicionais do lote 3: Thionville→Lauterbrunnen 433min (11:43–18:56), Thionville→Wengen 478min (11:43–19:41). TGV 9879 (trip OCESN9879F1187_F:OUI:FR:Line::4FA25873-A63A-4A2D-B62F-EF950E45D8A9::82001000:87773002:13:1903:20270228), serviço 011454 ativo por exceção 20261220, desembarque Mulhouse 13:54; Lyria 9213 embarque 15:05 (não 15:06 do roteador), Basel 15:26; IC61 977 15:58–17:59; R62 185 18:34–18:56; WAB 387 19:30–19:41 ativo TA+5x. Margens 71/32/35[/34] min. Todos endpoints, flags, calendário, frequências e tipos revisados nos mesmos ZIPs do lote 10. Total 36 novas referências; CI pendente.

## Lote 12 — qualificação pendente Alemanha/Fluo

ZIP manual 3 reaberto: Kehl ida via RS4 087430 12:54–13:04 Strasbourg; TGV 7701 13:37–14:33 Mulhouse, Lyria 9213 e cadeia suíça já revista. Offenburg→Wengen usa ICE 279 12:31–15:59 Interlaken Ost; Karlsruhe→Lauterbrunnen usa mesmo ICE 279 12:01–15:59; retornos Offenburg usam ICE 100 16:59–20:26. Kehl retornos usam tram D Gare Centrale 23:02–23:26, não equivaler a rail. Obernai→Sélestat TER 831780 GTFS SNCF já retido em 16468527565, 16:34–17:05. Fontes web SNCF Connect e horaires-de-trains.fr consultadas 10/12 não corroboram a data 20/12 (mostram outra data); não admitir por similaridade. Coleta nova usa arquivos alemães já fixados DATA50A e Fluo integrado oficial, retenção por endpoints/relógios e calendário ativo, sem assumir correspondência entre IDs de snapshots. Ausência de match não prova ausência de serviço. Apenas pesquisa, nenhuma alteração de catálogo ou critério.

## Lote 13 — corroboração direta e limites Alemanha/Fluo

Run 48675150727 concluído, ZIPs verificados: Fluo 16469077404 SHA256 494f5278faaee5f345bc4bf562a0fba2fd0c9e33f238d3a610835268694973b9, DE regional 16469681027 SHA256 94cb9a80e47e3c1b2143945dc68fd14e7dc7b28913e02bc82bed4e8e135f2e11, DE long 16468168477 SHA256 0990ae20ca8486f095102d1f264ef75c5b44852cea958016868740cda64fa2c3. Fluo confirma TER 831780: trip SNCF:OCESN831780F13135804:2619928, REGEN_1011 exceção positiva 20261220, seq 7→15, 16:34–17:05, embarque/desembarque permitido, sem frequências. SNCF confirma mesmo número/relógios/data com seq 6→14, 002392 exceção positiva (ZIP lote 10). Mesmo operador/feed, não independência. Falta timestamp de coleta no artefato SNCF; reexecutar coleta com timestamp real antes da admissão direta conforme contrato (não inventar timestamp). Fluo também confirma tram D 23:02–23:26, CUS:GACEN_09→CUS:KEBAH_03, REGEN_998 exceção positiva; ausência de regras de transferência/pathways retidas entre estação e tram, por isso candidato multimodal apenas. DE regional RS4 trip f2g3, serviço 18s ativo 18–20/12, Kehl 523j 12:54→Strasbourg 8sir 13:04, tipo 2, pickup/dropoff vazios conforme GTFS default. DE long não reproduziu os três trechos ICE solicitados; Swiss contém ICE 279 somente a partir de Basel Bad Bf, ICE 100 termina Basel Bad Bf. Não inferir continuidade transfronteiriça por número comercial. Nenhuma promoção neste commit.

## Lote 14 — retorno obrigatório Obernai/Sélestat

SNCF repetido com timestamp real: run 48675658940, artifact 16468937908 SHA256 90e20c147f499e516eeaf40fe7b5b92cd110fcf61febfd67f7abc1c29b4fb32c. Mesmo digest pinado, TER 831780 16:34–17:05, seq 6→14, 002392 positivo. Fluo artifact 16469077404 confirma 31 min e serviço 831780, seq 7→15. Registro de retorno direto admitido pelo mesmo contrato de corroboração existente: duas capturas exatas adicionais (não generaliza DATA52 nem aceita IDs livres), mesmo feed de operador, sem independência. Testes de mutação e remoção da segunda fonte. Total 37 referências, CI pendente.

## Lote 15 — idas Kehl e limite alemão

Admitidas duas idas Kehl (362 min Lauterbrunnen, 407 min Wengen). RS4 f2g3, agency 4d, route ig tipo 2, service 18s ativo 18–20/12; stop 523j (parent 1clt) → 8sir (parent 83sy), 12:54–13:04, flags vazios permitidos pelo default GTFS. Artifact 16469681027. Strasbourg parent alemão 48.58534,7.734067 e SNCF 48.58511,7.733882 (~29m), estação central homônima, nenhuma proibição retida. Margem 33 min; OUIGO 7701 (não classificar INOUI), trip 004797 ativo por exceção positiva, seq 0→2 Strasbourg→Mulhouse 13:37–14:33, artifact 16468527565. Lyria 9213 15:05→15:26, IC61 977, R62 185, WAB 387 já revisados. Margens 33/32/32/35[/34]. 39 referências totais; 14/20 pares lote 3 admitidos. Restam 4 alemães ICE e 2 retornos Kehl multimodais. Pesquisa adicional: testar metade alemã em Basel com os relógios originais, sem assumir continuidade. Não usar tram como trem, nem promover ligação baseada só em número comercial.

## Lote 16 — verificação transfronteiriça final

DE long run 48676362838 artifact 16467979972 SHA256 1361dda356eabb73e457a86cfe68fa9de72d4f69a9e3c4de5b789d91caaca8db: o trip snsi, linha ICE 43, confirma os relógios Basel SBB→Offenburg em 20/12, mas não preserva o número comercial ICE 100; não afirmar continuidade. Nenhum dos dois pares ICE 279 foi reproduzido pelo arquivo reduzido. Deutsche Bahn Kursbuch 2027, quadro 702, edição de 21/11/2026, páginas impressas 5 (sentido Karlsruhe→Basel) e 10 (Basel→Karlsruhe), PDF https://assets.static-bahn.de/dam/jcr%3Abf83d354-74db-4131-b7fe-a775e7380bdf/KBS%20702_Karlsruhe-Basel.f6e129c6697d400e00237254c690fea4.pdf ; colunas ICE 279 destino Interlaken Ost e ICE 100 origem Interlaken Ost corroboram a hipótese de continuidade, mas não substituem a captura de calendário/estação/permissões exigida pelo registro. Não reproduzir tabelas proprietárias. Fonte DELFI integral via https://mobilitydatabase.org/feeds/gtfs/mdb-3215, snapshot 06/12/2026, licença CC BY 4.0, fonte utilizada pelo Transitous conforme https://transitous.org/sources/. Lote 3 IDs 3506040368 e 3506006951, sem confiar na identidade entre snapshots. Última pesquisa limitada ao arquivo versionado, tamanho máximo e endpoints/relógios; nenhum ingresso automático. Retornos multimodais Kehl ainda sem vínculo explícito de transferência ferroviária→tram. Não reduzir a margem nem tratar ausência de match como ausência de transporte.

## Lote 17 — DELFI integral: identidade confirmada, rede truncada

Run 48676863558, artifact 16468428896 SHA256 8e3929127f2f46877e4f602c4749d643f02386769714bcc45f5e3271cd7756e0. Archive SHA256 f277cab6db83ff8c44602e980a79de434faa459d9cecafafef70c2b9a18aeca1, 635549820 bytes, retrieved 2026-12-10T23:55:09.539241+00:00. Os dois IDs Transitous foram encontrados com trip_short_name 000279 e 000100, tipo 101 (high speed). Calendário 12352 positivo em 20/12, 11595 diário. Original DELFI 279 tem Karlsruhe e Offenburg e chega a Basel Bad Bf 13:36/13:39, termina Basel SBB 13:47. O Swiss 279 ativo tem a mesma parada de fronteira e segue a Interlaken Ost. O DELFI 100 começa em Interlaken Ost e termina Basel SBB 19:00; ainda falta a continuação alemã pelo número exato. Retenção anterior filtrava 101 nos routes; corrigida para buscar números 100/279 exatos, preservar todas as variantes ativas e extremos alemães em Basel, não apenas os IDs do roteador. Não promover um serviço cortado nem juntar como transferência de 0 min.

## Lote 18 — revisão DELFI final e encerramento do lote manual 3

Run 48677475947, artifact 16470636007 SHA256 1bf8edc0be3838aa37f138d2a56120b68e7512d51c9b293b9ed23e1b2bc7c427, mesmo snapshot DELFI SHA256 f277cab6db83ff8c44602e980a79de434faa459d9cecafafef70c2b9a18aeca1. Os quatro registros originais ativos têm tipo 101. ICE 279: 3506040368 e 3506006812, número 000279, block_id 221975, service 12352 por exceção positiva; terminal Basel SBB seq14 13:47 e início seq0 13:58, mesmo stop_id ch:1:sloid:10. ICE 100: 3506006951 e 3506048503, número 000100, bloco 220727, service 11595 diário; terminal Basel seq7 19:00 e início seq0 19:16. Sem frequências; embarque/desembarque permitidos; regras retidas de Basel são tipo 2/300s, sem proibição de permanência explícita. A continuidade é documental no mesmo feed, bloco, número, data e estação, não conexão de 11/16 min nem união de IDs entre snapshots. Referência semântica: https://gtfs.org/documentation/schedule/reference/ (block_id); não há garantia de permanência a bordo ou operação. Tipo 101 autorizado exclusivamente para os quatro IDs revisados, não globalmente. Atribuição: Data source DELFI e.V. (www.delfi.de), via www.opendata-oepnv.de, CC BY 4.0.

Com as pernas Swiss já validadas, admitem-se quatro novas referências: Offenburg→Wengen 310 min, Karlsruhe→Lauterbrunnen 295 min, Lauterbrunnen→Offenburg 265 min, Wengen→Offenburg 315 min. Margens reais 35/34, 35, 35 e 36/35 min respectivamente. 43 novas referências no total; 18/20 direções do lote 3 admitidas. As duas restantes (Wengen/Lauterbrunnen→Kehl) ficam documentadas, sem promoção: alternativas ônibus SNCF de Offenburg ou tram de Strasbourg, sem vínculo completo revisado de transferência multimodal. Não há prova de inexistência de serviço. As duas idas Kehl foram admitidas separadamente.

## Revisão de encerramento

O inventário das 34 bases e a comparação de 15 bases fixas são recalculados em baseline imutável e candidato, para os dois fixtures públicos. O artefato de auditoria contém before/after, metas, denominadores e fila residual; não equivale à cesta privada. As metas são objetivos de pesquisa, não licença para preencher lacunas. O lote manual 3 foi integralmente triado; pendências residuais de outros lotes e da auditoria permanecem na fila. Sem merge automático. CI integral e auditoria final devem ser verificadas antes de declarar pronto.
