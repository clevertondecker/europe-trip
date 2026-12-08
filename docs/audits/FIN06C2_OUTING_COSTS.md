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
