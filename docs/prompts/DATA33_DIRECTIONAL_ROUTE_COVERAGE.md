# DATA33 — Expansão incremental da cobertura logística

Consulta: 29/11/2026. Reutiliza o overlay REC06, sem alterar snapshots históricos, contratos financeiros, navegação ou motor de recomendação. A leitura de páginas cacheadas é datada da consulta, não da captura original nem do serviço. Só a amostra SNCF explicitamente datada recebe service_date. Não há confirmação de retorno, tarifa integral do casal, última milha, operação em 2027 ou equivalência de estações.

## Escopo e resultado

A imagem inicial continha 33 combinações (13 com tempo indicativo e 20 sem tempo). Esta entrega acrescenta 19 observações: 5 ferroviárias, 9 opções integrais não ferroviárias/combinadas e 5 resumos não comparáveis. Das 20 lacunas, 14 receberam novas observações, das quais 4 mínimos ferroviários, 5 opções integrais e 5 resumos não comparáveis. Não equivale a preencher 14 células com tempo ferroviário. Outras cinco observações: Arras–Lucerna, Trier–Riquewihr, Trier–Vianden, Namur–Vianden e Liège–Vianden. A efetiva cobertura exibida depende da precedência de evidências anteriores e dos testes da projeção.

| Origem | Destino | Tipo | Minutos | Fonte |
|---|---|---|---:|---|
| aachen | belfort | rail | 365 | [Consulta](https://www.thetrainline.com/de/bahn-fahrplan/aachen-hbf-nach-belfort-ville) |
| aachen | obernai | noncomparable | 373 | [Consulta](https://www.rome2rio.com/s/Aachen/Obernai) |
| aachen | vianden | multimodal | 231 | [Consulta](https://www.rome2rio.com/s/Aachen/Vianden) |
| arlon | belfort | noncomparable | 282 | [Consulta](https://www.thetrainline.com/en/train-times/arlon-to-belfort-montbeliard-tgv) |
| arlon | freiburg | multimodal | 330 | [Consulta](https://www.rome2rio.com/s/Arlon/Freiburg-im-Breisgau) |
| arlon | interlaken | noncomparable | 437 | [Consulta](https://www.rome2rio.com/Train/Arlon/Interlaken) |
| arlon | obernai | multimodal | 266 | [Consulta](https://www.rome2rio.com/fr/s/Arlon/Obernai) |
| arlon | vianden | multimodal | 88 | [Consulta](https://www.rome2rio.com/s/Arlon/Vianden) |
| arras | belfort | rail | 277 | [Consulta](https://www.thetrainline.com/fr/horaires-train/arras-a-belfort-ville) |
| arras | freiburg | noncomparable | 299 | [Consulta](https://www.rome2rio.com/s/Arras/Freiburg-im-Breisgau) |
| arras | interlaken | noncomparable | 394 | [Consulta](https://www.thetrainline.com/it/orari-treni/arras-a-interlaken-west) |
| arras | obernai | rail | 247 | [Consulta](https://www.thetrainline.com/fr/horaires-train/arras-a-obernai) |
| arras | riquewihr | multimodal | 346 | [Consulta](https://www.rome2rio.com/s/Arras/Riquewihr) |
| arras | strasbourg | rail | 173 | [Consulta](https://www.sncf-connect.com/train/horaires/arras/strasbourg) |
| trier | riquewihr | multimodal | 353 | [Consulta](https://www.rome2rio.com/s/Trier/Riquewihr) |
| trier | vianden | multimodal | 103 | [Consulta](https://www.rome2rio.com/s/Trier/Vianden) |
| namur | vianden | multimodal | 235 | [Consulta](https://www.rome2rio.com/s/Namur/Vianden) |
| liege | vianden | multimodal | 230 | [Consulta](https://www.rome2rio.com/s/Li%C3%A8ge/Vianden) |
| arras | lucerne | rail | 371 | [Consulta](https://www.thetrainline.com/en/train-times/arras-to-lucerne) |

## Pendências

- aachen → haut_koenigsbourg
- aachen → riquewihr
- arlon → haut_koenigsbourg
- arlon → riquewihr
- arras → haut_koenigsbourg
- arras → vianden

Para as seis lacunas restantes, tentativas de abrir páginas direcionais Rome2Rio/Trainline não retornaram conteúdo suficiente. O castelo tem ligação sazonal [L500 a partir de Sélestat](https://www.haut-koenigsbourg.fr/en/practical-informations/the-haut-koenigsbourg-shuttle-bus-l500/), mas não se soma o trecho do trem ao ônibus para simular um itinerário integral. As 13 referências anteriores não foram substituídas: auditoria numérica completa, data de ida/volta de fim de semana, frequência, tarifas de ida/volta para dois adultos e tempos porta a porta continuam pendentes. Não usar preço de agregador como cotação. A expansão de todo o catálogo não é concluída neste PR.

## Validação

Teste parametrizado de projeção live verifica preservação de referências existentes, paridade REC02/UX87, tratamento de não ferroviário e casos inconclusivos, além de não mutação. CI precisa confirmar no HEAD final. Nenhum merge automático.
