# Auditoria de decisão pós-DATA64 — REC / LOG / FIN

Base imutável da inspeção: 54cf7a476ac9e177013a95db9828198d68e53f2c. Objetivo: identificar resíduos que influenciam escolha da base, sem recriar motores, coletar dados, mudar pesos, orçamento ou plano oficial. Cesta pública REC12 de 13 destinos, cenário original e Paris imperdível. Não representa o plano privado nem a seleção ativa. Foco comparativo explícito: Colmar, Sélestat, Strasbourg, Mulhouse, Saint-Louis, Saverne e Metz; as 34 bases permanecem no diagnóstico de descoberta. AGENTS.md e política habitual respeitados.

## Inventário e reuso

| Contrato | PR | Parecer inicial |
|---|---|---|
| REC10 / REC12B / REC13A | #295 / #361 / #423 | Qualificação estrita, proximidade gradual, descoberta com lacunas e escopo confirmado já existem. |
| REC11A/B/C | #308 / #309 | Elegibilidade por finalidade e diagnóstico; não substituir evidência por pontuação. |
| DATA46B / DATA50A / DATA51A | #327 / #373 / #396 | Viés de cobertura e suficiência integrada já auditados; rerodar sobre main, não criar nova matriz. |
| LOG01A/B / DATA51C3 / DATA64 | #343 / #344 / #399 / #445 | Resolução compartilhada, comparação direcional e sensibilidade já existem; revisar consumo, não pesquisar indiscriminadamente. |
| REC08/09 / LOG01D / UX135A/B / UX136BC | #290 / #291 / #349 / #350 / #351 / #405 | Economia e comparação orientada à decisão; não criar ranking composto. |
| FIN06C2 / FIN07A/B/C | #412 / #429 / #433 / #435 | Referências, estimativas fundamentadas e diagnóstico de rubricas faltantes; não confundir custo comparável de bases com orçamento adotado. |
| REC12D3 / REC12D4 | #366 / #367 | D3 mergeado; D4 ainda aberto, sem merge. Revisar necessidade e implementação real antes de abrir substituto. |

## Achados estáticos e hipóteses

1. **Restrição de Paris (requisito funcional a validar, não defeito do contrato atual).** REC10 qualify usa must_pending = must - assessed; must_long é diagnóstico; classify_signals não veta um destino obrigatório acima de 180 min isoladamente. REC13A é descoberta, nem mesmo lacuna obrigatória veta candidata forte. Paris imperdível não equivale a Paris em <=180 min. Preservar a categoria canônica e distinguir limite explícito de tempo (ida e retorno? critério a aprovar) e desconhecido de incompatível. DATA64 registra Saint-Louis 185/217, sem evidência nova. Medir impacto na cesta pública, não alterar prioridades ou filtros implicitamente.
2. **Granularidade da proximidade (trade-off).** proximity_units satura em 120 min; 30/60/90/120 têm crédito igual. A prioridade pondera cobertura e REC02 médias comparáveis, não a contribuição gradual REC10. REC13A ordena grupos por proximity_scope, assessed e assessed_weighted; lacunas não são imputadas, mas reduzem numerador de escopo. O grupo de descoberta não é ranking global. Comparar contagens cumulativas de ida e bilateral nas mesmas cestas e os dois denominadores de proximidade; não inferir motivo exato da escolha privada de Colmar.
3. **Detalhes de amostra ferroviária limitados a prefixo (bug de apresentação candidato a correção isolada).** practical_trip_comparison_model.direction, linha 121, só chama composed_rail_detail e emite sample_departure/arrival para IDs data53-gtfs-. Catálogo REC06 tem 295 composições ferroviárias, oito nesse prefixo; demais não necessariamente são selecionadas. Não declarar 287 regressões de runtime: medir apenas composições realmente selecionadas, usando o mesmo vínculo origem/destino/fonte/duração/semântica e qualificação. Alerta morning_return_sample também requer papel de retorno para não rotular ida matinal como retorno. Reutilizar contrato COMPOSED_KIND e validação compartilhada se confirmada necessidade; não duplicar parsing ou validar por prefixos. Testes de composição DATA63 selecionada, histórico anexado, amostra matinal de ida vs retorno, e efeito em fontes/UI.
4. **Fronteira econômica (não defeito demonstrado).** REC10 economics_included_in_qualification=false por contrato; REC08/UX136BC comparam rubricas equivalentes, hipóteses de moradia separadas das cotações. FIN07 compõe o orçamento efetivo com regras de adoção. Maior cobertura não autoriza escolha automática, subtotal parcial não é economia. Medir rubricas faltantes e escopo; não somar provisões ou criar score global.
5. **Capacidade e decisão (verificar antes de implementar).** DATA51C3 fornece aproximações, não prova de ida/volta operacional. DATA64 separa janelas nominais curtas. D3/D4 devem ser revistos em relação aos produtores e UI atuais; evitar duplicação de organizador ou comparação.

## Execução

Workflow dedicado somente diagnóstico: reutiliza tools.audit_rec13a_discovery e tools.audit_data51a_decision_readiness nos dois cenários. Um probe estreito usa recommend_bases + project_discovery + project_selected_logistics + project_economics sobre o mesmo escopo, em lotes de até cinco bases com Colmar em comum. Exporta parâmetros e denominadores, faixas cumulativas, Paris, cobertura e proveniência de composições realmente selecionadas e rubricas econômicas. Sem nova política. Resultados pendentes de CI; não declarar resultado privado, ranking robusto, suficiência econômica ou validação de 2027.

## Gate e proposta de sequência

Após execução, classificar achados por materialidade e verificar D3/D4; registrar resultados e review formal antes de qualquer merge. Se confirmado, primeiro corrigir exposição das composições no consumidor existente (sem alteração de qualificação). Em seguida, propor restrição de Paris explicitamente configurável, com estados atende/não atende/indeterminado, e teste de sensibilidade da proximidade sem mudança automática. Só alterar UX/economia se o diagnóstico demonstrar falha concreta de integração. Não aprovar mudança de pesos, adoção de base ou pesquisa externa por esta auditoria.

## Resultados medidos — execução 49038403003, HEAD 7fae7dc

Artefato 16644200866, ZIP SHA256 bc3f8905c52d8c1ca2caddd6a105e8ff1adfcbb05e1b68fd3f8df39d0ba70c1c verificado após download. consumer-probe.json ad72db0bc410e9d41391b93c69631cb56feef5d5c6fa11324df5c20dbda95416; discovery-original.json 665822858f179a0e889a2f49607e761b24e00150a691ce53351f281549cec896; discovery-paris.json 01c2d746069ad99dc04f762dc4cb9ae74828d6425f8930ccae0f45f7d19343b8; readiness-original.json 7705bdc8ffa82bf4e539e9354bc12de7d781b3bca06dfb4a269b60279bd96a51. Workflow específico success. Cenários anônimos, sem estado privado.

### Descoberta e proximidade

Em ambos os cenários: REC10 9 recomendadas, 2 promissoras, 16 insuficientes, 5 mistas, 2 baixas. REC13A: 6 recomendadas para investigação, 5 fortes, 0 promissoras, 9 alternativas, 5 indeterminadas, 9 baixas. 20 visíveis nos grupos prioritários; nenhuma mudança ao marcar Paris imperdível. 365/442 ocorrências avaliadas (inclui locais); 2 ocorrências obrigatórias pendentes.

| Base | Avaliados | Proximidade REC10 | Ida <=60/90/120/180 | Bilateral <=60/90/120/180 | Paris ida/retorno min |
|---|---:|---:|---|---|---|
| Colmar | 13/13 | 69,49% | 5/5/7/9 | 3/4/5/7 | 139/145 |
| Strasbourg | 13/13 | 69,23% | 2/4/8/8 | 2/4/7/8 | 103/105 |
| Mulhouse | 13/13 | 69,10% | 5/6/6/11 | 4/5/6/10 | 162/179 |
| Sélestat | 13/13 | 67,44% | 6/7/8/9 | 5/7/7/9 | 134/166 |
| Saint-Louis | 12/13 | 68,33% | 4/6/7/10 | 3/5/6/8 | 185/217 |
| Saverne | 13/13 | 57,69% | 1/3/5/9 | 1/2/3/6 | 137/165 |
| Metz | 13/13 | 54,62% | 0/2/4/9 | 0/2/4/6 | 83/90 |

Faixas excluem locais (12 destinos não locais em Colmar e Strasbourg, 13 nas demais), enquanto a proximidade REC10 inclui local como crédito integral e usa todos os 13 destinos. Bilateral nesta tabela exige duas direções classificadas, não comprova comparabilidade semântica, janela ou operação. Não interpretar como ranking ou denominadores iguais nas comparações com local.

Colmar vem antes de Sélestat no grupo REC13A (542 vs 526 unidades de 780); Sélestat tem 7 destinos bilaterais <=90 contra 4 de Colmar, mesmo excluindo o destino local de Colmar. Colmar mantém acesso local e outros trade-offs. A saturação de 120 min explica por que quantidade de passeios muito próximos e proximidade editorial podem divergir, sem demonstrar que os pesos estejam errados. Antes de alterar a política, apresentar faixas explícitas incluindo <=90, escopo/local e análise de sensibilidade. Saint-Louis continua REC10 recommended, REC13A strong, com Paris obrigatório e 185/217 min; falta uma restrição independente se o limite de 3 h for realmente eliminatório. Não reclassificar automaticamente o motor.

### Bug confirmado no consumidor logístico

Probe no mesmo escopo apontou 36 ocorrências direcionais classificadas com correspondência de par/URL/minutos/tipo e sem rail_composition: 31 retornos e 5 idas. Prefixos: DATA51C1 17, DATA54 6, DATA55 4, DATA52 4, DATA60 2, IDs legados de Sélestat/Saint-Louis/Saverne 1 cada. Cinco retornos têm saída antes de meio-dia: Amsterdam→Sélestat/Strasbourg/Mulhouse/Saverne às 10:10 e Freiburg→Sélestat às 06:36. A ocorrência é por papel/base/destino, não 36 viagens distintas ou 36 novas admissões. A correspondência replica o gate de enriquecimento atual, não prova de operação. Mesmo resultado nos dois cenários, não somar 72. Corrigir em PR separado o gate por tipo de composição validado e a direção do alerta matinal, com testes de exatidão/proveniência e sem modificar duração ou classificação.

### Economia e suficiência

DATA51A: 284/340 requisitos documentais atendidos; 56 pendentes (22 rotas, 16 moradia, 11 remoto, 7 custo diário). Oito bases com triagem mínima completa; comparação formal não autorizada pelo gate. No recorte: Colmar 3 referências de moradia, Strasbourg 10, Mulhouse 4, Metz 2; Sélestat, Saverne e Saint-Louis 0 no critério específico de preço/janela da triagem. Sélestat e Saverne também pendentes em custo diário e trabalho remoto; Saint-Louis pendente em moradia. Contagem não é número de imóveis disponíveis, nem ausência de anúncios em outros catálogos.

Probe REC08 documental estrito (janela padrão de 59 noites, visitas hipotéticas, sem plano) retorna todas as oito rubricas integrais desconhecidas nas sete bases, nenhuma faixa work-ready. Não equivale a orçamento FIN07 ou ausência de estimativas: DATA47E admite premissas e amostras qualificadas explicitamente. A segunda execução acrescenta o cenário padrão de apresentação (sem escolha de imóvel, sem entrada manual, funções reais do consumidor) e faixas de amostra; não faz adoção e não afirma custo total. O cenário privado real poderá ter datas e custos diferentes.

### REC12D2/D3/D4 — necessidade real

Arquivos alterados de #365, #366 e #367 confirmam que cada PR contém apenas seu respectivo prompt. #366 foi mergeado, mas não implementou painel de capacidade. #365 e #367 seguem abertos. REC12C já exibe hipóteses de agrupamento, entrada/trechos/retorno e viagens individuais em leitura; UX48 tem available_weekends, eligible_weekends e planning_constraints para organização; DATA51C3/UX136BC já integram comparação direcional e síntese econômica. Não criar segundo agendador.

Auditoria REC12D1 atual: 204 ocorrências de grupo/estratégia, 98 sem lacunas documentais, 49 completamente selecionadas/recuperadas; 106 missing_or_unusable, 49 context_only, 47 semantic_review_required, 2 local_access_unknown. Gate D2: 32 candidatos a revisão semântica conjunta, recomendação semantic_pilot_only, assessment not_performed, implementation_authorized=false. Não somar tempos incompatíveis, nem declarar ganho de agrupamento. D2 fica condicionado a piloto se necessário; D3 permanece residual de capacidade pré-escolha, com UX48 reutilizado e premissas explícitas; D4 amplamente sobreposto pela comparação atual, revisar/encerrar proposta antiga após concordância do mantenedor. Nenhum PR antigo foi fechado por esta auditoria.

### Ordem proposta

P1 de apresentação: corrigir enriquecimento de composição e alerta de retorno (bug medido). P1 de requisito: limite de deslocamento explícito, separado do interesse, com estado indeterminado se faltar referência e sem impor filtro invisível. P2 de decisão: mostrar contagem <=60/90/120/180 e local com a mesma cesta e sem alterar pesos até revisão de sensibilidade; testar caso Colmar/Sélestat. P2 econômico: validar diferença entre cenário estimativo DATA47E e rubricas integrais, focar pesquisa de moradia/rotina apenas para finalistas reais. D2/D3/D4 não são pré-requisitos dessa correção; rever valor após seleção. Não realizar novas coletas nesta auditoria.

## Fechamento da medição econômica — execução 49038648923

HEAD c1b9e3d16ecb79868c10c78a6273bf094fb635cf; artefato 16643662362, ZIP SHA256 4c98a468a5fe45913800accbd4f470d93236e31b5490d114d777f0c135e2c815; consumer-probe.json e5a511ad232b67666cb5b9e5dc14192c4b70a40378055d5ef36b81088a5d2e69; readiness-original.json 2a4f406d71a64a50d6526094b16e99746444183358ed6fc7b8b4fe56f3fe4509; readiness-paris.json b7e61b23881307a7bbbba778f0ad55a193fad58c60288cd7cea050a5142f4f2d. ZIP recuperado, hashes conferidos e teste de integridade aprovado. Discovery original/Paris preservam hashes anteriores. Reproduz as 36 ocorrências (31 retornos, cinco idas, cinco retornos matinais), sem duplicar cenários.

Cenário público padrão de 59 noites, equilibrado, casal, sem aluguel escolhido, sem premissa manual adicional. A mesma função _calculate_stay_report da interface e stay_scenario_summary preservam nulidade. Em ambos os lotes, apenas supermercado e jantar são compartilhados: EUR 2.115,22 por base; valor idêntico decorre de hipóteses comuns, não de equivalência de custo de vida. Nenhum total hipotético integral e nenhum aluguel adotado. As referências urbanas abaixo não integram o subtotal comum dos lotes, pois faltam referências nas demais bases.

| Base | Amostras de moradia elegíveis FIN02/DATA47E | Faixa amostral EUR/mês | Transporte urbano EUR/59 noites |
|---|---:|---|---:|
| Colmar | 1 | 1.180 | 204 |
| Sélestat | 0 | — | — |
| Strasbourg | 9 | 805–1.800 | 336 |
| Mulhouse | 4 | 620–1.500 | 282 |
| Saint-Louis | 0 | — | — |
| Saverne | 0 | — | — |
| Metz | 2 | 990–1.700 | 275,40 |

As faixas são amostras históricas qualificadas para estimativa, não média, disponibilidade ou preço final; não equivalem às contagens DATA51A. Todas as bases têm pendências de aluguel, taxas, contas/internet e passeios no cenário padrão. Sélestat, Saverne e Saint-Louis também não têm transporte urbano quantificado nele. Ausência não é zero. O cenário não reproduz a janela privada de 2027 nem valida a projeção FIN07 adotada. A seleção explícita de moradia e as premissas permanecem necessárias; não há evidência de defeito aritmético nesta auditoria. Priorizar pesquisa focal de moradia/rotina somente após shortlist, sem reabrir coleta ampla. O limite de Paris e a granularidade de proximidade continuam propostas sujeitas à aprovação, não correções de uma regra originalmente errada. Primeiro encaminhamento técnico: correção isolada do enriquecimento ferroviário (sem alterar o motor). Nenhuma alteração produtiva ou fechamento dos PRs antigos nesta auditoria.
