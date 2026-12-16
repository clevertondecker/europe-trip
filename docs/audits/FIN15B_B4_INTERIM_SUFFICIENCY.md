# FIN15B B4 — matriz intermediária de suficiência (15/12/2026)

Fonte reproduzível: [run 49574405718](https://github.com/clevertondecker/europe-trip/actions/runs/49574405718), artefato 16896362905, SHA256 3fa49b720d83817414c6808f5fcef365fe5a0e04f8c774a1cba002a1053ebd3d verificado. Base 1a67840826fc122a5678e36849bee135f3861101, HEAD 5d17a01aafa5b28bcc7c6af73c8fcef233007e42. Dados FIN13-after.json e current-inventory.json. Não é parecer final nem novo cálculo financeiro.

## França: amostra consumida e limites em BRL

Janela começa 23/09/2027; casal; 29/34/39/44/49 noites de hospedagem dentro dos 45/50/55/60/65 dias totais da fixture. Câmbio da fixture EUR6,30. Valores são saídas do produtor (com provisões quando aplicáveis), não oferta comercial, não preços médios de mercado. Caução conservadora separada. Todas as 25 reservas recomendadas mantidas frente ao baseline; complete=false em todas.

| Base | Noites | n central | Escopo | Econômico | Central ou parcial | Conservador | Caução conservadora |
|---|---:|---:|---|---:|---:|---:|---:|
| Sélestat |29|1|provisioned|12803.68|13446.41|15019.70|1890|
| Sélestat |34|1|provisioned|16852.37|17697.33|18750.38|1890|
| Sélestat |39|1|provisioned|18160.51|19125.54|20596.46|1890|
| Sélestat |44|1|provisioned|19468.70|20553.75|22786.34|1890|
| Sélestat |49|1|provisioned|20776.83|21981.96|24976.22|1890|
| Colmar |29|1|partial|—|9882.35|—|—|
| Colmar |34|1|provisioned|17036.33|22296.27|26641.76|11970|
| Colmar |39|1|provisioned|17078.17|22513.18|27027.69|11970|
| Colmar |44|1|provisioned|17120.06|22730.02|27413.57|11970|
| Colmar |49|1|provisioned|17161.89|22946.93|30136.81|11970|
| Metz |29|2|provisioned|7049.70|11502.23|17582.36|6300|
| Metz |34|2|provisioned|12719.70|17548.97|21816.90|6300|
| Metz |39|2|provisioned|12719.70|17665.52|22781.49|6300|
| Metz |44|2|provisioned|12719.70|17782.07|25277.87|6300|
| Metz |49|2|provisioned|12719.70|17898.62|27774.31|6300|
| Strasbourg |29|1|partial|—|13072.17|—|—|
| Strasbourg |34|3|provisioned|14282.10|21494.34|25691.40|7497|
| Strasbourg |39|3|provisioned|14282.10|21610.89|25880.40|7497|
| Strasbourg |44|3|provisioned|14282.10|21727.44|26069.40|7497|
| Strasbourg |49|3|provisioned|14282.10|21843.99|32510.65|7497|
| Mulhouse |29|1|provisioned|10829.70|16660.35|21350.70|3150|
| Mulhouse |34|1|provisioned|20279.70|26203.59|30951.90|3150|
| Mulhouse |39|1|provisioned|20279.70|26320.14|31140.90|3150|
| Mulhouse |44|1|provisioned|20279.70|26436.69|31329.90|3150|
| Mulhouse |49|1|provisioned|20279.70|26553.24|31518.90|3150|

23 provisionadas, 2 parciais; 0 integrais confirmadas. n não é tamanho do catálogo nem significa cotação integral. Em Colmar 29 noites o central parcial não permite comparação integral com Sélestat.

| Base | Candidatos brutos | Mensais brutas | Suficiência atual |
|---|---:|---:|---|
| Colmar |17|4| n=1; MC45779 concentra 34–49 noites; 29 parcial. |
| Sélestat |24|2| n=1; PAP208002658 sustenta tarifa sazonal; substitutos históricos não aumentam n. |
| Metz |15|8| n=2; T2 adicional não integra grupo T1. |
| Strasbourg |12|13| n=1 parcial ou n=3; T2 e grupo contas parciais distintos. |
| Mulhouse |13|7| n=1; grupo de dois quartos, não evidência T1 equivalente. |

Contagem global 109 candidatos / 80 mensais / 0 cotações. Catálogos sobrepostos; não somar as duas colunas como imóveis independentes. Remover única referência central torna impossível estimar estabilidade naquela janela; n=2/3 permite apenas diagnóstico de sensibilidade, não comprovação de robustez de custos integrais. Não declarar nenhuma base com faixa validada pelo gate B3/B4; não alterar ranking, orçamento nem roteiro privado.

## Itália: inventário de referência consumida, sem novo bloco integral

| Bloco | Propriedades no catálogo local | Candidatos do seletor estrito | Referência central | Quarto nominal EUR | Café |
|---|---:|---:|---|---:|---|
| Roma 08–13/09, 5n |11|1|QuodLibet, 1×175 +4×255|1195|incluído|
| Maiori 13–21/09, 8n |3|3|Pensione Reale, 8×180|1440|incluído|
| Minori alternativa, 8n |5|1|Europa, 8×80|640|desconhecido|
| Amalfi alternativa, 8n |5|1|La Bambagina, 8×410|3280|extra|
| Nápoles 21–22/09, 1n |3|1|Medea, nominal 136|136|incluído|

Os candidatos estritos e o central têm caminhos diferentes; não tratar seus números como amostra independente de conforto equivalente. Roma usa bandas da mesma propriedade; Maiori tabela histórica; Nápoles intervalo indicativo com nominal superior, sem promover conforto formal. Minori/Amalfi não somam à base principal nem têm escopos de café/taxas equivalentes. Encargos e equivalência de conforto impedem validação de dispersão integral. FIN08 mantém a referência composta anterior, não uma nova faixa de mercado.

## Reconferência adicional de canais diretos — não promover
- [D'r Nekel / Le Nicolas, Colmar](https://www.pour-les-vacances.com/site-12967/) L97–135: 49m², acesso Internet, contas/roupas/tributo anunciados incluídos, caução desde 150. Alta estação **03/04–19/11/2026** 510/semana. [France-voyage](https://www.france-voyage.com/locations-vacances/location-colmar-76711.htm) L139–175: mesma unidade, 510/semana ou 85/noite alta, mínimo 2, descrição 1 quarto enquanto outra ficha diz 2. Sem vigência 2027, regra residual conjunta e confirmação da tipologia; não contar dois canais nem nova amostra.
- [Les Quatre Saisons](https://www.france-voyage.com/locations-vacances/location-colmar-205318.htm) L146–224: 105m², 2 quartos, contas/roupas incluídas, 710/790/890 por semana (99/109/119 diárias), temporadas sem datas; página sinaliza complet sem janela alvo. Tipologia e época incompatíveis para comparar automaticamente.
- [Facteur d'orgues](https://www.france-voyage.com/locations-vacances/location-colmar-102767.htm) L156: condições ainda referem 2020–2021; não usar como tarifa atual.
- [Vivaweek 202880](https://www.vivaweek.com/fr/gite-colmar-haut-rhin/202880) L112–150: texto ainda refere disponibilidade de 2013, base 356,67/semana sem ano e sábado, limpeza30, tributo 0,8; não promover.

## Gate
Pesquisa B3 continua insuficiente: 0 novas amostras integrais; valores abaixo das provisões atuais são pistas condicionais, não economia demonstrada. Próximo passo útil é obter regra de duração e encargos de ofertas individualizadas no período comparável, sem insistir em displays indexados. Nenhum compromisso privado. B4 intermediária documentada; encerramento integral e merge não autorizados.
