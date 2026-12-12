# FIN08 — Evidências econômicas das finalistas, sem nova arquitetura

Atue como Staff Software Engineer pragmático em Python, Streamlit e qualidade de dados financeiros. Main do review 54cf7a4; atualizar antes de executar. #446 é diagnóstico. Independente de LOG03A/REC14A/REC14B quando 2–5 finalistas e janela de estadia estiverem definidas pelo mantenedor. Não escolher finalistas automaticamente; se não houver shortlist, solicitar somente essa decisão. Respeitar AGENTS.md e política habitual.

## Problema e gate
#446: cenário público de 59 noites, casal, sem adoção de aluguel, EUR 2.115,22 comuns apenas em supermercado/jantar; nenhuma das sete bases tem total integral. DATA47E/FIN02: Strasbourg 9 amostras, Mulhouse 4, Metz 2, Colmar 1, Sélestat/Saverne/Saint-Louis 0; não equivalem a disponibilidade em 2027. Não há erro aritmético demonstrado. Investigar lacunas que podem inverter escolha, não completar catálogo ou produzir outro motor.

## Reuso obrigatório e escopo
Revisar REC08/09, DATA47E, FIN02, FIN06/07 e HOUSING01. Reusar project_economics, scenario_housing_options, housing_sample_sensitivity, stay_scenario_summary, housing_finance_model.monthly_finance_rows e housing_finance_options, project_comparison_economics e UX136BC. O fluxo distingue:
1. Pesquisa: evidência no catálogo validado, sem escolha automática.
2. Comparação: mesmas rubricas, janela, unidade casal, moeda e condições; diferenças de subtotal parcial não demonstram menor custo total.
3. Simulação: premissas explicitamente identificadas, sem transformar hipótese em observação.
4. Adoção: FIN06B/FIN07 e financial_adoption_model, somente ação explícita; nenhuma alteração silenciosa do plano/orçamento.

## Pesquisa focal
Confirmar período e necessidades da temporada, distintos da lua de mel. Apartamento inteiro e privativo (obrigatório, não quarto compartilhado), capacidade para casal, ao menos um quarto, cozinha, internet, condições de trabalho remoto simultâneo para duas pessoas e conforto de longa duração. Reusar referências existentes e candidatos preliminares antes de pesquisar. monthly_finance_rows já exige private_entire_unit true, furnished e capacidade >=2, mas qualificação financeira não demonstra disponibilidade, internet ou postos de trabalho; manter distinção, não promover acomodação incerta a adequada.
- Priorizar moradia quando material: datas/estadia mínima e máxima, unidade, preço e base de cobrança, aluguel, taxas, utilidades, internet, caução separada, capacidade, cozinha e espaços de trabalho; fonte/data e identidade deduplicada. Distinguir verificado, declarado, incerto e incompatível. Excluir do conjunto adequado unidade não privativa; candidato incerto só como pesquisa pendente, nunca cotação. Não inferir duas estações de trabalho a partir de uma mesa. Reusar contrato DATA26A/FIN02 sem relaxar critérios.
- Rotina: supermercado, alimentação, transporte urbano. Passeios: custos relevantes da cesta real, ida e retorno sem simetria inferida, unidade por pessoa/casal, descontos condicionais, última milha, ingressos e pernoites se necessários. Manter custos não quantificados como pendentes, não zero. Preço histórico ou anunciado não é cotação de 2027.
- Lote inicial pequeno: até cinco anúncios distintos e três fontes complementares por finalista como teto, não meta; só pesquisar lacuna material. Reusar fontes já existentes; não varrer 34 bases nem reabrir coleta ampla de tempos. Parar antes do teto se a decisão ficar razoavelmente sustentada; registrar o que resta incerto.
- Código somente se houver limitação concreta reproduzível. Preferir dados e correção pontual nos produtores/UI existentes; sem novo ledger, tabela financeira paralela, score econômico, mecanismo de cenários ou nova jornada. Se já atende, não mudar código.

## Aceite proporcional
Relatório curto por finalista com faixa amostral/hipóteses e rubricas comparáveis, diferença econômica e pendências que podem inverter a decisão; alternativas recusadas por requisito privativo/trabalho ou condição incerta. Nenhuma promessa de disponibilidade. Validar identidade, prazo, fontes, moedas, cobrança, caução, utilidades, duplicação, nulidade e adoção explícita com testes existentes e regressões dirigidas à mudança. Comparação 2–5 bases e paridade FIN07 quando pertinente; AppTest/visual QA apenas se alterar interface e benchmark se alterar caminho de cálculo. Review dos dados/código e CI regular. Se não houver evidências suficientes, manter estimativas/pendências honestas; não adiar escolha só para completar catálogo. Aguardar aprovação de execução e não mergear automaticamente.
