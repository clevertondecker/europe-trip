# FIN15B B3 — rodada 14: qualificação e admissão de evidência parcial

2026-12-15. Zero novas requisições SerpApi. Último saldo efetivamente verificado na rodada 13: 236. Reabertos os ZIPs locais das rodadas 9–13 e confrontadas páginas individuais Airbnb. Sem TinyFish, contatos ou reservas.

## Candidatos incorporados ao contrato DATA26A existente

Commit 991d0d6: três novas identidades, 111 candidatos (antes 108), 80 ofertas mensais contratuais inalteradas, zero quotes. Observações `displayed_monthly`, janela exata 23/09–11/11/2027, 49 noites, dois adultos, EUR, extraídas do artefato 16914292761. Valores não arredondados.

| ID | Base | Base mensal | Desconto longo | Economia plataforma | Imposto | Display mensal |
|---|---|---:|---:|---:|---:|---:|
| 1394881597897993509 | Mulhouse | 1355,10 | -391,30 | -29,88 | 50,21 | 984,13 |
| 1106402255981840577 | Mulhouse | 1532,14 | -439,83 | -33,86 | 59,23 | 1117,68 |
| 525006636075432558 | Metz | 1781,62 | -615,77 | -36,14 | 113,45 | 1243,16 |

Páginas públicas rechecadas:
- https://www.airbnb.fr/rooms/1394881597897993509 (linhas 78–83, 113–121, 158–178): inteiro, dois quartos, cozinha, banheiro, Wi-Fi anunciado 34 Mbps e um espaço de trabalho. Gare a 10 min a pé segundo anfitrião.
- https://www.airbnb.fr/rooms/1106402255981840577 (linhas 77–82, 102–118, 123–150): inteiro, 45m², quarto, cozinha, banheiro, lavadora, fibra e espaço de trabalho. Gare 10 min segundo anfitrião.
- https://www.airbnb.fr/rooms/525006636075432558 (linhas 119–154): inteiro, 50m², quarto, cozinha, banheiro, lavadora, Wi-Fi; gare 8 min segundo anfitrião.

Não há confirmação de dois postos, internet operacional/upload, custo final ou contrato. Distâncias anunciadas, não roteadas. Todos mantidos como preliminary, campos de cotação/disponibilidade/caução/internet verificada nulos. Nenhuma observação duplicada no catálogo. A função _preliminary_housing recusa janelas acima de 30 noites, portanto a inclusão não pode converter esses displays em totais; teste de regressão explícito. Sem alteração de produtor, esquema ou ledger. CI pendente na criação deste relatório.

## Correções de triagem das rodadas anteriores
- https://www.airbnb.fr/rooms/53225009 (linhas 113–122, 173–177): Sélestat, 50m² e terraço 47m², mas Wi-Fi explicitamente indisponível. Display EUR1355,19 para 49 noites. Não contar como candidato de trabalho remoto enquanto não houver alternativa comprovada.
- https://www.airbnb.fr/rooms/807303697166267579 (linhas 119–165): Metz, 60m², Wi-Fi atualmente indisponível, EUR1102,01. Excluir do grupo adequado no estado observado.
- https://www.airbnb.fr/rooms/26598538 (linhas 105–124, 146–152): Metz, 51m², mesa e escritório anunciados, Wi-Fi 9 Mbps, roupa de cama/toalhas por conta do hóspede, EUR1071,91. Risco material para dois trabalhadores, não referência central sem validação.
- https://www.airbnb.fr/rooms/1555634925088761047 (linhas 131–142): Mulhouse, fibra e mesa de trabalho, mas dormitório em mezanino, sem quarto fechado, EUR1118,21. Não satisfaz tipologia preferida.
- https://www.airbnb.fr/rooms/995003973873499043 (linha 125): descrição identifica studio, apesar do cabeçalho mencionar um quarto; não promover como quarto separado.

Conclusão: Mulhouse e Metz permanecem promissoras; três referências parciais incorporadas, nenhuma comprovação integral abaixo do teto. Sélestat perde um candidato importante. Não declarar inexistência de opções. Colmar e Sélestat permanecem prioridade de pesquisa. Booking ainda contextual; ausência de detalhamento de condições, café e taxas futuras impede transformar valores em tarifas diárias italianas ou quotes confirmadas. Suficiência comercial B3/B4 e revisão final pendentes.
