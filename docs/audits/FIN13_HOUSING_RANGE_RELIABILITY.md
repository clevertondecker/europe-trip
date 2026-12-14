# FIN13 — Auditoria de confiabilidade de moradia

## Escopo e proveniência
Base inicial: 0422eefe7adc481ee13720c7e4b8563fda3720fb (FIN12B/UX146 integrados).
Consulta pública em 13/12/2026. Casal, imóvel inteiro mobiliado, quarto separado, cozinha e banheiro privados; espaço de trabalho e internet não verificados quando ausentes. Viagem pública de teste: 15 dias Itália, 30–50 dias França, 29/34/39/44/49 noites na base. Não é o roteiro privado nem uma reserva garantida.

## Inventário
Contagens brutas dos catálogos: 56 → 68 candidatos; 75 ofertas mensais (uma reconferida); 25 indicadores de mercado; 3 tarifas sazonais e 9 alternativas de substituição; zero cotações integrais confirmadas. Não somar categorias como imóveis distintos: há aliases, fontes do mesmo operador e escopos diferentes. As 31 referências italianas permanecem fora desta revisão de preços franceses.

| Base | Candidatos | Mensais | Tarifas sazonais | Alternativas |
|---|---:|---:|---:|---:|
| Colmar | 12 | 4 | 1 | 2 |
| Sélestat | 14 | 2 | 1 | 2 |
| Strasbourg | 8 | 12 | 0 | 2 |
| Mulhouse | 8 | 7 | 0 | 1 |
| Metz | 9 | 4 | 0 | 2 |
| Saverne | 7 | 2 | 0 | 0 |

Os demais registros continuam no catálogo. Os 12 novos candidatos não são 12 amostras mensais comparáveis. A meta desejável de 10–15 imóveis qualificados por finalista não está atingida; não aumentar artificialmente o conjunto por anúncios incompletos. A matriz FIN13 registra os grupos efetivamente elegíveis por duração, identificadores e inclusões.

## Pesquisa incremental
- Metz: Edgarez-vous e Le Petit Clément; Colmar: Alsalori e Colmar Sweet Home; Mulhouse: Jadore. Tarifas publicadas de duração variável, sem confirmação de vigência, encargos e adequação integral para as datas.
- Airbnb Colmar, 23/09–11/11/2027, duas pessoas: 52953248 EUR 1870/mês; 47127014 EUR 1409/mês sem quarto separado demonstrado; variante duplex EUR 2814/mês, mesmo identificador principal (não duplicar). Não multiplicar o preço mensal exibido por noites nem afirmar total integral. Estúdio 49490841 excluído.
- Sélestat Roots: EUR 560/semana baixa estação e EUR 1000 alta estação, sem calendário aplicável ao outono comprovado. Strasbourg Martine's Ôm: EUR 350–910/semana e EUR 70–150/noite; ocupação, suplementos e datas insuficientes. Mulhouse Innov-Home 1310: EUR 310/390/410, semana profissional domingo à noite–sexta ao meio-dia, fins de semana intermediários sob condições; não assumir sete noites. 5473 sem preço. Strasbourg MorningCroissant 33933 EUR 1500/mês: modalidade contratual e caução contraditórias; candidato contextual.
- Strasbourg [33536](https://www.morningcroissant.fr/appartement/2-pieces-a-300m-de-la-cathedrale-33536): EUR 1600 + 50 por mês, água e internet incluídas; eletricidade e aquecimento excluídos. Caução EUR 1600, 1 mês a ilimitado, taxas completas não confirmadas.
- Colmar [tabela comum dos Schwendi](https://www.gitescolmar.com/fran%C3%A7ais/tarifs-et-disponibilit%C3%A9s/): limpeza final, internet e enxoval incluídos para Bas e Haut. Limpeza adicional corrigida para zero; tributo e energia continuam desconhecidos/provisionados. Schwendala não admitido por dormitório aberto.
- Excluídos ou mantidos apenas contextuais: Metz Petit Barclay mínimo 3 meses; Strasbourg 35717 mínimo 3 meses e 24259 mínimo 9; Mulhouse 41676 capacidade 1; PAP 205810184 estúdio e tarifa de Natal; Saverne Écluse sem quarto fechado; Colmar Gîte d'Inès limpeza contraditória. Maison Barfusser 44996/44473 têm conflitos de duração/limpeza; 45041 tem eletricidade sujeita a limite de consumo. Não converter inclusão condicional em ilimitada.
- Fontes individuais, valores, composição e motivos constam dos registros de catálogo. Preço publicado, disponibilidade, contrato e reserva são estados distintos.

## Método e impacto
1. Para menos de cinco observações comparáveis, preservar mínimo/mediana/máximo observados; para substituição documental pequena, usar máximo observado, não vender como percentil populacional. Não misturar aluguel com despesas totais ou modalidades incompatíveis.
2. Na ausência de referência mais forte, admitir hipótese explícita de um mês pago quando 28–30 noites ficam até três dias aquém do mês civil contratual. Aplicar regras de elegibilidade, identidade e sobretaxa ao período pago; preservar datas da viagem, decisões manuais e ausência de confirmação.
3. Corrigir inclusões comprovadas sem zerar encargos desconhecidos; caução continua caixa recuperável, não despesa.
4. Manter o produtor financeiro canônico. A matriz verifica orçamento reconciliado, faixa ordenada, aluguel coerente com ledger e imutabilidade do plano. O replay de CI aplica a mesma fixture antes/depois e exige estabilidade das linhas não habitacionais. QA global e FIN12B passam a disparar quando o produtor ou os dois catálogos mudarem.

## Estado da validação
Resultados numéricos finais dependem do replay de CI no HEAD atualizado. Não declarar aprovação antecipadamente. QA comparativo anterior passou no commit 7825e4082f5952ca2423b47cdc2e0130294a5fc5; validações intermediárias foram canceladas por commits posteriores. Nenhuma alteração do roteiro privado, nenhum merge. Limitações de amostra, contrato e disponibilidade permanecem explícitas.

## Replay observado no HEAD 37f003e (CI 49183800899)
Os dois processos unittest concluíram os 25 casos cada. Os 50 registros JSON foram recuperados dos logs, pareados por base e duração; nenhuma linha fora de rent/housing_fees/utilities/covered_fees mudou. O agregador do workflow falhou por intercalação stdout/stderr do unittest (prefixo do nome do teste no primeiro registro e sufixo ok em registros subsequentes); corrigir separação dos streams e repetir o gate completo. QA global mobile Orçamento falhou na comparação de innerText após expansão/recolhimento: palavras idênticas, quebras de linha diferentes; comparar conteúdo semântico mantendo contagem, expansão, visibilidade e overflow. Os demais oito captures, QA comparison, QA FIN12B e Validate Streamlit app concluíram com sucesso no HEAD observado.

| Base | 49 noites provável | Conservador antes → depois | Amostra central |
|---|---:|---:|---:|
| Metz | 17811,99 | 26766,87 → 27774,31 | 2 |
| Strasbourg | 21985,74 | 30499,69 → 32510,65 | 3 |
| Sélestat | 21981,96 | 23763,47 → 24976,22 | 1 |
| Colmar | 22946,93 | 31081,81 → 30136,81 | 1 |
| Mulhouse | 26553,24 | 31518,90 → 31518,90 | 1 |

Valores BRL com EUR 6,3; sem caução. Metz/Mulhouse 29 noites ganharam referência condicional de mês integral, respectivamente provável 11415,60 e 16660,35, sem faixa documental comparável anterior. Colmar 29 noites continua 9882,35 parcial sem faixa, não comparar como total completo. Nenhuma amostra atingiu representatividade robusta. Resultados extraídos dos logs, ainda não equivalentes ao gate de replay aprovado. Não mergear.
