# FIN11C — Auditoria financeira integrada

## Escopo e estado inicial — 13/12/2026
Mantenedor pediu iniciar C antes de A. Main 9166843ce13235b25e5f427262b58374104d2920 inclui FIN11B #460 (35caf19), UX140 e UX141 #462. Revisado delta UX141: alteração em apresentação e texto de ação do dashboard, sem mudança demonstrada no cálculo. FIN11A #459 ainda em draft, HEAD db62916, somente proposta; não incorporada, encerrada ou cancelada. Auditoria do estado atual, não encerramento integral FIN11. Não presumir que A trouxe preços. Não alterar roteiro privado, produtor ou catálogo. 

## Baseline observado
CI FIN11B 49135747717, HEAD 3cccdf5, 2759 testes e QA visual aprovados. Colmar, 15 dias Itália, grupo Interlaken (2 noites) + Lauterbrunnen/Wengen, EUR6,30/CHF7,10. Cenários sintéticos.
| Total | Noites França | Subtotal 20 férias | Recomendação 20 | Subtotal 30 férias | Recomendação 30 | Caução conhecida |
|---:|---:|---:|---:|---:|---:|---:|
|45|29|83.296,74|83.722,74|85.846,84|86.272,84|Desconhecida|
|50|34|100.957,46|106.521,49|103.507,58|109.071,61|11.970,00|
|55|39|102.683,34|108.532,94|105.233,45|111.083,05|11.970,00|
|60|44|104.544,43|111.353,28|107.094,55|113.903,40|11.970,00|
|65|49|106.068,04|115.628,92|108.618,22|118.179,10|11.970,00|

Recomendação antes da caução. 30 férias: caixa com caução conhecida 121.041,61 /123.053,05 /125.873,40 /130.149,10 para 50/55/60/65; 45 desconhecido. Todos 50–65 excedem R$100 mil de recomendação nesse cenário; 45 abaixo de R$90 mil aritmeticamente, mas aluguel histórico parcial R$5.468,50, taxas e caução desconhecidas. Nenhuma duração demonstra viabilidade integral de R$80/90/100 mil. Salto 45→50 vem de mudança de cobertura, não economia real. Diferença 50→65 com 30 férias = R$5.110,64 subtotal, R$9.107,49 recomendação; mesmo imóvel, dois períodos mensais hipotéticos, não cotação. Férias 20 vs 30 mudam consumo, não hospedagem.

## Lacunas
- Moradia: fallback histórico 45 dias; 50–65 aluguel individual de dois períodos arredondados; taxas/contas estimadas. Airbnb 5 cidades, 0 totais integrais qualificados. Não usar preço mensal como total. Caução separada.
- Itália: Roma tabela 2027, Maiori 2026, Nápoles condições parciais; preservar conforto e contingência. 
- Aéreo R$16.920 e seguro/taxas R$2.200 são provisões, sem cotação integral aplicável. 
- Turismo: grupo CHF420 hotel indicativo + CHF95,20 quatro trechos publicados, R$3.657,92 conhecidos; sentidos Colmar↔Interlaken pendentes. Ingressos/última milha conforme seleção. FIN11A não executada. Não inferir economia por agrupamento.
- Residual zero de passeios não comprova cobertura; stress controlado reduz provisão abaixo de custos conhecidos, sem inventar tarifa, para testar aviso vigente.

## Replay instrumental
`python -m unittest tests.test_fin11c_integrated_audit -v`
Dez cenários Colmar 45/50/55/60/65 × 20/30 férias, comparação duração vs produtor direto; cinco bases com cesta comum Obernai/Basel/Interlaken sem grupo, 65 dias/30 férias. Coortes diferentes, não comparar diretamente. Logs FIN11C_REPLAY incluem ledger, origens, envelope, subtotais por grupo/destino, pendências, FX, caixa e headroom aritmético 80/90/100 mil. Não classificar cidades por subtotal parcial. FIN11C_ZERO_RESIDUAL demonstra risco residual. Testes existentes FIN10B já cobrem paridade simulação/atual e estratégias; FIN09D cobre precedência e reserva; rodar CI integral e QA UX140/141 pertinentes. Resultados do HEAD inicial observados abaixo; validação do HEAD corrigido ainda pendente. Sem merge automático; conclusão integral depende de FIN11A ou dispensa explícita e lacunas materiais documentadas.

## Resultados observados — HEAD 8ff72d8

[CI 49137204540](https://github.com/clevertondecker/europe-trip/actions/runs/49137204540) e [QA 49137204525](https://github.com/clevertondecker/europe-trip/actions/runs/49137204525) concluídos com sucesso. Os 15 registros FIN11C_REPLAY e o FIN11C_ZERO_RESIDUAL foram extraídos do job 151153613944. Valores abaixo em BRL, não são replays do HEAD corrigido. As dez durações reproduzem os subtotais e recomendações FIN11B da tabela anterior, sem delta observado nesses campos; FIN11A continua ausente.

### Cesta comum: 65 dias, 30 férias, 15 Itália

| Base | Ledger | Econômico | Provável | Recomendação antes da caução | Caução conhecida | Caixa conhecido | Trechos com preço / 6 | Passeios precificados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sélestat | 103457,34 | 90585,63 | 95073,06 | 108834,66 | 1890,00 | 110724,66 | 0/6 | 0,00 |
| Colmar | 104960,30 | 87055,08 | 96122,42 | 116558,25 | 11970,00 | 128528,25 | 2/6 | 453,60 |
| Metz | 99467,20 | 82834,33 | 91082,92 | 112338,75 | 6300,00 | 118638,75 | 0/6 | 0,00 |
| Strasbourg | 104733,06 | 85652,64 | 95907,78 | 116722,68 | 7497,00 | 124219,68 | 3/6 | 441,00 |
| Mulhouse | 109449,39 | 91408,47 | 100964,31 | 118230,92 | 3150,00 | 121380,92 | 2/6 | 100,80 |

A cesta contém Obernai, Basel e Interlaken, sem grupo; apenas a atração Basel Münster selecionada, ingresso documentado com preço zero. As outras duas cidades ainda têm atividades a definir. O denominador seis conta somente ida e retorno interurbanos para três destinos, não ingressos, hotel ou última milha. Nenhuma cobertura integral; zero nos passeios não significa viagem gratuita. Não ordenar cidades pelo total parcial nem atribuir diferença de recomendação exclusivamente à moradia. Nenhuma recomendação desta coorte fica abaixo de R$100 mil. Moradia (aluguel + taxas + contas contabilizadas): Sélestat 21981,96; Colmar 22946,93; Metz 17811,99; Strasbourg 21985,74; Mulhouse 26553,24. São valores de planejamento, não cotações completas equivalentes. Ausência de linha de contas por não aplicabilidade não é confirmação de preço integral.

### Duração — Colmar com grupo Alpes, 30 férias

| Dias | Econômico | Provável | Recomendação | Caixa com caução conhecida |
|---:|---:|---:|---:|---:|
|45|70837,59|74545,89|86272,84|Desconhecido|
|50|83238,39|92206,63|109071,61|121041,61|
|55|84789,19|93932,50|111083,05|123053,05|
|60|86475,34|95793,60|113903,40|125873,40|
|65|87823,93|97317,27|118179,10|130149,10|

A redução de 65 para 50 dias reduz a recomendação em R$9.107,49 nesta hipótese; 45 dias tem fallback de aluguel não comparável. O provável não inclui todas as despesas desconhecidas. Não confundir duração total com dias na França. Para preservar conforto italiano, investigar primeiro hospedagem francesa e seleção/agrupamento de passeios internacionais, sem presumir economia nos trechos sem preço. O replay com grupo tem R$4.111,52 em passeios contabilizados (R$453,60 Basel e R$3.657,92 grupo Alpes); ida/retorno Colmar–Interlaken permanecem pendentes. Stress controlado: provisão R$2.055,76, despesas conhecidas R$4.111,52, complemento zero e aviso de lacunas preservado. Não há cobertura integral implícita.

### Correções do review estático

- Cesta comparável: validar cinco bases, destinos e IDs de atrações; registrar cada direção e ingresso, distinguir ausência de preço, não aplicabilidade e gratuidade documentada; manter atividades não selecionadas e complementos sem quantidade à parte.
- Paridade: comparar linhas e detalhes do produtor direto e da comparação de duração, reforçar teste existente de Simulações por valor de cada rubrica e escopo de passeios; rótulos de apresentação podem divergir.
- Evidência: registrar linhas e referências existentes completas, preservando quantidade, unidade, fonte e validade quando presentes. Não inventar metadados ausentes.
- Remover obrigação genérica de complete=False do bridge; conservar no teste específico de lacunas. Hoje o produtor retorna False por contrato.

Validação dos ajustes e consolidação com FIN11A continuam pendentes. Não aprovar merge apenas pelo sucesso do HEAD anterior.


## Ampliação aprovada pelo mantenedor — elegibilidade para planejamento

Não exigir dois escritórios: uma mesa/bancada confortável para duas pessoas simultaneamente é suficiente; duas estações independentes são opcionais. Espaço/ergonomia e velocidade não confirmados são pendências de contratação, não veto automático ao preço. Inadequação comprovada, estúdio sem quarto separado, unidade compartilhada ou falta de banheiro/cozinha privativos exigidos excluem a referência. Manter validação de datas, identidade, moeda, casal e decomposição reconciliada.

Reutilizar DATA26A candidates com observações de preço mensal datadas, sem promover a quotes, disponibilidade ou condições confirmadas. FIN02 e referências mais fortes conservam precedência; somente na ausência de referência mais forte e sem empate de candidatos, o produtor de estadia pode considerar um único preço mensal exibido para janela exata de até um período mensal (máximo 30 noites), como proxy parcial, não total da estadia. Taxas exibidas já incluídas; outras taxas/contas e caução continuam desconhecidas. Preço BRL não reconvertido. Sem multiplicação ou prorrata para períodos maiores sem regra demonstrada. Sem nova faixa arbitrária; envelope sinaliza a limitação.

Observações reutilizadas: Colmar 29 noites R$9.882,35; Sélestat 29 noites R$9.810,26; Strasbourg 29 noites R$13.072,17. Colmar 34 noites R$10.360,03 permanece contextual; outros valores rejeitados na FIN11B continuam rejeitados. Para Colmar 29 noites, a alteração esperada isolada da rubrica histórica R$5.468,50 é +R$4.413,85 antes de eventuais efeitos de conciliação; confirmar nos replays. Não comparar orçamento total de 29/34 noites como custo marginal do mesmo imóvel. Nenhuma mudança de preço confirmada para 34–49 noites, nem para Itália. Próxima validação: CI integral, replays comparáveis antes/depois e revisão formal; FIN11A ainda pendente.
