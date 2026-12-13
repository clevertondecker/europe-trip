# FIN11B — Auditoria das grandes despesas

## Etapa A.1 — diagnóstico inicial, 13/12/2026
Base funcional f1d48e8; proposta revisada fdb3cdf. Somente fixtures públicas; nenhuma consulta ou modificação de roteiro privado, nenhuma alteração de preço/produtor neste commit.

### Baseline já observado (CI FIN10B, run 49127903853, HEAD fa29132)
Colmar, 15 dias Itália, 20 dias de férias totais, grupo temporário Interlaken duas noites, EUR6,30/CHF7,10.
| Total | França/noites | Subtotal | Recomendação antes da caução | Caução |
|---:|---:|---:|---:|---:|
|45|30/29|83.296,74|83.722,74|Desconhecida|
|50|35/34|100.957,46|106.521,49|11.970,00|
|65|50/49|106.068,04|115.628,92|11.970,00|
Delta 45→50 = R$17.660,72; 50→65 = R$5.110,58. Não comparar como economia de mercado antes de explicar as rubricas. Recomendação não inclui automaticamente caução.

### Evidência estática encontrada (ainda não é decomposição observada)
- Janela começa 23/09/2027 (fixture 08/09 +15 dias); 29 noites terminam 22/10, 34 em 27/10, 39 em 01/11, 44 em 06/11, 49 em 11/11. `monthly_reference_terms` usa mínimo por mês de calendário; 29 noites não atingem 23/10, 34 atingem. `planning_housing_groups` arredonda cobrança mensal por períodos iniciados como hipótese conservadora, não regra contratual. A janela de 34 e 49 noites pode usar 2 meses inteiros; não extrapolar preço de 29 noites de um anúncio com mínimo de 1 mês.
- `seasonal_housing_context` só admite uma única faixa publicada para toda a janela. PAP Colmar 208701124 (data/housing_seasonal_tariffs_2027.json, consulta 12/12, https://www.papvacances.fr/annonce/location-gite-colmar-68000-r208701124) muda em 25/09: €700/semana, €100/noite, mínimo 7 antes; €490/semana, €80/noite, mínimo 3 depois. Todas as janelas sintéticas atravessam a mudança; duas noites na primeira faixa não provam aceitação de uma estadia contínua tarifada em duas faixas. Não relaxar seletor nem combinar as faixas sem confirmar condições.
- DATA26A Colmar (data/housing_quote_observations_2027.json): 45779 Alsace Chic €1080 anunciado +€100/mês curta duração REC06, mínimo 1 mês, água/internet incluídas, energia/aquecimento excluídos, caução €1900, um posto descrito, segundo não confirmado. 45245 €800, mínimo 1 mês, contas anunciadas incluídas, caução desconhecida; layout e termos variam entre versões, dois postos não comprovados. 34077 studio/unidade-tipo e 21368 unidade-tipo/internet desconhecida não são equivalentes qualificados. Conferir registros projetados e aliases; não inferir vencedor apenas do preço bruto.
- `_housing`: prioriza cotação estruturada exata; sem ela usa referência de planejamento sazonal/agrupada; mensal individual exige mês exato; ausência/empate pode retornar unknown, `researched_stay_estimate` permite fallback histórico francês. Hipótese a confirmar: mudança do fallback para aluguel de dois períodos + encargos em 50 dias, não aumento proporcional do mesmo imóvel. Verificar razão real, inclusive possíveis filtros/desempates.
- Snapshot data/trip.json: passagens casal 16.620/16.920; seguro e taxas 1.950/2.200 (60k/70k históricos). Referências secundárias de seguros 90 dias e SafetyWing 28 dias não comprovam cotação completa para 45–65 dias. Nenhuma substituição nesta etapa.

### Replay instrumental
`python -m unittest tests.test_fin11b_duration_audit -v`
Mesmo grupo e cesta FIN10B; 45/50/55/60/65 para 20 férias (baseline) e 30 férias (principal, instalação incluída). FIN11B_LEDGER registra rubricas, origem, cobertura, períodos, subtotal, recomendação antes da caução, caução e caixa com caução conhecida. FIN11B_DELTA reconcilia diferença centavo a centavo (None só usado como ausência de parcela no delta; desconhecidos listados). FIN11B_HOUSING registra termos e grupos reais, seleção, proveniência, fallback, faixa sazonal, taxas e utilidades. Não congela preços; invariantes de reconciliação e ausência de mutação. Usar resultados CI para confirmar diagnóstico, antes de pesquisar/corrigir. **Resultados do novo teste pendentes; a inspeção estática não confirma a decomposição.**

Próximo gate: registrar logs observados e explicar 45→50, identificar se há bug ou lacuna de dados. Depois pesquisa focal, priorizando Colmar 29/34 noites, sem repetir toda a FIN08; Itália, voos e seguro ainda não pesquisados nesta rodada.
