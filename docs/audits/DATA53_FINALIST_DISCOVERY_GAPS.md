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
