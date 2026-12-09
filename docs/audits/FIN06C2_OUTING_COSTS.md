# FIN06C2 — Fundamentação dos custos dos passeios

Status: **draft, auditoria e primeira rodada integrada; não concluído/não mergear**. Base 7b67ffa, FIN06C1/C3 incorporados. Nenhum roteiro privado consultado. A cesta pública REC12 é a referência de pesquisa: Interlaken, Obernai, Strasbourg, Amsterdam, Basel, Belfort, Colmar, Freiburg, Haut-Koenigsbourg, Lauterbrunnen, Paris, Riquewihr, Vianden. A seleção real segue o TripPlan e não é substituída pela cesta pública.

## Reaproveitamento e limite de esforço
- FIN06A/FIN04A: package_cost e route_budget_projection, soma por destino e ledger com arredondamento acumulado. Não somar provisão de passeios à mesma despesa.
- FIN06B/B1: adoção de uma referência por direção, escopo base/visitas/datas/grupos, arquivo validado. Não alterar contrato persistido. Uma tarifa parcial escolhida substitui a antiga ilustração e mantém a outra direção pendente.
- LOG01D: referências indicativas por sentido, precedência calendário, restrições de descontos; 12 produtos regionais, cinco retornos de Paris, não cotação. DATA26B1: 45 registros, 24 observações de calendário, 41 lacunas no universo histórico, 5 retornos, sem reescrever denominador 60. DATA26B cotações completas continuam separadas.
- DATA51C3: 34 x 13, logística e elegibilidade já avaliadas; não repetir durações. REC12C grupos hipotéticos sem economia presumida.
- REC08/DATA47E/UX136: mesma projeção interurbana, seleção e comparação de escopo comum, rubricas separadas. Não novo ranking.
- FIN06C1 rotina/alimentação/moradia e FIN06C3 aéreo/Itália: não somar novamente. Catálogo atrações 18 destinos centrais mais suplementares; ingressos Riquewihr, Haut-Koenigsbourg, Vianden, Trümmelbach e outros preservados.
- Limite inicial: 4 bases, 13 destinos públicos; priorizar Paris, Strasbourg, Colmar, Basel, Obernai e retornos faltantes. Até 24 consultas direcionais com calendário útil e até 12 fontes adicionais de última milha, passe, ingresso ou pernoite, sem varredura 34 bases. Reavaliar materialidade antes de nova rodada; não completar artificialmente matriz.

## Primeira rodada, 08/12/2026
19 observações direcionais adicionais no catálogo DATA26B1 (sem mudar escopo histórico). Valores em EUR, por pessoa, ida simples segunda classe, desde, marca de calendário. Preços lidos nas células abaixo, não pesquisa de dois lugares. Captura exata não arquivada; consulta absoluta. Calendários dinâmicos, sem garantia de horários, conexão, bagagem ou condições 2027. Não combinar como serviço confirmado.

| Origem → destino | Data da célula | EUR/pessoa | Marca | Fonte |
|---|---|---:|---|---|
| colmar → paris | 12/12/2026 | 76 | Fluo | [SNCF](https://www.sncf-connect.com/fr-ch/train/trajet/colmar/paris) |
| paris → colmar | 13/12/2026 | 76 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/paris/colmar) |
| colmar → metz | 20/12/2026 | 44 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/colmar/metz) |
| colmar → strasbourg | 12/12/2026 | 6 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/colmar/strasbourg) |
| colmar → mulhouse | 13/12/2026 | 10 | OUIGO | [SNCF](https://www.sncf-connect.com/train/trajet/colmar/mulhouse) |
| basel → mulhouse | 13/12/2026 | 4 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/bale/mulhouse) |
| colmar → basel | 12/12/2026 | 18 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/colmar/bale) |
| basel → colmar | 13/12/2026 | 18 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/bale/colmar) |
| basel → strasbourg | 13/12/2026 | 27 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/bale/strasbourg) |
| strasbourg → mulhouse | 13/12/2026 | 16 | TGV INOUI | [SNCF](https://www.sncf-connect.com/train/trajet/strasbourg/mulhouse) |
| mulhouse → strasbourg | 12/12/2026 | 11 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/mulhouse/strasbourg) |
| strasbourg → metz | 13/12/2026 | 8 | OUIGO | [SNCF](https://www.sncf-connect.com/train/trajet/strasbourg/metz) |
| metz → strasbourg | 12/12/2026 | 16 | OUIGO | [SNCF](https://www.sncf-connect.com/train/trajet/metz/strasbourg) |
| strasbourg → obernai | 12/12/2026 | 4 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/strasbourg/obernai) |
| obernai → strasbourg | 13/12/2026 | 4 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/obernai/strasbourg) |
| strasbourg → basel | 12/12/2026 | 28 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/strasbourg/bale) |
| metz → colmar | 19/12/2026 | 29 | TGV INOUI | [SNCF](https://www.sncf-connect.com/train/trajet/metz/colmar) |
| strasbourg → colmar | 12/12/2026 | 11 | TGV INOUI | [SNCF](https://www.sncf-connect.com/train/trajet/strasbourg/colmar) |
| mulhouse → colmar | 12/12/2026 | 6 | Fluo | [SNCF](https://www.sncf-connect.com/train/trajet/mulhouse/colmar) |

### Referências complementares
- [CTS 24h TRIO](https://www.cts-strasbourg.eu/fr/acheter/nos-titres/titres-occasionnels/24h-trio/): €10,20 para 1–3 pessoas (não dobrar), €0,20 suporte inicial, 24h; TER apenas canal Départ Immédiat. Alternativa ao passe já coberto.
- [TNW](https://www.tnw.ch/en/tickets-preise/billette/tageskarte/die-neue-zonen-tageskarte-gueltig-ab-13-dezember-2026): CHF9,90/adulto/dia uma zona a partir de 13/12/2026, casal CHF19,80; antiga Basel CHF10,70 é substituída, perímetro não equivalente. BaselCard e Half Fare não presumidos.
- [L500](https://www.haut-koenigsbourg.fr/infos-pratiques/la-navette-du-haut-koenigsbourg-l500/): €3/adulto/trecho, casal €6 por trecho; dinheiro, sazonal até 03/01/2027. Apresentar bilhete permite ingresso €6 em vez de €12; não somar entrada integral e reduzida, nem duplicar navette se já coberta.
- [Bernerhof Interlaken](https://bernerhof-interlaken.ch/en/standard-twin-double-rooms/): quarto twin CHF240–310 maio/setembro, CHF180–240 outubro, CHF160–200 novembro até 23/12. Café/serviço/taxas/IVA anunciados incluídos, feriados/eventos excluídos, ano de vigência não expresso. Alternativas por noite; não pressupor pernoite obrigatório nem somar períodos. Não duplicar hospedagem da base.
- 72 registros suplementares antigos permanecem intocados (2 zeros de transporte doméstico Luxemburgo). Novas unidades no mesmo catálogo, não somadas por padrão. Nenhuma alteração de ingresso canônico nesta primeira rodada; revisar experiências selecionáveis em próxima rodada.

## Cobertura e comparação
Inventário: 19 novas observações em 19 pares dirigidos (inclui reconferências de pares já pesquisados), 6 referências complementares (3 alternativas sazonais do mesmo quarto). Não confundir quantidade com pares líquidos ou cobertura integral. Teste reproduzível executa REC08/LOG01D com e sem a seção adicional, nas 4 x 13 relações, registra cobertura bilateral e escopo comum. Resultado exato de baseline e pós coleta aguardando CI; não publicar contagem inventada. Preços independentes de amostra Mulhouse→Strasbourg €11 e retorno €16 por pessoa (casal €54, não ida dobrada); Colmar→Basel €18 e retorno €18 (casal €72); Strasbourg→Obernai €4 e retorno €4 (casal €16). São exemplos de preços datados, não custo integral ou comparabilidade de horários.
Comparação compartilhada usa interseção de destinos com referências bilaterais/locais em todas as bases, sem ranking; pares já existentes preservados. O escopo completo não tem cotação; omissões podem alterar conclusão. Para adoção, usar seleção por sentido FIN06B existente; sem seleção, orçamento oficial preservado. As unidades de urbano/última milha/hotel são alternativas não adotadas, consultáveis por destino, podem orientar faixa manual adicional FIN04A; não alimentam automaticamente subtotal.
## Pendências
Ampliar coleta focada apenas nas lacunas materiais de REC12 (Interlaken/Lauterbrunnen, Amsterdam, Belfort/Freiburg, Riquewihr/Vianden e retornos faltantes), revisar passes e preços de ingressos sem duplicação. Quantificar antes/depois real e comparação econômica, incluindo cobertura de condições e necessidades de pernoite. Composição completa, revisão da UI de comparação, regressões adoção/arquivo, AppTest e QA01 ainda a executar. Sem alteração persistida: se for necessário adoção por destino de urbano/hotel, propor extensão mínima e pedir aprovação antes. Sem acesso local ao checkout nesta rodada; CI a verificar. FIN06D somente após completar integração e validar usabilidade.


## Rodada 2 — medição específica de calendários e composição complementar

Leitura direta dos registros versionados, filtrando somente observações de calendário
direcionais qualificadas (sem legados), 13 destinos públicos REC12 por base, 52
relações, duas locais. Não é cobertura de cotação completa nem resultado do motor
com legados; o teste de projeção de produção registra esta segunda métrica.

| Base | Bilaterais antes | Bilaterais depois | Um sentido antes/depois | Sem preço antes/depois | Local |
|---|---:|---:|---:|---:|---:|
| Metz | 1 | 3 | 1/0 | 11/10 | 0 |
| Mulhouse | 1 | 4 | 2/0 | 10/9 | 0 |
| Strasbourg | 1 | 4 | 2/0 | 9/8 | 1 |
| Colmar | 0 | 3 | 1/0 | 11/9 | 1 |

3/50 → 14/50 bilaterais; escopo comum às quatro bases: 0 → 3 destinos.
Escopo comum ilustrativo Strasbourg, Colmar e Paris (EUR por casal, ida e retorno
observados independentemente, zero local apenas interurbano):

| Base | Strasbourg | Colmar | Paris | Parcial comum |
|---|---:|---:|---:|---:|
| Metz | 48 | 146 | 130–138 | 324–332 |
| Mulhouse | 54 | 32 | 206 | 292 |
| Strasbourg | 0 | 24–34 | 152 | 176–186 |
| Colmar | 24–34 | 0 | 304 | 328–338 |

Não há equivalência de datas, disponibilidade, condições ou cotação de 2027;
10 destinos omitidos, além de atrações, última milha e pernoites. Não é ranking.
A diferença de referência Strasbourg versus Metz é €138–156 neste recorte,
não economia do roteiro inteiro.

Preparação complementar: uma alternativa por destino/categoria e quantidade explícita,
transferência confirmada para a faixa FIN04A existente; sem adoção persistida.
Ajuste histórico FIN06B preservado; retorno de Colmar agora possui observação real,
teste sintético ainda verifica desaparecimento de uma fonte alternativa. Benchmark
compara versões com inputs idênticos e também mede candidato com catálogo real;
sem remover gate de paridade nem de desempenho.


### Complemento de pesquisa

- [Mulhouse → Belfort](https://www.sncf-connect.com/train/trajet/mulhouse/belfort),
  12/12/2026, Fluo, desde €6/adulto; [Belfort → Mulhouse](https://www.sncf-connect.com/train/trajet/belfort/mulhouse),
  13/12/2026, Fluo, desde €6/adulto. Consultados em 08/12/2026, duas observações independentes;
  €24 para o casal nos dois sentidos como referência, não uma cotação.
- Total desta rodada: 21 referências direcionais; 15/50 relações bilaterais de calendário,
  Mulhouse 5/13 com ambos os sentidos e 8 sem preço. Escopo comum entre as quatro
  bases e respectivos parciais permanecem os mesmos da tabela anterior.
- [Seat61 — guia de trens suíços](https://www.seat61.com/train-travel-in-switzerland.htm)
  e [guia Jungfrau](https://www.seat61.com/jungfrau), consultados em 08/12/2026:
  considerar reservas de serviços panorâmicos, preço cheio versus Half Fare e
  cobertura parcial de trens de montanha. Usados como checklist de lacunas, não
  como autoridade tarifária; não somar desconto ou reserva sem verificar operador.
- [Jungfrau — Harder Kulm](https://www.jungfrau.ch/en-gb/harder-kulm/) consultado:
  oferta de fim de temporada não equivale à tarifa normal para dois adultos em setembro de 2027.
  Não admitida como preço de referência de ingresso nesta rodada.
- [Cars Fluo](https://www.fluo.grandest.fr/cars-fluo/): preço regional publicado,
  mas não associar genericamente a qualquer linha específica sem conferir cobertura.
- O escopo da faixa complementar passa a incluir fontes e situação de agrupamento,
  impedindo reutilização silenciosa se as referências relevantes mudarem.

**Fechamento ainda pendente:** cotação bilateral dos destinos suíços mais caros,
qualificação de novas atrações com vínculo à seleção real, teste AppTest da
transferência complementar, resultados CI/benchmark do HEAD final e inspeção
visual dos novos controles. FIN06D não deve ser aberto para ocultar essas lacunas.


## Rodada 3 — produtos regionais e acesso complementar (08/12/2026)

- **DuAL RVF**: [condições oficiais em francês](https://www.rvf.de/fr/fahrkarten/einzel-und-tageskarten/dual-fahrkarte), DuAL 1 €14,80/pessoa, DuAL 2 €28,10 para dois adultos e até duas crianças; combi €35,10 para o mesmo grupo com urbano de Mulhouse. Canal alemão DB, validade até 03h após validação, rede RVF + linha Neuenburg–Mulhouse. A formulação TER anterior exige crianças; manter registros separados e divergência explícita. Não assumir que a compra no canal francês funciona para dois adultos. Duas alternativas novas no catálogo regional existente, candidatas para o corredor Mulhouse/Freiburg. Não somar aos bilhetes direcionais.
- **Riquewihr**: [rede Haut-Rhin Fluo](https://www.fluo.grandest.fr/tarifs/?_sft_frequences=occasionnel&_sft_profils=grand-public&_sft_reseaux=68-haut-rhin) confirma €4/adulto por bilhete válido 4h, não por perna. [Turismo Colmar](https://www.tourisme-colmar.com/en/practical/travel-and-mobility/public-transport) identifica linha regional Colmar–Riquewihr–Ribeauvillé; [renumeração Fluo](https://www.fluo.grandest.fr/nouveaux-numeros/) em setembro 2026. [Relato de viajante](https://www.reddit.com/r/alsace/comments/1xxg8if/any_tips_to_buy_shuttle_tickets/) alerta para alteração dos números; [guia regional](https://alsace-tours.com/villages/riquewihr/) alerta para poucos horários aos domingos. Confirmar horários já pesquisados no contrato logístico, não repetir coleta de duração. €8/casal para uma janela ou €16 para duas escolhidas; integração TER elegível e Alsa+ podem evitar compra. Preço disponível na composição complementar FIN04A, apenas por escolha.
- **Alsa+**: mesma fonte Fluo confirma €45 Alsácia, €28 departamento, €7,20 zona urbana para 2–5 pessoas, somente um sábado/domingo/feriado. Reaproveitados registros existentes; sem somar a bilhetes independentes.
- **Suíça**: [SBB Saver Day Pass](https://www.sbb.ch/en/offers/saver-day-pass?lang=en) reconfirma desde CHF52/adulto sem Half Fare, CHF104/casal/dia, área GA, até 05h do dia seguinte, compra 1 dia a 6 meses e contingentes. Não é passe a CHF29 sem cartão, não inclui automaticamente atrações/montanha nem o trecho francês; não é tarifa bilateral completa. Dois dias para dois seriam CHF208 ao preço inicial, apenas hipótese se houver disponibilidade. Setembro 2027 ainda fora da janela comercial. SNCF não exibiu calendários monetários úteis nas consultas Mulhouse/Strasbourg ↔ Freiburg; não inferir falta de transporte. Interlaken/Lauterbrunnen: pesquisa SNCF não encontrou preço integral por direção, manter lacuna. [Jungfrau](https://www.jungfrau.ch/en-gb/prices-and-tickets/) anuncia Harder Kulm desde CHF22, mas não comprova ida/volta adulta sem desconto na janela desejada. Não promover preço ao ingresso canônico; reservar à futura cotação. Reserva Jungfraujoch CHF10/pessoa publicada para temporada 2026, não adicionar atração não escolhida nem inferir obrigação de 2027.
- Cobertura de calendários direcionais mantém 15/50. Sete referências complementares e 14 produtos regionais (duas alternativas RVF). Não confundir ganho de opções de passes com cobertura completa de ida/retorno.
- AppTest adicional verifica transferência para faixa existente só após confirmação explícita e quantidade de bilhetes; testes de unidade, alternativas e condições atualizados. Nenhuma mudança persistida.
- HEAD 1269f48: benchmark UX135C e Visual QA aprovados; CI integral ainda em execução na consulta. Validação do novo HEAD pendente. 

CI 1269f48: shards 0, 1, 3 e checks aprovados; shard 2 teve um erro em 634 testes, StopIteration no teste de capturas distintas, pois o catálogo atualizado em 08/12 contém observações históricas anteriores ao novo checked_at. Corrigido o critério do fixture para comparar data da viagem com a data da própria pesquisa, mantendo a validação de capturas distintas e preços divergentes. Benchmark e QA01 aprovados nesse HEAD; nova CI pendente.


## Rodada 4 — Amsterdam, atrações e visibilidade dos componentes (08/12/2026)

- [SNCF Strasbourg → Amsterdam](https://www.sncf-connect.com/train/trajet/strasbourg/amsterdam), calendário 12/12/2026 €69/adulto e 13/12 €57/adulto, marca de calendário Fluo, TTC, desde, segunda classe, sujeitos a disponibilidade e condições. Casal €138 ou €114 de ida, alternativas de datas, não somar. Marca não comprova todos os segmentos. [Retorno](https://www.sncf-connect.com/train/trajet/amsterdam/strasbourg) não exibiu calendário monetário reproduzível; não duplicar ida. Consultadas também as seis páginas dos outros três pares (Metz, Mulhouse, Colmar, em ambos os sentidos), sem preço integral verificável. [Eurostar](https://www.eurostar.com/rw-en/travel-info/travel-planning/eurostar-fares-and-fees) Paris–Amsterdam desde €35 por pessoa/sentido em Standard; [NS International](https://www.nsinternational.com/en/train/amsterdam-paris) anuncia independentemente Amsterdam–Paris desde €35. São referências de corredor, não substituem o bilhete desde a base; não multiplicar para um preço completo ou somar a uma visita a Paris. Venda média 7 meses [NS](https://www.nsinternational.com/en/trains/eurostar-belgium-france).
- [GVB preço](https://gvb.nl/en/prices) €10 por adulto, [validade](https://gvb.nl/en/travel-products/hour-and-day-tickets/gvb-day-ticket) 24h. Unidade para o casal €20, elegibilidade GVB, sem NS/outros operadores. Na rodada inicial, considerada para preparação complementar; no HEAD final, referência somente comparativa (ver correção de contratos abaixo), sem soma automática. A prefeitura de [Amsterdam](https://www.amsterdam.nl/en/municipal-taxes/tourist-tax/) publica taxa turística de 12,5% sobre diária sem IVA; confirmar composição e incidência 2027 antes de somar. Sem diária comparável comprovada, taxa em valor absoluto continua desconhecida; não usar imposto de cruzeiros de €15 para viajantes ferroviários. Nenhum pernoite presumido.
- [Basler Münster turismo oficial](https://www.basel.com/en/attractions/basler-muenster-bc9d869a33): entrada geral gratuita. [Operador](https://www.baslermuenster.ch/infos-kontakt/besuche-und-fuehrungen/turmbesteigung): torre CHF6/pessoa, grupo mínimo dois. Entrada regular gratuita **documentada**; no HEAD final, evidência complementar, sem alteração do catálogo canônico (ver correção de contratos abaixo). Não confundir com ausência de preço. Somente na seleção da catedral. Torre opcional não integra a visita regular. [Freiburg turismo](https://visit.freiburg.de/freiburger-muenster): torre €5/adulto e coro/capelas €2/adulto, atividades diferentes; não promover preço da torre à visita genérica existente. [Strasbourg cidade](https://www.strasbourg.eu/lieu/-/entity/sig/956_CUL_107/grande-ecluse-de-fortification-barrage-vauban): Barrage Vauban aberto ao público, tarifa explícita não encontrada, preservar pendência. Harder Kulm: [operador](https://www.jungfrau.ch/en-gb/harder-kulm/) preço desde CHF19 nesta consulta, oferta de fim de temporada combina transporte e voucher; preço cheio comparável e sem desconto não reproduzido. Não adotar automaticamente.
- 23 novas observações direcionais, 8 complementares, 14 produtos regionais. Cobertura bilateral de calendário 15/50 permanece; uma relação unilateral adicional (Strasbourg/Amsterdam). 3 destinos em comum às quatro bases. Não houve novo preço suíço completo, nem confirmação de hotel Amsterdam. O teto inicial de 24 observações está praticamente atingido; não estender a varredura indiscriminada.
- Novo detalhamento opcional no consumidor FIN04A/FIN06B: valores de ida e retorno realmente adotados, ida/volta legada explicitamente ilustrativa, atrações consideradas, urbano/pernoite pendentes e subtotal reconciliado. Sem motor novo. Testes adicionais de adoção unilateral real, persistência e ingresso regular gratuito. Benchmark com catálogo de atrações também controlado, candidato real medido separadamente. CI final pendente.

Validação confirmada do HEAD 533d78e: CI integral (quatro shards e checks), UX135C e Visual QA aprovados. Main f58dc6a incorporada, preservando os novos gatilhos de benchmark e os inputs controlados; nova rodada deve validar a integração com UX136E/QA01. Sem merge do PR para main.


## Encerramento da coleta e refinamento da integração

Limite mantido: 23 observações direcionais de calendário, oito referências unitárias,
14 produtos regionais (12 anteriores e duas alternativas RVF), uma tarifa de
ingresso regular documentada. Não houve ampliação indiscriminada de bases.
Cobertura de calendário em termos disjuntos: 15 bilaterais, 1 unilateral, 34 sem
observação de calendário; duas relações locais à parte. As três relações em
comum continuam Paris, Strasbourg e Colmar. O inventário LOG01D agora inclui
as novas observações e expõe uma medição reproduzível REC12 com os mesmos 13
destinos, usando também legados qualificados, por `python -m tools.log01d_fare_audit`.
A medição com legados não deve ser confundida com a leitura direta de calendários.

A comparação LOG01D de escopo comum passa a listar todos os destinos e o
status por base, inclusive os omitidos; diferenças somente na interseção das
bases, em euros para dois, sem ranking. Nenhum preço parcial se torna retorno
nem é usado para afirmar que uma base é mais barata no conjunto completo.
Detalhamento FIN04A usa exatamente as linhas de transporte/ingresso do ledger,
inclusive ingressos gratuitos documentados e atrações adicionais pendentes.
Pernoite não oferecido no editor complementar quando a visita é local ou
explicitamente de um dia; agrupamentos continuam excluídos da preparação de
unidades. Alternativas de passes não substituem automaticamente ida/retorno.

Impacto indicativo: nos três destinos comparáveis por calendário, a diferença
Strasbourg–Metz de €138–156 corresponde a R$869,40–982,80 a câmbio ilustrativo
de 6,30; não é economia confirmada da viagem. A referência unilateral comparativa Amsterdam €138
equivale a R$869,40 com retorno pendente; nenhum total final pode ser inferido.
Os custos comuns a uma mesma seleção de atrações não diferenciam bases por
si sós; última milha, descontos, pernoites e agrupamentos podem diferenciá-las.

CI do d32cd01: QA01 e benchmark aprovados, checks aprovados, shards ainda
pendentes na última consulta antes deste ajuste. AppTests adicionais para
matriz comum e bloqueio de hotel local/visita de um dia. Sem execução local
nem inspeção visual manual dos novos controles. As decisões persistidas de
tarifa seguem FIN06B/B1; adicionais pesquisados continuam na faixa FIN04A
de sessão. Persistir adicionais por destino ou adotar passe como substituição
de vários bilhetes exigiria contrato específico e aprovação prévia; não
implementado. FIN06D deve focar na experiência de revisar/usar referências e
no tratamento explícito desses contratos, apenas se a necessidade for validada.
A coleta está encerrada nesta rodada; revisão e confirmação da CI ainda necessárias.

### Correção de contratos identificada pela CI d32cd01
O teste de Amsterdam demonstrou que o destino está no REC12 e em Explorar, mas não no editor canônico de passeios. Sua ida permanece na comparação LOG01D, e GVB passa a ser referência **somente comparativa**, explicitamente excluída do editor FIN04A. Validação usa o registro de descoberta existente. Não amplia artificialmente a seleção nem muda o archive. A entrada gratuita Basel foi movida para os itens complementares existentes, vinculados à seleção da catedral, mantendo intacto o catálogo histórico protegido pelo DATA17; não é adoção automática e a pendência histórica continua até revisão. Adoção/persistência agora testadas com retorno real Metz–Colmar (€58 + €88 = €146/casal, R$919,80 a 6,30). Resultado efetivamente observado no log FIN06C2_REC12 do shard 3: incluindo locais, Metz 1→3, Mulhouse 1→5, Strasbourg 2→5, Colmar 1→4, total 5→17 de 52; confirma os subtotais da tabela acima. CI d32cd01: benchmark e QA aprovados, dois shards falharam e dois foram cancelados; também há falha do teste de navegação UX37 (chave de botão ausente), cuja origem na main precisa ser verificada. Nova CI pendente.


### Review final — transferência de adicionais
A transferência para a faixa FIN04A substitui os dois valores existentes; não soma uma hipótese parcial ao ajuste manual anterior. Quando há valor anterior diferente, a UI informa a substituição e exige confirmação específica além da confirmação de não duplicidade. AppTest cobre a preservação da faixa anterior sem consentimento e a substituição explícita. Nova CI e inspeção visual ainda pendentes; sem alteração dos contratos persistidos.
