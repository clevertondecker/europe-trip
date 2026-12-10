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
