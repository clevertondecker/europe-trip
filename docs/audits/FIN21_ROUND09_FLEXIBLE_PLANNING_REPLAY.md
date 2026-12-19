# FIN21 — Lote 09: consolidação de faixas e replay flexível das 15 bases

Data: 19/12/2026. Escopo casal, apartamento inteiro, dormitório separado, outubro–dezembro de 2027, 30–50 noites. **Sem fixar data de viagem, sem cotação, sem confirmação de disponibilidade/internet, sem adoção.** Meta EUR1.000 e teto desejável EUR1.400 por 30 noites. Os cenários são hipóteses de planejamento, não faixas de mercado garantidas.

## 1. Inventário reconciliado, por base

HEAD de leitura: `e5ebf42cb9f85930a089f037f6675bacf5949f43`; blobs: catálogo `d766367f1df8bf5f0f0c278be5c68c6837a41ab3`, tarifário `268a812f037c319af4d6a1b1be7aa95e24aef31c`, produtor FIN02 `523289d19a0abec53601fcac9744d34c2e9b2e80`, REC06 `25fefb433fe41c0fb143f15496477ceef126b558`. Reproduzível a partir desses arquivos. Contagens de registros, não imóveis independentes: 148 candidatos globais (142 no recorte), 81 mensais globais (42 no recorte, 21 com qualificação editorial), 4 tarifas sazonais; zero cotações. 15/15 com algum registro. 10/15 com mensais, 5/15 com mensais editorialmente qualificados. 20 totais parciais e 8 displays mensais estruturados na janela histórica 23/09–11/11/2027, EUR/casal; preservar seu recorte. Nenhum registro mensal confirma internet e workspace simultaneamente.

| Base | Fichas | M (editorial) | T sazonal | Evidência monetária principal e limite |
|---|---:|---:|---:|---|
| colmar | 23 | 4 (1) | 1 | Mensal 1 quarto MC 45779: EUR1.180 com sobretaxa histórica curta, água/internet; energia excluída. PAP 208701124 2 quartos, banda festiva específica. |
| selestat | 30 | 2 (0) | 1 | Residenciais EUR490/745/790 não equivalem a temporada; PAP 208002658 três quartos. EUR745 + EUR505,16 agência com caução EUR690. |
| strasbourg | 15 | 14 (10) | 0 | 4 apartamentos 1 quarto, 4 utilidades, MC 19210/41303/40332/38051: EUR999–1.250 por mês anunciado, mediana EUR1.192,50; estúdio EUR805 excluído. |
| mulhouse | 20 | 7 (4) | 0 | MC 41358 EUR845 sem internet/energia/aquecimento; 45041 EUR1.240 com eletricidade não fechada; 37559 EUR1.500, 2 quartos e 4 utilidades. Elsass ao mês sob consulta. |
| metz | 19 | 8 (4) | 0 | MC 38959 EUR990, 33632 EUR900 aceita colocation: confirmar exclusividade; limpar estúdio EUR1.700 do recorte. |
| saverne | 12 | 2 (0) | 0 | CasaSavernoise EUR1.092/1.152 display mensal histórico, alias provável; T2 residencial EUR590 pausado; mês O Sohno sem valor, Cœur de Ville longo sob consulta. |
| saint_louis | 1 | 1 (0) | 0 | Roomlala 55651 estúdio, EUR800 base e suplemento não reconciliado; SkylineStudio 48 m² sem preço confirmado. |
| benfeld | 3 | 0 (0) | 0 | Le Rohan display histórico EUR1.139; Ravissante Suite EUR300–350/semana baixa 2026, limpeza/tributo extra; Alcôve sem preço na ficha atual. |
| brumath | 3 | 0 (0) | 0 | Displays históricos EUR1.425/1.468; Bohn'appart sem preço atual, dois quartos, aquecimento anunciado incluso. |
| rouffach | 1 | 0 (0) | 1 | PAP 208900829 1 quarto, EUR525/semana out–nov; tarifa festiva publicada mas mínimo ausente. Gîte Alsace n°1 EUR250/300 por semana sem ano e conflito de identidade. |
| barr | 1 | 0 (0) | 0 | Vignes & Ville EUR1.241 display histórico; Vivaweek 416992 EUR350/semana, 2 quartos, limpeza EUR35, ano/continuidade pendentes. |
| chatenois | 2 | 0 (0) | 0 | Chez Joséphine EUR1.145 display histórico; Petit Nid EUR43/47 diária sem ano, limpeza conflitante, dois postos pendentes. |
| haguenau | 7 | 1 (0) | 1 | PAP 209403708, EUR820/4 semanas, adicional EUR205/semana, inverno EUR40/mês; sem prorrata. Ver tabela abaixo. |
| thionville | 1 | 2 (2) | 0 | C2L Petit Nid EUR1.200/mês; Flatio 101417 EUR1.160/30 dias, bases distintas. INNOV-HOME EUR230/285 por semana comercial, continuidade incerta. |
| belfort | 4 | 1 (0) | 0 | Les Écureuils EUR1.008/mês + EUR50 limpeza; Stud Location EUR500/590 por mês + EUR175 dossiê, preço de casal e elegibilidade pendentes. |

Não somar M/T/fichas como unidades; aliases e operadores compartilhados permanecem ressalvas. Linhagem de valores: lotes 03–08 e FIN19, arquivos canônicos acima. Preços de 2026 ou sem ano não viram preços 2027.

## 2. Replay de planejamento com os produtores vigentes

Reexecutados localmente os corpos reais de `_project_monthly_offers`, `housing_finance_options`, `planning_housing_reference`, `paid_month_housing_reference`, `planning_housing_band`, `seasonal_housing_context`, `_add_months` e loader sazonal. Dados mensais do catálogo e registros REC06 do blob citado. Universo limitado às 15 bases; adaptador com cidades mínimas, sem ofertas expandidas/mercado/cotações privadas, sem reprodução de todas as telas. Imports de outros módulos não usados removidos no harness; FX BRL substituído por stub (não testado); coleção assistida vazia. Não alterado código ou catálogo de produção.

Método: para cada duração 30/40/50, testar cada dia de início >=01/10 com saída exclusiva <=31/12/2027 (limite do catálogo sazonal, não da viagem definitiva). São 62/52/42 inícios, total 156 janelas, 2.340 casos cidade-janela. Para referência ausente, tentar fallback existente de pagar mês cheio apenas quando aplicável. Não confundir inícios testados com disponibilidade. Agrupar resultados por cidade, tipo de referência e duração; separar central de cada banda festiva. Validar expense não negativo, econômico <= central <= conservador, dormitórios >=1 nos grupos e flags não adotáveis. **718 casos calculáveis em 6/15 cidades**; 0 falhas nessas asserções. Os demais 1.622 não geraram referência desse replay restrito (não significa ausência de hospedagem). Apenas um início de dezembro atende 30 noites dentro do limite, nenhum para 40/50: dezembro tardio/janeiro é outra janela.

Achado de revisão: `_project_monthly_offers` agrupa 0 e 1 dormitório pelo booleano `bedrooms == 2`. No recorte bruto Strasbourg sai EUR805–1.250 (n=5) e Metz EUR900–1.700 (n=3), porque incluem estúdios. O produtor **financeiro** `planning_housing_groups` já exige >=1 e agrupa por contagem exata de dormitórios; não alterar regra geral documental neste PR. Assim o replay utiliza 4 apartamentos em Strasbourg e 2 em Metz, não os grupos brutos. Thionville Flatio ainda tem fonte classificada indexed_snapshot e não passa individual_rechecked do FIN02. A rechecagem pública abaixo não resolve conflito contratual; não promover automaticamente.

### Cenários de despesa do produtor (EUR por estadia, sem caução)

Arredondados à dezena, **E / central / C**: E = menor cenário econômico calculado no segmento, central = ponto do modelo (ou por banda), C = maior estresse de despesas calculado nesse segmento. Mesma modalidade, não média de mercado; não apresentar como preço integral comprovado ou combinar extremos de modalidades diferentes. C pode incluir alternativa de substituição. Serviços, taxa, seguro, utilidades e limpeza não documentados usam provisões do modelo, não dados de contrato. Onde n=1, não há dispersão de mercado; a faixa é sensibilidade de encargos. Para n=2 de Metz, exclusividade de 33632 precisa esclarecimento.

| Base / modalidade | n (registros principais) | 30 noites E / central / C | 40 noites | 50 noites |
|---|---:|---|---|---|
| Strasbourg mensal | 4 | 1.270 / 2.210 / 2.900 | 2.270 / 3.440 / 4.210 | 2.270 / 3.480 / 4.270 |
| Metz mensal | 2 | 1.120 / 1.830 / 2.810 | 2.020 / 2.810 / 3.740 | 2.020 / 2.840 / 4.530 |
| Colmar mensal (parcial) | 1 | 1.520 / 2.340 / 3.020 | 2.710 / 3.590 / 4.320 | 2.730 / 3.660 / 4.910 |
| Mulhouse mensal (2 quartos) | 1 | 1.720 / 2.640 / 3.390 | 3.220 / 4.180 / 4.950 | 3.220 / 4.220 / 5.010 |
| Sélestat PAP (3 quartos) | 1 | 2.160 / 2.300 ou 2.560 festivo / 2.690 | 3.010 / 3.200 / 3.410 | 3.430 / 3.660 / 4.100 |
| Colmar PAP (2 quartos) | 1 | 2.270 / 2.390 ou 5.150 festivo / 5.390 | 3.050 / 3.210 ou 6.970 festivo / 7.290 | 3.760 / 3.960 / 4.910 (uma janela) |
| Rouffach PAP (1 quarto) | 1 | 2.290 / 2.410 / 2.570 | 3.050 / 3.220 / 3.430 | 3.820 / 4.020 / 4.290 (uma janela) |

Para mensais: modelo assume meses completos pagos (40/50 podem custar dois meses); não dividir preço mensal por 30 e multiplicar indiscriminadamente. Em Colmar, troca automática para tarifa sazonal quando uma banda cabe; linha mensal é somente subconjunto onde esse produtor a escolheu. Em Sélestat/Colmar as referências festivas não cobrem todas as durações; ver lote 05. A faixa mensal explícita de Strasbourg é **EUR999–1.250 de aluguel**, distinta da maior despesa projetada; a central incorpora envelope de precaução de taxa turística+seguro (incidência não confirmada), tarifas de plataforma e limpeza. Não tratar esses encargos como coexistência contratual obrigatória. Os valores são de hospedagem para duas pessoas, não por pessoa nem orçamento total. A tabela não habilita faixa provável de mercado para cidades com n=1 ou fontes não comparáveis.

### Haguenau: alternativa que o replay de 30/40/50 não calcula por regra correta

Tarifa regressiva validada apenas para semanas completas (alias provável Chez Xavier). Manter 28/42/49 noites:
- Out: subtotal EUR1.028/1.522/1.769, incluindo limpeza EUR40 e tributo EUR6/noite casal.
- Inverno: EUR1.068/1.562–1.602/1.809–1.849 com 1–2 adicionais EUR40, regra de cobrança fracionária desconhecida.
- Equivalência de componentes conhecidos ~EUR1.080–1.150 por 30 noites, **não** tarifa contratual de 30 noites. Taxa plataforma, dois postos, exclusividade pendentes. Não inferir diárias remanescentes; manter oportunidade de consulta e não alterar o gate sazonal.

### Cobertura por duração (inícios calculáveis / possíveis; não disponibilidade)

| Base | 30 | 40 | 50 |
|---|---:|---:|---:|
| Colmar, Metz, Mulhouse, Strasbourg (cada) | 62/62 | 52/52 | 42/42 |
| Sélestat | 33/62 | 19/52 | 9/42 |
| Rouffach | 21/62 | 11/52 | 1/42 |
| Restantes nove | 0/62 | 0/52 | 0/42 |

## 3. Rechecagem focalizada e decisão G2P

[Flatio 101417 Le Clemenceau](https://www.flatio.com/rent/apartment/101417-thionville), L8–50,56–66,136–175, consulta 19/12/2026: 35 m², 1 quarto, capacidade dois, cozinha/banheiro, unidade privativa, lavadora e fibra anunciadas, gare 5 min segundo operador; EUR1.160 média por 30 dias, contas/internet incluídas, mínimo 5 dias e máximo ilimitado. Sem velocidade declarada; taxa de serviço apenas após selecionar datas. Cabeçalho caução EUR0 versus texto bloqueio EUR500 ou seguro; conflito também nos horários de entrada/saída, e vigência do display não especifica outono 2027. Conservado apenas como ponto documental sem promover fonte/status no catálogo. Confirmar regime da caução, valor casal/estadia e 2 postos. A alegação de disponibilidade a partir de jan/2027 não comprova outono. Sem envio.

G2P: 15/15 bases com lacunas explícitas; 6 com referências quantitativas modeladas de 30–50 noites (parciais e hipóteses), 1 adicional Haguenau com semana completa competitiva. Strasbourg tem 4 anúncios de escopo semelhante, Metz 2 com ressalva; a amostra de demais referências não suporta faixa de mercado. **Não considerar o replay como cobertura de mercado suficiente nem descartar as demais oito bases.** Nenhuma nova faixa integral comercial, G2C e G3 pendentes. Priorizar fechamento econômico em Haguenau, Belfort, Thionville e Mulhouse; depois Benfeld/Sélestat/Saverne e novembro-dezembro. Persistir evidência nova somente com fonte + identidade + condição temporal.

Próximo: validar condições dos canais economicamente promissores e preparar fila direta agrupada por operador, sem enviar; reavaliar regra do resumo documental em tarefa separada se necessária (FIN02 já filtra corretamente). Review formal e CI integral pendentes. Nenhum ledger, data oficial, orçamento, ranking ou roteiro alterado.
