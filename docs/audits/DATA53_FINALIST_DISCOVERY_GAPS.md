# DATA53 — Lacunas de descoberta das quatro bases (10/12/2026)

Base inicial 8ce36e4773f852b5bbaf4ef3d915fd57bc1e8b2c. Escopo das capturas do usuário: 16 destinos, Strasbourg/Mulhouse 15 utilizáveis; Colmar/Metz 13. O escopo completo não está disponível no repositório; as duas lacunas colapsadas permanecem não identificadas. Não presumir que o fixture público REC12 seja o plano privado. Ganho produtivo ainda não medido.

## Lote 1 — referências secundárias propostas

Quatro novas idas seguem o contrato existente REC06 secondary_rail_summary, como as referências REC12A de Lauterbrunnen. Não há confirmação operacional. Não transformar exemplos datados em horários garantidos, nem misturar capturas.

| Par | Mínimo / média (min) | Exemplo da mesma captura | Fonte |
|---|---:|---|---|
| Colmar → Wengen | 228 / 285 | 10/11, 10:23–14:11, 3 trocas | https://www.thetrainline.com/en/train-times/colmar-to-wengen L161–170,203–206 |
| Metz → Lauterbrunnen | 316 / 414 | 08/09, 11:10–16:26, 4 trocas | https://www.thetrainline.com/en/train-times/metz-to-lauterbrunnen L155–167,196–204 |
| Colmar → Brugge BE | 344 / 448 | 15/12, 13:06–18:50, 3 trocas | https://www.thetrainline.com/en/train-times/colmar-to-bruges-brugge L194–209,242–250 |
| Metz → Brugge BE | 268 / 349 | 08/09, 09:58–14:26, 2 trocas | https://www.thetrainline.com/en/train-times/metz-to-bruges-brugge L151–166,197–201 |

Todos os exemplos são de 2026 e de terça-feira; fontes secundárias não corroboram conexões individuais. Estações/corredores confirmados por https://www.jungfrau.ch/en-gb/arrival-at-station-car-parks/wengen-railway-station/, https://www.jungfrau.ch/en-gb/arrival-at-station-car-parks/lauterbrunnen-railway-station/ e https://www.belgiantrain.be/en/station-information/west-vlaanderen/brugge. Não usar essas páginas institucionais como confirmação dos tempos integrais. Brugge BE = bruges_be; não confundir com Bruges FR. Capturas diferentes informam 227 vs 228 min Colmar/Wengen; 268 vs 274 Metz/Brugge. Preservada a captura com linha datada correspondente. Não substituir referências existentes. Admissão proposta sujeita a validação e paridade CI.

## Kandersteg / Oeschinensee — contexto, não admissão

- Mulhouse → Kandersteg: resumo 150 min, média 226; tabela 03/11/2026 10:49–13:40, 171 min, 2 trocas, https://www.thetrainline.com/en/train-times/mulhouse-to-kandersteg L160–173,202–205. Não é o mínimo.
- Strasbourg → Kandersteg: resumo 205 min, média 291; tabela 20/10/2026 08:51–12:40, 229 min, 2 trocas, https://www.thetrainline.com/en/train-times/strasbourg-to-kandersteg L164–174,205–208. Índice mais recente informa 230 min; preservar distinção. Não é o mínimo.
- https://www.oeschinensee.ch/en/anreise/ e https://www.oeschinensee.ch/en/tarife-fahrplan/ são fontes oficiais de acesso/teleférico. Estação ferroviária não equivale à margem do lago; falta revisar o contrato de endpoint do destino oeschinen e os horários/última milha. Não contar esses pares como completos.

## Retornos — triagem, sem promoção

- Wengen → Colmar: 231 min mínimo comercial, média 284, https://www.thetrainline.com/en/train-times/wengen-to-colmar L150–159.
- Lauterbrunnen → Metz: opção comercial de 443 min via Interlaken Ost, Basel e Mulhouse, https://www.rome2rio.com/Train/Lauterbrunnen/Metz. Sem comprovação de conexões/mesma data.
- Brugge → Colmar: 329 min mínimo comercial, https://www.thetrainline.com/en/train-times/bruges-brugge-to-colmar L219–227.
- Brugge → Metz: 269 min mínimo comercial, média 394, https://www.thetrainline.com/train-times/bruges-brugge-to-metz L191–209.
- Kandersteg → Strasbourg: 231 min mínimo comercial, média 301, https://www.thetrainline.com/train-times/kandersteg-to-strasbourg L164–184. Kandersteg → Mulhouse permanece pendente de captura integral.
- Não preencher preço, último trem, retorno verificado ou validade 2027 por simetria.

## Próximo lote e aceite

Reusar coleta DATA37 / DATA52 e contrato de ida/retorno existente; consultar datas 19 e 20/12/2026 se feeds cobrirem o calendário. Retenção de horários, trip/stop IDs, calendários, permissões de embarque/desembarque e identidade de transferências. Não somar mínimos de segmentos, nem alegar inexistência por ausência de uma amostra. Para Brugge, revisar conexões entre redes e estações (inclusive deslocamento urbano quando houver). Para o lago, separar acesso de estação, teleférico e caminhada. Não mexer em orçamento, classificação, pesos ou plano.

A auditoria existente aceita o escopo privado explícito em arquivo local: `python -m tools.audit_rec13a_discovery --scope-json <arquivo.json>` (lista de destination_id e priority). Usar para descobrir as duas lacunas não exibidas e medir ganho real. A CI e o teste de projeção sintético não comprovam o escopo privado. Sem merge até revisão e CI.

## Lote 2 — reabertura das capturas e endpoint Kandersteg (10/12)

O lote 1 acima é histórico. As quatro propostas são substituídas somente dentro deste PR pelas capturas reabertas (15/12/2026), não por uma média de snapshots. O catálogo existente identifica oeschinen como "Oeschinensee / Kandersteg", precisão city_area, e a tela compara tempos ferroviários de ida. Admitir referência estritamente ferroviária até Kandersteg, não até o lago; nenhuma inferência sobre duração porta a porta. Acesso e tarifa da atração são componentes separados.

| Ida | Mínimo / média min | Data e exemplo | Trocas | Fonte / linhas |
|---|---:|---|---:|---|
| Colmar → Wengen | 227 / 266 | 15/12 15:24–19:11 (227) | 4 | https://www.thetrainline.com/en/train-times/colmar-to-wengen L154,191–203 |
| Metz → Lauterbrunnen | 310 / 401 | 15/12 12:10–17:26 (316) | 4 | https://www.thetrainline.com/en/train-times/metz-to-lauterbrunnen L137–155,204–216 |
| Colmar → Brugge | 344 / 465 | 15/12 13:06–18:50 (344) | 3 | https://www.thetrainline.com/en/train-times/colmar-to-bruges-brugge L193–212,242–250 |
| Metz → Brugge | 269 / 349 | 15/12 10:57–15:26 (269) | 2 | https://www.thetrainline.com/en/train-times/metz-to-bruges-brugge L193–196,240–243 |
| Mulhouse → Kandersteg | 150 / 226 | 03/11 10:49–13:40 (171) | 2 | https://www.thetrainline.com/fr/horaires-train/mulhouse-a-kandersteg L209–226,275–278 |
| Strasbourg → Kandersteg | 205 / 291 | 20/10 08:51–12:40 (229) | 2 | https://www.thetrainline.com/en/train-times/strasbourg-to-kandersteg L149–174,205–208 |

Todas as amostras são de terça-feira; não há captura integral oficial ou prova de operação. Mínimo da página não necessariamente corresponde ao exemplo. BLS https://www.bls.ch/en/fahren/fahrplan/bls-linien L29–34 confirma RE1 e RE11 via Spiez/Kandersteg. Acesso local https://www.oeschinensee.ch/en/anreise/ L121–136: caminhada 10–15 min até estação inferior; ônibus local jun–out; cerca de 30 min a pé da estação superior até lago; espera/subida não quantificadas nesta captura. https://www.oeschinensee.ch/en/tarife-fahrplan/ L121–133: histórico 2026 CHF 40 adulto ida/volta 15/06–21/09, CHF 36 22/09–09/11; casal CHF 80/72; tarifas e reservas verão 2027 previstas Q1 2027. O catálogo de atrações já contém CHF 36 outono; não duplicar nem substituir tarifa do roteiro por outra estação.

Retorno Kandersteg → Strasbourg: https://www.thetrainline.com/train-times/kandersteg-to-strasbourg L174–184,202–214: mínimo 231, média 301, exemplo 15/12 16:14–20:09 (235 min, 2 trocas). Kandersteg → Mulhouse: https://www.rome2rio.com/s/Kandersteg/Mulhouse L29–36,55–56,77–84: 224 min, corredor Spiez/Basel; FAQ finaliza incorretamente em Spiez, portanto somente contexto, não admissão. Nenhum retorno novo admitido: contrato explícito exige composição revisada ou serviço datado corroborado. Não relaxar. Sem preço ferroviário novo, sem operação 2027. Permanecem duas lacunas privadas não expandidas e amostras de fim de semana. Ganho potencial de 6/8 lacunas visíveis; precisa da projeção real. Nenhuma mudança de política, ranking, plano ou orçamento.

## Lote 3 — revalidação e integração (10/12/2026)

- As quatro amostras de 15/12 foram reproduzidas nas tabelas integrais: Colmar–Wengen 15:24–19:11, Metz–Lauterbrunnen 12:10–17:26, Colmar–Brugge 13:06–18:50 e Metz–Brugge 10:57–15:26. A tabela Strasbourg–Kandersteg agora mostra 09:51–13:41 (230 min, 2 trocas) em 15/12; não substituir automaticamente snapshot de outubro nem confundir amostra com mínimo. A URL francesa Mulhouse/Kandersteg também mudou de recorte.
- SNCB https://www.belgiantrain.be/nl/news/works-brugge-aalter-gent-dec-2026 documenta obras 5–6 e 12–13/12, desvios IC com +15–20 min. https://www.belgiantrain.be/nl/news/works-lt-brugge-gent prevê novas vias ao final de 2027 e renovação até 2029. Não inferir dias de interrupção no outono de 2027.
- SNCF https://www.sncf-connect.com/train/horaires/bruxelles/colmar e https://www.sncf-connect.com/train/horaires/bruxelles/metz são tabelas de 10/12, não 19/20. SNCB https://www.belgiantrain.be/en/travel-info/origin-destination/brussels-bruges confirma corredor, mas não os trens de conexão da mesma data. Sem nova composição admitida.
- Rome2Rio Lauterbrunnen–Metz informa média 431 min, menor 391 min e opção específica 443 min via Interlaken Ost/Basel/Mulhouse; snapshot antigo, sem correspondência de data com SNCF/Swiss. A opção de 443 não é mínimo. Rome2Rio Kandersteg–Mulhouse informa 224 min, sem validar a composição. Não preencher retornos por simetria.
- BLS https://www.bls.ch/en/fahren/fahrplan/bls-linien confirma corredor RE1 Bern–Spiez–Kandersteg. SBB confirma identidade Kandersteg (7475), Spiez (7483). Fontes oficiais de contexto, sem composição datada de fim de semana.
- Primeira CI (48634467398) falhou em três regressões de contagem: LOG01C1, LOG01C2 e fixture histórico DATA51C1. Corrigir contagens live com delta explícito de seis pares overnight; congelar DATA51 por exclusão dos seis pares exatos. Novo teste unittest verifica cada par na projeção real e imprime lacunas do catálogo público, não a seleção privada. Nenhuma afirmação de cobertura privada até conhecer os 16 IDs. CI ainda precisa de resultado e revisão.

### Coleta oficial dirigida (consultiva)
Novo workflow DATA53 reusa DATA37 e feeds hash-pinados DATA50B1/DATA52, 19–20/12, quatro pares suíços nos dois sentidos. Limite existente de duas transferências preservado; exportar pernas para revisão de trajetos mais longos. Identidade Wengen DIDOK 7372 e Bern 7000 são hipóteses vinculadas a nome exato e IDs originais; conferir na captura. Nenhuma promoção automática. O par Kandersteg no coletor é estação, não lago. Nenhum novo par admitido nesta etapa; validar artefatos antes de alterar catálogo. Workflow restrito à branch DATA53.

### Regressões adicionais constatadas no segundo run
CI 48635670691 (fcd8661): confirmou 287 referências ferroviárias recuperadas (281+6), benchmark e Visual QA aprovados. Dois testes UX ainda tratavam Oeschinensee como ausência de tempo. Preservar caso sintético sem tempo da UX505 por fixture explicitamente congelado, não remover teste; UX124B deve agora exibir 2 de 2 e 2h30 até Kandersteg, sem afirmar chegada ao lago. Nova CI necessária. Sem merge.

## Lote 4 — escopo privado identificado e coleta anterior revisada (10/12)

Capturas expandidas fornecidas pelo usuário identificam as duas lacunas restantes: Colmar → oeschinen e Metz → oeschinen. Assim, oito pares de ida explícitos (quatro bases), sem inferir os demais 16 destinos.
- Colmar: https://www.thetrainline.com/train-times/colmar-to-kandersteg L133–155,206–220, mínimo 197 min/média 239 min, terça 15/12/2026 15:24–18:41 (197 min), 2 trocas. Captura anterior do endereço en informa 173/253 min, não usada; não misturar versões.
- Metz: https://www.thetrainline.com/en/train-times/metz-to-kandersteg L133–155,202–216, mínimo 294 min/média 423 min, terça 20/10/2026 11:10–16:40 (330 min), 3 trocas. Índice mais recente informa média 416, não reproduzida na página aberta. Preservar captura coerente.
- Retorno Colmar: https://www.thetrainline.com/en/train-times/kandersteg-to-colmar L123–145,193–207 (captura antiga 15/09, 15:14–18:34, 200 min, 2 trocas; mínimo comercial 183 min; índice recente 196). Retorno Metz: https://www.rome2rio.com/s/Kandersteg/Metz L29–40,57–86, opção 401 min via Spiez/Basel/Mulhouse; FAQ aponta estações contraditórias. Contexto, não admissão.
- Coleta oficial run 48636967620 concluída. ZIP data53-returns artifact 16452076664 SHA256 04b5ae06567316d7281b4f7f16f86a39129942ec698d8c3ee5092a8ed82ca513 lido. Ambos feeds sample_read. Oito candidatos, nenhum promovido:
  - 19/12 Kandersteg 08:14 → Spiez 08:44, 09:23 → Basel 11:00, TER 96222 11:21 → Mulhouse 11:43 (209 min) / Strasbourg 12:39 (265 min).
  - 20/12 Kandersteg 09:14 → Spiez 09:44, 10:22 → Basel 12:00, TER 96224 12:21 → Mulhouse 12:43 (209 min) / Strasbourg 13:39 (265 min).
  - 19/12 Mulhouse 10:06 → Kandersteg 13:41 (215 min); Strasbourg 06:51 → Kandersteg 11:41 (290 min).
  - 20/12 Mulhouse 20:16 → Kandersteg 23:34 (198 min); Strasbourg 19:21 → Kandersteg 23:34 (253 min). Não são idas úteis para visita no mesmo dia.
  - Os demais pares não produziram candidatos no limite de duas trocas; isso não prova ausência de serviço. Retornos selecionados são matinais, não retorno pós-passeio. Revisar linhas originais de calendário, paradas e transferências antes da admissão.
- Nova coleta amplia somente os dois pares identificados nos dois sentidos (12 pares suíços direcionais); preserva limite de duas trocas. Brugge ainda exige fonte belga e composições documentadas.
- CI 48637125597 confirmou três shards, checks, benchmark e visual QA; único erro no teste DATA52 histórico porque Metz/Lauterbrunnen agora qualifica. Congelar a projeção DATA52 sem os oito pares DATA53. Atualizar contagens live esperadas para 289 (+8) e preservar invariantes. Cobertura das capturas pode chegar a 64/64, ainda não medida no escopo privado e sem garantia de retorno ou 2027.

## Lote 5 — revisão da coleta ampliada e retornos vespertinos

Run 48639006755 concluído com sucesso. Artefatos ZIP inspecionados e SHA256 verificados contra metadados:
- join 16452766445: aec8db53d2cf43c9530a2d1b47baf5ed6184417408a5277a01775476295de800
- SNCF 16452751180: bedc3d4e78370406c98fbfc2e1da0a109281fa44d5b1c8424c612827f9141a07
- Swiss 16452646953: 51ee42943f933824185c08edbd07bde08d7f537be1b5652b85656b1d5b920d1f

Dois dias sample_read. 373/319 segmentos SNCF e 845/793 Swiss. Join padrão: 12 candidatos (6 por dia), apenas Kandersteg ↔ Mulhouse/Colmar/Strasbourg. Sem promoção. O catálogo de 8 idas permanece inalterado. Replay local dos segmentos retidos, janela de início 15:00–21:00, até quatro trocas, ambas redes, margem 20–180 min, sem repetição de hubs/serviços, selecionou seis retornos por dia. Replay é triagem editorial, não novo motor produtivo; não implica mínimos gerais nem transferência protegida.

| Domingo 20/12/2026 | Saída–chegada | Min | Trocas | Serviços (números SNCF inferidos do trip_id) |
|---|---|---:|---:|---|
| Kandersteg → Mulhouse | 15:14–18:43 | 209 | 2 | 4274 / 978 / 96238 |
| Kandersteg → Colmar | 15:14–19:04 | 230 | 2 | 4274 / 978 / 96238 |
| Kandersteg → Strasbourg | 15:14–19:39 | 265 | 2 | 4274 / 978 / 96238 |
| Kandersteg → Metz | 17:14–23:01 | 347 | 3 | 4278 / 982 / 96242 / 9896 |
| Wengen → Colmar | 17:11–22:04 | 293 | 3 | 366 / 168 / 984 / 96250 |
| Lauterbrunnen → Metz | 16:31–23:01 | 390 | 4 | 162 / 4231 / 982 / 96242 / 9896 |

Sábado 19/12: mesmos totais para Kandersteg e Lauterbrunnen; Wengen 15:41–21:04 (323 min), quatro trocas. Não combinar sábado/domingo. Oeschinensee exige sair do lago antes do trem, incluindo caminhada/teleférico; sem compatibilidade com visita no mesmo dia demonstrada. SNCF https://www.sncf-connect.com/train/horaires/bale/colmar confirma padrão 96238, mas a página consultada tem outra data; https://www.sncf-connect.com/train/horaires/mulhouse/metz mostra 9896 21:12–23:02 em 11/12, um minuto diferente da amostra 20/12; não usar como confirmação exata. BLS https://www.bls.ch/de/unternehmen/medien/medienmitteilungen/2026/12-03-mm-fahrplanwechsel informa obras continuadas Spiez–Interlaken Ost em 2027. Não extrapolar datas. Retenção dos IDs exatos no módulo tools/data53_review_return_rows.py; próximas capturas retêm linhas originais dos serviços, paradas, calendários, exceções, frequências, permissões de embarque/desembarque e regras de transferência. O identificador TGV 9896 termina em 20270228: isso não é prova de data; verificar service_id/calendário efetivo para domingo. Sem novas admissões.

Brugge: https://transportdata.be/dataset/sncb-gfts-scheduled-timetable-and-real-time-data (metadados 07/12/2026) e https://www.belgiantrain.be/en/3rd-party-services/mobility-service-providers/public-data/ confirmam fonte GTFS nacional. https://mobilitydatabase.org/feeds/gtfs/mdb-3677 indexa versão 04/12/2026 com cobertura até 30/09/2027; não é prova de disponibilidade do arquivo, serviço completo ou validade da viagem. SNCB https://www.belgiantrain.be/en/support/faq/faq-developers/faq-developers-data esclarece que feed cobre trens SNCB, não todos internacionais. SNCF Bruxelles–Metz/Colmar consultadas em 10/12, não no domingo; nenhum retorno belga admitido. Ainda necessário obter arquivo belga verificável ou composição integral datada. Não incluir preço nem garantia de retorno.

## Lote 6 — seis retornos suíços propostos para admissão documental

CI 48639816287 (b9ee92b): checks, quatro shards e validate aprovados; Visual QA 48639816333 e benchmark 48639816474 aprovados. Oito novas idas validadas, cobertura dos 16 destinos privados inferida das capturas (não reconstruir o escopo completo sem os IDs).

Coleta 48639797464 bem-sucedida. ZIPs efetivamente baixados e SHA256 reproduzidos: Swiss 16451993351 cc436c2f6d33284996e6ca5ecb5ce215adeddeb2261c66ec6fa6cebf07467ae2; SNCF 16452851768 fc46103a06a4b55ed085bfdf537ed6aec802dc332b1ba87b88b767c4dfa4a9ce. Swiss: 9 trips, 18 stop_times, 6 routes, 8 calendar, zero exceptions/frequencies, 5437 transfer_rules. SNCF: 4 trips, 10 stop_times, 2 routes, 3 positivas calendar_dates em 20/12, zero calendar/frequencies/transfer_rules. Todos os serviços ativos no domingo e extremos com pickup/dropoff permitido na direção usada. Todos os intervalos >=20 min. Regras Swiss por hub: Spiez máximo 240 s, Basel 360 s, Interlaken Ost 300 s; nenhuma proibição tipo 3 retida. Ligações exatas Interlaken Ost 300 s, Spiez RE9→IC6 240 s. Não afirmar regra de conexão comercial entre redes. TER/TGV Mulhouse compartilham StopArea:OCE87182063. WAB 366 é tipo 116 (cremalheira) explicitamente descrito pelo perfil GTFS suíço https://opentransportdata.swiss/en/cookbook/timetable-cookbook/gtfs/ e pelo destino oficial https://wengen.swiss/en/service/latest-news/timetable.html; somente a identidade exata desse serviço pode usar tipo 116 neste validador. TGV 9896 calendário 011477 tem exceção positiva em 20/12 mesmo com sufixo de trip_id 20270228. Não há inversão de idas, nem duplicação de catálogo.

Seis linhas REC06 e registry DATA53 revisado propostos, reutilizando validação DATA52 com dados isolados. Datas, minutos e baldeações conforme tabela do lote 5. Sem confirmação operacional, preço, 2027, proteção comercial, duração lago ou último retorno. Os seis retornos não alteram as oito idas; históricos DATA51/DATA52 congelados por pares exatos. Testes de rejeição e composição adicionados, nova CI pendente.

Brugge permanece com duas lacunas de retorno. Portal nacional https://transportdata.be/dataset/sncb-gfts-scheduled-timetable-and-real-time-data e página oficial https://www.belgiantrain.be/en/3rd-party-services/mobility-service-providers/public-data/ encaminham para data.belgianmobility.io; metadados indicam licença a solicitar, sem arquivo versionado validado no momento. Não simular autenticação nem promover conexões com datas distintas.

### Brugge — nova estratégia de coleta
Mobility Database https://mobilitydatabase.org/feeds/gtfs/mdb-3677 lista arquivo datado 10/12/2026, cobertura declarada 07/12/2026–30/09/2027, origem oficial SNCB. URL exata publicada https://files.mobilitydatabase.org/mdb-3677/mdb-3677-202612100137/mdb-3677-202612100137.zip. Download direto não disponível neste ambiente; workflow consultivo separado tenta a cópia versionada, registrando SHA256 e URL final. O hash do SNCF continua pinado. Escopo de segmentos apenas para rotas de retorno Brugge→Colmar/Metz via Gent, Bruxelles-Midi, Luxembourg, Strasbourg e estações francesas relevantes, 19/20 de dezembro, partidas após 12h. Nomes exatos são candidatos de identidade, não vínculos revisados; Paris Nord/Est e Lille Europe/Flandres jamais unidos automaticamente. Coletor DATA37 reaproveitado, sem promoção, sem alteração de catálogo e sem credenciais. Revisar artefatos antes de qualquer composição.

## Lote 7 — revisão dos primeiros artefatos belgas

CI 48642630098, benchmark 48642630206, Visual QA 48642630097 e coleta 48642613860 aprovados no HEAD 8610359. Seis retornos suíços documentalmente admitidos e validados. Não confundir com retorno operacional confirmado.

Artefatos baixados e SHA256 conferidos: SNCB 16453188876 d4cf63e41288f603acee0f11bf529398ec18ec9a804546a5518535eabe307664; SNCF 16452339877 b680dc086c7d340b84e861b5f0e5e790c742830f6d17be89e57b18d6376b1dfe. O arquivo belga subjacente tem SHA256 f92baf77c73552fa4d6b78a3dc1e264f29f6aa47f3ea548212fe97adfb3f9ab1, agora pinado. Sábado 72 SNCB + 119 SNCF; domingo 72 SNCB + 114 SNCF = 377 segmentos. Replay de partidas Brugge após 14h, até quatro trocas, margem 60 min SNCB→SNCF em Bruxelles-Midi e 20 min demais, espera máxima 180 min, sem repetição de hub/trip e exigindo ambas redes: zero candidatos integrais nos dois dias. Não é prova de inexistência de transporte.

No domingo, o único TGV direto Bruxelles-Midi→Strasbourg retido na janela original parte 13:17, chega 17:37; o IC 2811 parte Brugge 12:11 e chega 13:08 (9 min, rejeitado). Sábado não houve esse segmento na janela 12–24h. SNCF https://www.ter.sncf.com/hauts-de-france/se-deplacer/prochains-departs/bruxelles-midi-brussel-zuid-88140010 e https://www.sncf-connect.com/train/horaires/bruxelles/strasbourg corroboram padrão do serviço 9874 em outras datas, não o calendário amostrado. SNCB https://www.belgiantrain.be/fr/station-information/oost-vlaanderen/gent-sint-pieters?journey=0 confirma nome Gand-Saint-Pierre. No primeiro artefato SNCB os únicos hubs mapeados foram arlon, bruges_be, brussels_midi e namur; Gent/Luxembourg não mapeados. Não assumir ausência de serviço.

Segunda coleta amplia a janela para 06–24h e aliases exatos franceses, adiciona feed luxemburguês já pinado DATA50A (sem novo provedor), mantém Paris Nord/Est e Lille Europe/Flandres separados. Retém linhas originais de calendário, estações, trip, route, stop_times, frequências e regras de transferência para revisão. Partidas antes da tarde devem ser rotuladas explicitamente como retorno matinal/antecipado, não pós-passeio. Nenhuma nova admissão nem mudança na classificação. Se fonte luxemburguesa não cobrir a data, registrar indisponibilidade e não interpolar.

## Lote 8 — fechamento documental das duas lacunas de Brugge

CI 48646976115, benchmark 48646976196, Visual QA 48646976166 e coleta 48646968276 aprovados (HEAD 7177f8a). Artefatos ZIP baixados e SHA256 conferidos: SNCB 16455647646 ff8a369a819b8b7f5312e5d98d3dd483f38e30f894205f283d5c4364a3b50d39; SNCF 16455737633 629577da978ff1837d7a0c0b21727ee5f35d84310c2ff39011c8a0318776efea; Luxembourg 16456224200 a65562b317f9e183dfba0be88b9949fd9d6c5e68abf8021685ac8c5911cc1928. Arquivos GTFS subjacentes preservam os hashes pinados. Total de segmentos: sábado 326 SNCB + 196 SNCF; domingo 327 SNCB + 168 SNCF = 1017. Feed Luxembourg: zero segmentos no escopo e mapeamento insuficiente; não implica ausência de trens. Corredor via Luxembourg encontrado em SNCB/SNCF.

Replay consultivo dos segmentos: até 4 trocas, 20–180 min, 60 min na transição SNCB→SNCF em Bruxelles-Midi, sem repetição de hubs/trips, exigindo ambas redes. Excluída Bruges francesa (SNCF 87581736), sem unir Paris Nord/Est ou Lille Europe/Flandres. Nenhuma cadeia a Colmar com partida >=14h nos dois dias neste escopo; não é prova de inexistência de alternativa. Sábado candidato 12:59–19:53 (414 min) não admitido: domingo selecionado para coerência com DATA53. Metz domingo tem opção alternativa 16:11–22:28 (377 min); escolhida amostra 15:11–20:55 (344 min), duas trocas, partida vespertina.

| Domingo 20/12/2026 | Cadeia | Esperas | Total |
|---|---|---|---:|
| Brugge→Colmar | IC2810 11:11–12:08; TGV9874 13:17–17:37; TER96281 18:21–18:51 | 69 / 44 min | 460 min |
| Brugge→Metz | IC2814 15:11–16:08; IC2116 16:32–19:49; TGV2892 20:11–20:55 | 24 / 22 min | 344 min |

Seis trips originais e 12 extremos reproduzidos. Calendário SNCB 20261207–20270930 com sete flags zero e exceção positiva 20261220 nos três service IDs; SNCF três exceções positivas na mesma data sem calendário-base. Nenhum template de frequência; extremos pickup/dropoff 0 na direção necessária; route_type 2. Identidades: Brugge 8891009 (BE); Bruxelles-Midi SNCB 8814001 ↔ SNCF 88140010, mesma estação e coordenadas compatíveis; Luxembourg SNCB 8200100 ↔ SNCF 82001000, mesma estação e coordenadas compatíveis (não Gare Centrale routière). Strasbourg TGV/TER compartilham StopArea:OCE87212027. Contexto oficial https://www.b-europe.com/EN/Stations/Brussels-Midi e https://www.sncf-connect.com/train/horaires/luxembourg/metz; não usar páginas de outra data como confirmação dos horários. SNCB regras de 300 s são genéricas em stops raiz; não rotular como mínimos oficiais das plataformas efetivas. Sem proibição retida nos hubs; margens editoriais acima. Fonte espelhada Mobility Database é derivada do produtor SNCB, não evidência independente.

Duas composições adicionadas ao registry exato DATA53 e REC06, com artefatos distintos da rodada suíça, sem relaxar validador. Colmar é retorno matinal antecipado, não pós-passeio. Ambas sem retorno verificado operacional, preço, proteção de conexão, mínimo geral ou validade 2027. Oito idas e oito retornos documentais no escopo original; novos testes e CI pendentes. Não alterar pesos, critérios, orçamento ou horário do roteiro. Sem merge nesta etapa.

## Lote 9 — review final: apresentação e conservação
Revisão do HEAD 3d954d2: 19 arquivos, 16 registros adicionais; os artefatos Swiss/SNCF e SNCB/SNCF originais foram reabertos, hashes de ZIP e arquivo de origem conferidos. Seis serviços belgas/franceses revisados novamente por trip_id, calendário/exceção de domingo, stop_sequence, horários e permissões. Não há divergência nos horários retidos. CI final desse HEAD ainda pendente no início do review.
P2: a matriz prática mostrava a amostra 7h40 de Brugge→Colmar sem indicar a partida matinal; a ressalva estava apenas em notas. P2: o acesso a Oeschinensee não era visível na matriz e a apresentação detalhada expunha pernas multimodais, mas não as composições ferroviárias DATA53. Acrescentar ressalvas curtas visíveis e composição ferroviária apenas quando a observação exata selecionada corresponde ao registro validado, com fontes e intervalos. Não alterar esforço, cobertura, classificação, orçamento, soma nem roteiro. Novos testes verificam amostra matinal, endpoint Kandersteg, fontes e não confirmação operacional. Validação integral da nova revisão necessária; sem merge.
