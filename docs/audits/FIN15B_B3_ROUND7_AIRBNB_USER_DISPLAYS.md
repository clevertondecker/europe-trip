# FIN15B — B3 rodada 7: displays mensais Airbnb observados pelo mantenedor

Data: 2026-12-15. Fonte primária: seis capturas fornecidas pelo mantenedor no chat, Airbnb BRL, 2 hóspedes, entrada 23/09/2027. Preços transcritos dos cartões; não são totais de checkout. Capturas não republicadas no repositório por conterem elementos de conta do usuário. Nenhuma consulta TinyFish, reserva ou contato enviado.

## Observações

Valores em BRL, mensal riscado / mensal com desconto. As seis buscas são:

| Captura (nome original) | Região | Saída | Noites | Resultados na área do mapa |
|---|---|---|---:|---|
| image(20261215-175735).webp | Colmar | 01/11/2027 | 39 | mais de mil |
| image(20261215-175753).webp | Colmar | 22/10/2027 | 29 | 331 |
| image(20261215-175809).webp | Colmar | 11/11/2027 | 49 | mais de mil |
| image(20261215-175823).webp | Sélestat | 22/10/2027 | 29 | 639 |
| image(20261215-175841).webp | Sélestat | 01/11/2027 | 39 | 343 |
| image(20261215-175854).webp | Sélestat | 11/11/2027 | 49 | 344 |

| Identidade exibida | Município | Noites | Riscado | Mensal | Nota (avaliações) |
|---|---|---:|---:|---:|---|
| Logement tout confort centre ville - garage | Colmar | 39 | 9795 | 7934 | 4,83 (6) |
| Logement tout confort centre ville - garage | Colmar | 49 | 9673 | 7824 | 4,83 (6) |
| Location/Gîte chaleureux de tourisme Colmar | Colmar | 29 | 19622 | 9883 | 4,9 (59) |
| Location/Gîte chaleureux de tourisme Colmar | Colmar | 39 | 20727 | 10410 | 4,9 (59) |
| Location/Gîte chaleureux de tourisme Colmar | Colmar | 49 | 20666 | 10363 | 4,9 (59) |
| Appartements de Sebastien ou Christelle - Plein Centre | Colmar | 29 | 15476 | 6329 | 4,94 (451) |
| Sylo Sélestadien | Sélestat | 29 | 14478 | 7544 | 4,88 (24) |
| Sylo Sélestadien | Sélestat | 39 | 15305 | 7923 | 4,88 (24) |
| Sylo Sélestadien | Sélestat | 49 | 15031 | 7753 | 4,88 (24) |
| Charmant Cottage | Châtenois | 29 | 22285 | 8925 | 4,97 (33) |
| Charmant Cottage | Châtenois | 39 | 23481 | 9346 | 4,97 (33) |
| Charmant Cottage | Châtenois | 49 | 23197 | 9201 | 4,97 (33) |

Tout confort: 1 quarto, 2 camas. Gîte chaleureux: 1 quarto, cama king, cancelamento gratuito anunciado. Sebastien/Christelle e Sylo: cartão agregado de 2 apartamentos disponíveis, cancelamento gratuito anunciado; não contar como duas unidades sem desagregação. Sylo também exibe host discount. Cottage: 2 quartos, 4 camas; município distinto, não agregar a Sélestat. Todos exibem desconto mensal. A ausência de um anúncio em determinada captura não prova indisponibilidade.

## Verificação cruzada / deduplicação

- Sylo Sélestadien: https://www.airbnb.fr/rooms/1473736547450045959 — conjunto de alojamentos, nome e município corroborados.
- Charmant Cottage: https://www.airbnb.fr/rooms/1210969757859236319 — alojamento inteiro em Châtenois; título, município e 4,97/33 corroborados na página regional https://www.airbnb.fr/chatenois-france/stays.
- Ambos IDs não estavam presentes em candidates na leitura da branch d65bd1f. Os outros três títulos não têm ID individual confirmado; pesquisa textual do catálogo não encontrou correspondência exata, mas aliases não excluídos.
- Contagem: 12 observações, cinco cartões/grupos, quatro cartões/grupos dentro das duas bases. Não são 12 unidades independentes. Preços de marcadores sem identificação excluídos. A área do mapa e filtros variam entre capturas; número de resultados não é estoque municipal elegível ou comparável.

## Interpretação financeira e gate

Câmbio de planejamento fixo 6,30 BRL/EUR, não cotação cambial atual: displays identificados Colmar 6329–10410 BRL/mês (1005–1652 EUR/mês), Sélestat 7544–7923 (1197–1258), Châtenois 8925–9346 (1417–1483). São extremos das observações, não faixa estatística representativa. Para 49 noites, descontos visíveis de aproximadamente 19%, 50%, 48% e 60% (Tout confort, Gîte, Sylo, Cottage respectivamente).

Há evidência de preços para as datas reais via interface do mantenedor, superior a anúncios mensais genéricos. No entanto, o rótulo é mensal, não total; não presumir divisor, regra residual, taxas, tributos, utilidades, caução ou equivalência ao aluguel canônico. Não inferir total multiplicando por noites/30 como cotação. Não foram comprovados dois postos de trabalho, internet operacional, distância à estação ou condições integrais do cancelamento. O preço de Sylo/Sebastien pode corresponder a uma unidade ainda não identificada.

Próxima coleta: abrir 3–5 opções econômicas por base, obter URL/ID da unidade específica e tela de detalhamento para 39 ou 49 noites com total da estadia, moeda, datas, dois hóspedes, descontos/encargos e condições. Priorizar Sebastien/Christelle e Tout confort em Colmar, Sylo em Sélestat; investigar opções de marcadores mais baratos apenas após identificar município e logística. Depois ampliar para 29/34/44 conforme ganho informacional. Não solicitar reserva/pagamento.

Sem promoção de amostras integrais, mudança de ledger, catálogo canônico, plano privado ou ranking. B3 comercial ainda parcial; Itália não coberta nesta rodada. Registro documental separado até confirmação de IDs/escopo. A validação anterior da metodologia não comprova suficiência comercial.
