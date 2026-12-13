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
Dez cenários Colmar 45/50/55/60/65 × 20/30 férias, comparação duração vs produtor direto; cinco bases com cesta comum Obernai/Basel/Interlaken sem grupo, 65 dias/30 férias. Coortes diferentes, não comparar diretamente. Logs FIN11C_REPLAY incluem ledger, origens, envelope, subtotais por grupo/destino, pendências, FX, caixa e headroom aritmético 80/90/100 mil. Não classificar cidades por subtotal parcial. FIN11C_ZERO_RESIDUAL demonstra risco residual. Testes existentes FIN10B já cobrem paridade simulação/atual e estratégias; FIN09D cobre precedência e reserva; rodar CI integral e QA UX140/141 pertinentes. **Resultados novos pendentes.** Próximo passo: interpretar logs, consolidar cinco bases e revisar cobertura por ocorrência, confirmar paridade também no novo HEAD. Sem merge automático; conclusão integral depende de FIN11A ou dispensa explícita e lacunas materiais documentadas.
