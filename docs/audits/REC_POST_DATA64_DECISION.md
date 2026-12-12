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


## Review arquitetural final — 12/12/2026 (main 54cf7a4)

**Simplificar e encerrar a auditoria.** Os dois workflows do HEAD 1c6966c passaram (49038789068 e 49038789091). Não manter workflow especializado permanente para uma investigação pontual. O script exato de reprodução já executado é preservado abaixo; usa ferramentas existentes, sem novos módulos produtivos ou CI próprio. O histórico de Git mantém o workflow e os artefatos originais identificados. Reexecutar sob demanda na revisão da LOG03A, não em todo PR. A CI regular e os testes proporcionais de cada correção permanecem obrigatórios.

### Confirmação da proveniência

Cruzamento do consumer-probe.json do artefato 16643662362 com sufficiency.json do DATA64 (16642809579): 36/36 ocorrências têm proveniência selecionada rec06_rail_reference, qualified ou projection_qualified true, duração e data da amostra coincidentes. A tupla ordenada por composition_id [id,origem,destino,URL,minutos,duration_kind,data,estação origem,estação destino] tem SHA256 fa4fba5096ec65ff443ce8d327e9b9fa487d8ba9dcdb0f9cc4df95c0c2c36974 tanto na projeção selecionada quanto nos 36 registros oficiais do catálogo REC06 em main 54cf7a4 (JSON compacto UTF-8, sem escape ASCII). São 31 retornos e 5 idas, 5 retornos matinais, sem dupla contagem dos cenários. No consumidor atual, selected_provenance e _candidate_reference/recover_directed_references já distinguem seleção; não criar outra camada de validação. A LOG03A ainda deve verificar o vínculo no caminho real e testar colisões; a conferência não valida operação 2027.

### Decisão de produto, defeito e lacunas

- Defeito concreto: detalhe ferroviário condicionado ao prefixo DATA53 e alerta matinal sem papel explícito; corrigir #447. Não mexer em duração/qualificação.
- Decisão de produto: Paris imperdível não é teto de deslocamento. #448 só filtro de sessão, um destino e um limite, caso filtros existentes não atendam. Não alterar REC10/REC13A.
- Apresentação: #449 reorganizar distribuição existente (practical_trip_comparison_ui.distribution, distribution_html, _profile; ux136d_summary_presentation.logistics_facts; rec09_base_fit_ui.render_decision_summary), sem alterar fórmula/ordem. Auditoria offline já tem proximity_sensitivity; não investir em experimentos adicionais sem evidência de decisão prejudicada.
- Lacuna de dados: #450 reaproveitar FIN02/REC08/DATA47E/FIN07; duas a cinco finalistas confirmadas, apartamento inteiro privativo e condições para trabalho de duas pessoas. Não aguardar REC14 se a shortlist já estiver definida. Não criar nova arquitetura financeira. Dados de moradia, rotina e passeios que podem inverter a escolha têm prioridade; lacunas não materiais ficam pendentes.
- #365 adiar: gate D2 semantic_pilot_only, sem autorização de implementação. #366 é documento mergeado; capacidade residual só se mudar escolha, ou incorporar ao Organizar/UX48 (available_weekends, planning_constraints, eligible_weekends), sem novo painel pré-escolha. #367 recomendar cancelamento: DATA51C3/UX136BC/D e REC08/09 já compõem comparação. #287 adiar: base_scenario_store.make_scenario (exploratory_only), scenario_comparison_model e private_city_studies atendem estudos, não dois TripPlans completos; reativar só por necessidade independente. Não fechar PRs automaticamente.

### Fluxo e condição de parada

Lista de desejos → Descobrir → Minha comparação (Resumo/Logística/Custos/Rotina) → confirmar base → Organizar → revisar/salvar/orçamento. Preservar esta jornada. Corrigir LOG03A primeiro; em paralelo FIN08 quando shortlist definida. REC14A e REC14B são independentes entre si e de LOG03A salvo conflito concreto; entregar apenas se reduzirem uma dificuldade real de decisão. Após comparação de finalistas com requisitos e custos explícitos, apresentar trade-offs e permitir escolha razoável. Não condicionar a escolha à completude de todas as referências, rankings robustos ou perfeição do backlog. Horários e reservas concretos serão verificados na viagem. Nenhum código produtivo, dados, política ou plano privado alterado neste review.

### Reprodução pontual (histórica)

Checkout do HEAD c1b9e3d16ecb79868c10c78a6273bf094fb635cf, dependências de requirements.txt instaladas, executar na raiz em Bash. Para diagnóstico atual, executar na main e comparar diferenças explicitamente; não atualizar baselines históricos silenciosamente.

```bash
set -euo pipefail
mkdir -p audit
python -m tools.audit_rec13a_discovery > audit/discovery-original.json
python -m tools.audit_rec13a_discovery --paris-mandatory > audit/discovery-paris.json
python -m tools.audit_data51a_decision_readiness --format summary > audit/readiness-original.json
python -m tools.audit_data51a_decision_readiness --paris-mandatory --format summary > audit/readiness-paris.json
python - <<'PY'
import json
from pathlib import Path
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from rec06_base_research_model import current_projection_options
from rec13a_discovery_model import project_discovery
from rec08_economic_comparison_model import load_economic_sources, project_economics, scenario_housing_options
from rec08_economic_comparison_ui import _calculate_stay_report
from rec08_economic_comparison_model import stay_scenario_summary
from practical_trip_comparison_model import project_selected_logistics
from tools.audit_data51a_decision_readiness import public_scope
from trip01_supplemental_discovery import build_exploration_discovery
from directed_outing_evidence_model import pair
from rec10_recommendation_policy import proximity_units
discovery=build_exploration_discovery()
research=load_research(include_candidates=True)
options=current_projection_options()
catalog=options["rec06_overlay"]["by_pair"]
sources=load_economic_sources(research)
groups=[["colmar","selestat","strasbourg","mulhouse","saint_louis"],
        ["colmar","saverne","metz"]]
all_results={}
for scenario in ("original","paris"):
    interests,scope=public_scope(discovery,scenario=="paris")
    result=recommend_bases(interests,scope,discovery=discovery,research=research,
                           projection_options=options)
    projected=project_discovery(result)
    candidates={c["base_id"]:c for c in result["candidates"]}
    assert len(candidates)==34 and len(result["destinations"])==13
    assert result["global_ranking"] is False
    details={}
    missing_compositions=[]
    for bases in groups:
        logistics=project_selected_logistics(result,scope,bases,result["destinations"],
                                             rec06_overlay=options["rec06_overlay"])
        ids=[d["id"] for d in result["destinations"]]
        economics=project_economics(bases,ids,research=research,sources=sources)
        housing_options=scenario_housing_options(economics)
        stay_report,style=_calculate_stay_report(economics,"audit",{},options=housing_options)
        stay=stay_scenario_summary(stay_report,style)
        assert stay["official_plan_modified"] is False
        assert all(row["housing_eur"] is None for row in stay["rows"].values())
        for row in logistics["rows"]:
            base=row["base_id"]
            q=candidates[base]["qualification"]
            cells=[c for c in row["destinations"] if c["state"]!="local"]
            def minutes(c,role):
                d=c[role]
                return d["minutes"] if d and d["state"]=="classified" else None
            def within(c,t,bilateral):
                a,b=minutes(c,"outbound"),minutes(c,"inbound")
                return a is not None and a<=t and (not bilateral or b is not None and b<=t)
            paris=next(c for c in cells if c["destination_id"]=="paris")
            econ=economics["cities"][base] if "cities" in economics else economics["rows"][base]
            details[base]={"strict_category":q["category"],"group":projected["by_base"][base]["group"],
                "assessed":q["assessed"],"assessed_weighted":q["assessed_weighted"],
                "proximity_assessed":q["proximity_assessed"],"proximity_scope":q["proximity_scope"],
                "mandatory_pending":q["must_pending_ids"],"mandatory_long":q["must_long_ids"],
                "nonlocal_scope":len(cells),
                "thresholds":{str(t):{"outbound":sum(within(c,t,False) for c in cells),
                    "bilateral_documentary":sum(within(c,t,True) for c in cells)} for t in (60,90,120,180)},
                "paris":{"outbound":minutes(paris,"outbound"),"return":minutes(paris,"inbound"),
                    "state":paris["state"],"mandatory":paris["mandatory"]},
                "economic_missing_components":econ["missing_components"],
                "economic_documented_ranges_brl":econ["documented_ranges_brl"],
                "work_ready_housing_range_brl":econ["housing"]["work_ready_expense_range_brl"],
                "stay_nights":economics["basket"]["nights"],
                "stay_default_style":style,
                "stay_default_row":stay["rows"][base],
                "stay_shared_categories":stay["shared_categories"],
                "stay_housing_sensitivity":stay["housing_sensitivity"][base]}
            for c in cells:
                for role in ("outbound","inbound"):
                    d=c[role]
                    ref=d["reference"]
                    k=pair(ref["origin_id"],ref["destination_id"])
                    record=catalog.get(k)
                    if (d["state"]=="classified" and record and record.get("kind")=="official_composed_rail_schedule"
                        and all(record.get(a)==ref.get(b) for a,b in (
                            ("source_url","source_url"),("duration_min","minutes"),
                            ("duration_kind","duration_kind"))) and not d["details"].get("rail_composition")):
                        item={"base":base,"destination":c["destination_id"],"role":role,
                              "composition_id":record["composition_id"],"sample":record["service_sample"]}
                        if item not in missing_compositions:
                            missing_compositions.append(item)
    all_results[scenario]={"scope":result["destinations"],"focus":details,
        "discovery_counts":{k:len(v) for k,v in projected["groups"].items()},
        "selected_composition_detail_missing":missing_compositions,
        "proximity_units":{str(t):proximity_units(t) for t in (30,60,90,120,150,180)},
        "operational_confirmation":False,"private_scope_used":False}
    print("REC_AUDIT",scenario,json.dumps(details,ensure_ascii=False,default=str))
    print("REC_COMPOSITIONS",scenario,len(missing_compositions),json.dumps(missing_compositions[:8],ensure_ascii=False))
Path("audit/consumer-probe.json").write_text(json.dumps(all_results,ensure_ascii=False,indent=2,default=str))
PY
```

O comando acima é o corpo do workflow já executado; o review não realizou uma nova execução local do projeto. O workflow específico foi removido do diff. A verificação de proveniência cruzada utiliza os dois relatórios históricos acima e o catálogo REC06, sem dependência de rede para executar os modelos. Se os artefatos expirarem, reproduzir os respectivos HEADs; não tratar artefato ausente como validado.
