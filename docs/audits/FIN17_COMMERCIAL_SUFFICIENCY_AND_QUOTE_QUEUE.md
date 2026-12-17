# FIN17 — Parecer de suficiência pública e fila de cotação

## Baseline e resultado
Consulta 16/12/2026, janela 23/09–11/11/2027, 49 noites, dois adultos. Alternativa 50 noites separada. FIN16 merge f98ec613bd3e536e530a2ab1f36b8565084cf8f4. Quatro lotes FIN17 preservados por blobs:
- round01 4349c23611ee82bcd1053c3aa7d9259df854cf2f: 7 IDs de referência.
- round02 5c18e1beb91d745766eba2768c6b5d50bf49e2bc: 8 IDs.
- round03 ca04d5bfb7b2eb24b8a85a1c558028620df43db8: 3 canais regionais/profissionais, não somar ao n individual.
- round04 e72c98c38c1e47e080a5968e150c6830a048762d: 5 fichas.
20 IDs de referência (Benfeld 4, Brumath 4, Rouffach 4, Barr 4, Châtenois 4); não 20 imóveis independentes. Noyer/Airbnb 8792610 provável alias; Chez l'Alsacien/Gîtes H67G031695 mesma referência editorial; outros aliases não excluídos. Zero totais integrais, zero qualificadas, zero contatos, zero requisições pagas. A classificação de preço de cada registro continua inconclusiva, não acima do teto por inferência.

## Primeira fila de contato (não executada)
Quatro consultas, seis ou mais imóveis possíveis; ordenar por probabilidade de resposta material, não por ranking financeiro. Rechecagem pública em 16/12:
1. [Gîtes de France Alsace](https://www.gitesdefrancealsace.net/fr/contact): consulta única multi-município, solicitar alternativas privadas nas cinco cidades, citar H68G022285, H67G015812, H67G013604, H67G013551, H67G031695 como referências, não como estoque confirmado. [Canal profissional](https://www.gitesdefrancealsace.net/fr/thematiques/sejours-professionnels) L37–51 prevê até três meses; elegibilidade do casal particular não demonstrada. Página de contato L27–59 exige dados pessoais; não preencher sem consentimento.
2. [Au Pied des Cigognes](https://tourisme-eguisheim-rouffach.fr/Fr/Loger/Gites-Meubles/Meuble-pied-cigognes-Nathalie-CAFFIER-f253001921.html): fonte institucional L117–149, L188–207 confirma comercialização direta, enxoval incluído, limpeza extra, cozinha, lavadora privativa. Solicitar desconto e total integral, Wi-Fi instalado, mesa para dois; 32 m² não comprova ergonomia.
3. [Noyer/La Chataigneraie](https://lachataigneraie.idavia.com/default.asp?lg=&page=32133): apresentação recuperada nesta rodada (antes inacessível), L47–91 confirma 90 m², internet ilimitada, três quartos, escrivaninha, mesa expansível, lavadora/secadora e utilidades incluídas; operador recomenda cotação direta. Confirmar Wi-Fi/velocidade, cadeiras, identidade com Airbnb 8792610, taxa turística, preço e datas. Não contar nova unidade por alias.
4. [StayFlex](https://www.stayflex.fr/professionnels): L64 e L113–115 explicitam máximo online de 30 noites, solicitar possibilidade legítima de 49 noites na mesma unidade Charmant Refuge e tarifa para dois particulares; nenhuma divisão de reservas presumida.
Usar FIN17_QUOTE_REQUEST_TEMPLATE_FR.md, adaptar a cada canal. Sem contato, conta, dados pessoais ou reserva autorizados. Não publicar destinatários pessoais nem respostas privadas.

## Segunda fila condicional
Airbnb: Le Rohan, Chez Joséphine, Vignes & Ville, NeoAppart, Logement centre-ville, Maison de Cathy et Jean-Louis; reabrir com acesso legítimo ao checkout datado. Não repetir o mesmo fetch bloqueado. Residenciais Innoveo, T2 55m² e Citya só se operador confirmar contrato temporário admissível; LocService excluído da fila turística por escopo do canal. Conciergerie Rhénane sem imóvel comprovado nas cinco cidades; Nexvisit e Logis du Printemps secundários dado preço contextual alto, sem exclusão automática.

## Gates
G1: documentação e fila focalizada concluídas, template pronto; nenhum envio. G2: bloqueado sem cotação integral e termos. G3: inconclusivo; total-alvo abaixo de 1000*49/30 EUR, teto 1400*49/30 EUR; comparar despesas não reembolsáveis, caução separada. G4: sem integração produtiva necessária enquanto G2 bloqueado; validar apenas documentação, review e CI. Pesquisa pública focalizada encerrada por rendimento marginal baixo. Reabrir se resposta de operador ou checkout legítimo para datas exatas. Não alterar orçamento, ranking, roteiro ou catálogo. Aceite técnico documental distinto do aceite comercial. Não declarar ausência de oferta.
