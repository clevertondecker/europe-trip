"""FIN03A: explain an existing canonical budget, never calculate a second total."""
from decimal import Decimal, ROUND_HALF_UP
from collections import Counter
from money_units import money_delta
from unified_budget import (PARTS, LIVE_MATCH, EUR_PARTS, ITALY_COMPONENT, ITALY_ESTIMATE_LABELS,
                            normalize_italy_estimate, normalize_stay_estimate, italy_contingency)

SNAPSHOT_BASE = "França (moradia, compras, lazer)"
RESERVE = "Reserva emergencial (incluída)"
FLIGHT = "Passagens e deslocamentos aéreos do casal"
LABELS = {"rent":"Moradia principal","groceries":"Supermercado",
          "dining":"Restaurantes e bares","transport":"Transporte urbano",
          "excursions":"Passeios e viagens"}
PROVISION = "Provisão de referência"
MANUAL = "Hipótese manual"
HOUSING_ORIGINS = {
    "structured": "Observação documental estruturada adotada",
    "assisted": "Observação de mercado declarada adotada",
    "simple": "Cotação simples informada adotada",
    "monthly_data47b": "Referência mensal histórica adotada",
    "historical_rec06": "Anúncio histórico adotado",
    "historical_expanded": "Anúncio histórico adotado",
}
CENT = Decimal("0.01")
# Five replaced categories have original and new amounts; plus flight,
# reserve, fee/credit and total rounding. Ten cents is a conservative
# upper bound on accumulated display rounding, not a business tolerance.
PROJECTION_ROUNDING_LIMIT = Decimal("0.10")


def _ledger_cents(value):
    """Quantize validated signed amounts for numeric ledger reconciliation, not display."""
    return money_delta(value).quantize(CENT, rounding=ROUND_HALF_UP)


def simulation_origins(budget,result,*,fx,chf_fx,housing=None,quoted_rent=None,
                       charged_months=None,window=None,groceries_override=None,
                       use_budget_dining=True,outings=0,spend=0,rent_delta=0,
                       transit_delta=0,excursions_delta=0,reserve_override=None,
                       housing_fx=None,housing_chf_fx=None,food_fx=None):
    """Explain actual inputs, not a second pricing calculation."""
    source="Planilha sincronizada" if budget["source"]=="drive" else "Snapshot histórico de 2026"
    days=result["days"]
    origins={}
    for key in PARTS:
        detail=f"{source}; provisão de {budget['french_days']} dias, ajustada para {days} dias."
        origin=PROVISION
        if key in EUR_PARTS and result["fx_repriced"]:
            origin+=" reprecificada"
            detail+=f" Câmbio de origem R$ {budget['reference_fx_eur']:g}/€; hipótese R$ {fx:g}/€."
        origins[key]=(origin,detail)
    if housing is not None:
        currency=housing.get("currency")
        detail=(housing["name"]+" · "+str(housing.get("source_url") or "fonte não informada")
                +" · consulta: "+str(housing.get("checked_at") or "data não informada")
                +" · moeda original: "+str(currency or "não informada"))
        if currency=="EUR":
            detail+=f" · câmbio R$ {(fx if housing_fx is None else housing_fx):g}/€"
        elif currency=="CHF":
            detail+=f" · câmbio R$ {(chf_fx if housing_chf_fx is None else housing_chf_fx):g}/CHF"
        if window:
            detail+=f" · {window['nights']} noites"
        if housing.get("charged_months") is not None:
            detail+=f" · {housing['charged_months']} mensalidades"
        elif housing.get("unit") in ("month","30_nights"):
            detail+=" · hipótese proporcional às noites"
        origins["rent"]=(HOUSING_ORIGINS.get(housing.get("kind"),"Referência adotada (tipo não identificado)"),
                         detail+"; hipótese, não reserva.")
    elif quoted_rent is not None:
        billing=(f"{charged_months} mensalidades" if charged_months is not None else
                 f"{window['nights']} noites / 30")
        origins["rent"]=(MANUAL,f"€ {quoted_rent:g} por mês · {billing} · câmbio R$ {fx:g}/€.")
    food_fx = fx if food_fx is None else food_fx
    if groceries_override is not None:
        origins["groceries"]=(MANUAL,f"€ {groceries_override:g}/dia do casal · {days} dias · R$ {food_fx:g}/€.")
    if not use_budget_dining:
        origins["dining"]=(MANUAL,f"{outings} saídas por semana · € {spend:g}/saída do casal · {days} dias · R$ {food_fx:g}/€.")
    from formatting import brl
    for key,delta in (("rent",rent_delta),("transport",transit_delta),("excursions",excursions_delta)):
        if delta:
            origin,detail=origins[key]
            origins[key]=(origin+" + ajuste manual",detail+" Ajuste manual: "+brl(delta,missing="Pendente")+".")
    if reserve_override is not None:
        origins["reserve"]=(MANUAL,"Reserva informada explicitamente; incluída uma única vez.")
    return origins


def compose_budget(scenario, budget, result, *, custom=False, origins=None,
                   housing=None, terms=None, country="França", italy_days=10,
                   outing_missing=(), outings_available=True, hypothetical_base=False,
                   catalog_extra=0., use_catalog=True, window=None, italy=None):
    """A read-only ledger of the exact result; missing details remain gaps.

    Canonical amounts come from scenario_total or official_simulation_result.
    Never allocate unidentified residual to an expense or add a second reserve.
    All inputs are current-render values, not persisted or cached.
    """
    origins=origins or {}
    terms=terms or {}
    reference_italy_days=scenario.get("reference_italy_days",10)
    rows=[]
    def add(key,label,original,amount,origin=PROVISION,detail="",**metadata):
        original=_ledger_cents(original) if original is not None else None
        amount=_ledger_cents(amount) if amount is not None else None
        rows.append({"key":key,"label":label,"original_brl":original,
                     "amount_brl":amount,"delta_brl":amount-original if amount is not None and original is not None else None,
                     "origin":origin,"detail":detail,**metadata})
    automatic_stay=result.get("stay_estimate")
    if automatic_stay is not None:
        automatic_stay=normalize_stay_estimate(automatic_stay)
        scope=automatic_stay["scope"]
        if scope["window"]!=window or scope["days"]!=result["days"] or scope["scenario"]!=scenario["id"] or scope["country"]!=country:
            raise ValueError("Estimativa da temporada incompatível com a composição")
        if housing is not None and "rent" in automatic_stay["components"]:
            raise ValueError("Moradia adotada e automática não podem coexistir")
    automatic_italy=result.get("italy_estimate")
    if automatic_italy is not None:
        automatic_italy=normalize_italy_estimate(automatic_italy)
        if (automatic_italy["italy_days"]!=italy_days or result.get("italy_override_brl") is not None or italy is not None):
            raise ValueError("Estimativa italiana automática incompatível com a composição")
        subtotal=sum((_ledger_cents(v["amount_brl"]) for v in automatic_italy["components"].values()
                      if v["amount_brl"] is not None),Decimal(0))
        italy_buffer_base,italy_buffer,italy_buffer_pct=italy_contingency(automatic_italy)
        if italy_buffer!=_ledger_cents(result.get("italy_contingency_brl",0)):
            raise ValueError("Margem italiana não reconciliada")
        if subtotal+italy_buffer!=_ledger_cents(result["italy_estimate_brl"]):
            raise ValueError("Componentes italianos não reconciliados com cálculo canônico")
    source="Planilha sincronizada" if budget["source"]=="drive" else "Snapshot histórico de 2026"
    # Keep source-specific aggregation: only the exact five known local
    # categories are replaced. Other worksheet categories remain intact.
    components=scenario["components"]
    replaced=set(LIVE_MATCH.values()) if budget["source"]=="drive" else {SNAPSHOT_BASE}
    baseline_parts=[r for r in components if r["name"] in replaced]
    baseline_reserve=[r for r in components if r["name"]==RESERVE]
    pending=[]
    issues=[]
    counts=Counter(r["name"] for r in components)
    required={FLIGHT,RESERVE,ITALY_COMPONENT,"Instalação na França",*replaced}
    if budget["source"]=="drive":
        required.update(("Seguro viagem do casal","Taxas e despesas diversas"))
    else:
        required.add("Seguro e taxas")
    missing=sorted(required-counts.keys())
    duplicates=sorted(k for k,v in counts.items() if v>1)
    if missing:
        issues.append("Rubricas ausentes na referência: "+", ".join(missing)+".")
    if duplicates:
        issues.append("Rubricas duplicadas na referência: "+", ".join(duplicates)+".")
    for index,item in enumerate(components):
        label=item["name"]
        if label in replaced or label==RESERVE:
            continue
        amount=_ledger_cents(item["amount"])
        delta=_ledger_cents(result.get("flight_delta",0)) if label==FLIGHT and counts[FLIGHT]==1 else Decimal(0)
        if label==ITALY_COMPONENT and automatic_italy is not None:
            for key,component in automatic_italy["components"].items():
                add("italy_"+key,ITALY_ESTIMATE_LABELS[key],None,component["amount_brl"],
                    "Estimativa automática" if component["amount_brl"] is not None else
                    ("Não aplicável" if component["coverage"]=="not_applicable" else "A pesquisar"),
                    component["reason"],category="italy",component=key,
                    decision_origin="automatic",evidence_kind=component["evidence_kind"],
                    coverage=component["coverage"],source=component["source"],
                    documented_free=component["documented_free"],scope_days=italy_days,
                    provenance=component["provenance"])
            if italy_buffer>0:
                add("italy_contingency","Margem de segurança — lua de mel",None,italy_buffer,PROVISION,
                    f"{italy_buffer_pct}% sobre parcelas italianas quantificadas; hipótese de planejamento, não preço pesquisado. "
                    "Não cobre automaticamente despesas desconhecidas nem substitui a reserva de emergência geral.",
                    category="italy",component="contingency",decision_origin="automatic",evidence_kind="provision",
                    coverage="complete",source="FIN07B — premissa de planejamento",scope_days=italy_days,
                    provenance=[{"reference_id":"fin07b_italy_contingency","currency":"BRL","unit":"quantified_subtotal",
                        "unit_amount":float(italy_buffer_base),"quantity":italy_buffer_pct/100,"fx":1,
                        "conditions":"Percentual de planejamento; sem confirmação de preço.","amount_brl":float(italy_buffer)}])
            if result.get("italy_historical_fallback"):
                add("italy_historical_fallback","Itália (provisão histórica)",amount,amount,PROVISION,
                    "Sem parcelas quantificadas; referência genérica de duração compatível, não cotação.",
                    category="italy",decision_origin="historical",evidence_kind="provision",coverage="partial")
        elif label==ITALY_COMPONENT and result.get("italy_override_brl") is not None:
            adopted=result["italy_override_brl"]
            if not (custom and italy and italy.get("eligible") and italy.get("replacement_brl")==adopted
                    and italy["window"]["calendar_days"]==italy_days):
                issues.append("Hipótese italiana aplicada sem proveniência compatível.")
                detail="Hipótese aplicada pelo cálculo; revisar escopo."
            else:
                from formatting import eur, REQUIRED
                detail=(f"{italy['label']} · {italy_days} dias / {italy['window']['nights']} noites · "
                        f"câmbio R$ {italy['fx']:g}/€ · pesquisa {italy['source_date']} · "
                        f"bilhetes históricos {eur(italy['known_tickets_eur'],missing=REQUIRED)} + "
                        "despesas manuais e provisão restante explícita; exclui voos, seguro e reserva global. "
                        f"Traslados atribuídos à verba aérea: {eur(italy['airfare_covered_sample_eur'],missing=REQUIRED)} "
                        "(declaração do usuário, sem alterar Passagens).")
            decision=result.get("italy_decision_origin","manual")
            add("reference_"+str(index),"Itália (hipótese adotada)" if decision=="adopted" else "Itália (hipótese manual)",amount,adopted,
                "Hipótese manual + bilhetes históricos",detail,
                category="italy",decision_origin=result.get("italy_decision_origin","manual"))
        else:
            display_label=(f"Itália (~{reference_italy_days} dias)" if label==ITALY_COMPONENT else label)
            add("reference_"+str(index),display_label,amount,amount+delta,
                MANUAL+" + provisão" if delta else PROVISION,
                source+"; valor de referência, não cotação.")
    if counts[FLIGHT]!=1 and result.get("flight_delta",0):
        add("flight_adjustment","Ajuste de voos sem rubrica única identificada",0,result["flight_delta"],MANUAL,
            "Ajuste do cálculo canônico; provisão original não identificada.")
        pending.append("Identificar a rubrica original de passagens.")
    days=result["days"]
    for key in PARTS:
        origin,detail=origins.get(key,(PROVISION,source+"; sem preço confirmado para 2027."))
        if key=="excursions" and catalog_extra:
            detail+=" Excedente conhecido de bilhetes incluído uma vez."
            origin+=" + referência parcial de bilhetes"
        component=(automatic_stay or {}).get("components",{}).get(key)
        if component is None:
            add(key,LABELS[key],budget["amounts"][key],result["new_components"][key],origin,detail)
            continue
        fallback=key in automatic_stay["historical_fallback"]
        value=result["new_components"][key] if fallback else component["amount_brl"]
        if _ledger_cents(value if value is not None else 0)!=_ledger_cents(result["new_components"][key]):
            raise ValueError("Parcela automática da temporada não reconciliada")
        add(key,LABELS[key],None,value,
            PROVISION if fallback else "Estimativa automática" if value is not None else "A pesquisar",
            component["reason"]+(" · Provisão histórica genérica da França mantida; não é preço da cidade." if fallback else ""),
            category={"rent":"housing","groceries":"food","dining":"food","transport":"transport"}[key],
            decision_origin="historical" if fallback else "automatic",
            coverage="partial" if fallback else component["coverage"],
            evidence_kind="provision" if fallback else component["evidence_kind"],
            historical_reference_brl=_ledger_cents(budget["amounts"][key]),source=component["source"],
            provenance=component["provenance"])
    if automatic_stay is not None:
        for key,label in (("housing_fees","Taxas de moradia"),("utilities","Contas e utilidades")):
            component=automatic_stay["components"].get(key)
            if component is not None:
                add(key,label,None,component["amount_brl"],"Estimativa automática" if component["amount_brl"] is not None else
                    "Não aplicável" if component["coverage"]=="not_applicable" else "A pesquisar",
                    component["reason"],category="housing",decision_origin="automatic",
                    coverage=component["coverage"],evidence_kind=component["evidence_kind"],
                    source=component["source"],provenance=component["provenance"])
    auto_credit=_ledger_cents(result.get("automatic_housing_fee_credit_brl",0))
    if auto_credit:
        add("covered_fees","Alocação da provisão histórica de taxas",0,-auto_credit,"Conciliação de planejamento",
            "Hipótese: alocar a taxa turística à verba histórica identificada; limpeza, serviço e seguro não deduzidos. "
            "Seguro viagem preservado; validar despesas diversas remanescentes.")
        pending.append("Taxa turística: alocação de planejamento na provisão histórica, não comprovação de pagamento.")
    # FIN01 deliberately subtracts the explicitly identified portion of
    # existing fees. Keep the inherited aggregate unmodified and show this
    # credit as a separate signed reconciliation, not a second expense.
    if custom:
        fee=_ledger_cents(result.get("housing_fee_brl",0))
        covered=_ledger_cents(result.get("included_housing_fee_brl",0))
        utilities=_ledger_cents(housing.get("utilities_brl",0)) if housing else Decimal(0)
        if utilities<0 or utilities>fee:
            issues.append("Contas adicionais incompatíveis com o total de taxas de moradia.")
        if fee-utilities or covered:
            add("housing_fees","Taxas de moradia adicionais",0,fee-utilities,
                MANUAL if housing is None else "Hipótese de moradia adotada",
                "Parcela identificada; conferir inclusões e condições.")
        if utilities:
            add("utilities","Contas e utilidades adicionais",0,utilities,"Hipótese de moradia adotada",
                "Somente valores adicionais já calculados pelo FIN02.")
        if covered:
            add("covered_fees","Dedução de taxas já provisionadas",0,-covered,"Conciliação explícita",
                "Retira uma única vez a parcela já coberta; não é receita.")
    reserve_origin,reserve_detail=origins.get("reserve",(PROVISION,"Já incluída no total, protegida para imprevistos."))
    add("reserve","Reserva de emergência",scenario["emergency_reserve_brl"],
        result["reserve_already_in_total"],reserve_origin,reserve_detail)
    # Separate unrounded source consistency from cent-level presentation.
    # The historical snapshot has exactly +R$1 on 60k; other unexplained
    # differences are never inserted as balancing expenses.
    def raw_sum(items):
        return sum((Decimal(str(r["amount"])) for r in items),Decimal(0))
    raw_source_gap=Decimal(str(scenario["reported_total_brl"]))-raw_sum(components)
    source_gap=_ledger_cents(scenario["reported_total_brl"])-sum((_ledger_cents(r["amount"]) for r in components),Decimal(0))
    known_historical=(budget["source"]=="snapshot_2026" and scenario["id"]=="60k"
                      and raw_source_gap==Decimal("1") and source_gap==Decimal("1") and not issues)
    source_rounding=(abs(raw_source_gap)<=CENT and abs(source_gap)<=CENT*(len(components)+1))
    if not (known_historical or source_rounding):
        issues.append("O total registrado diverge da soma das rubricas além do arredondamento.")
    elif source_gap:
        add("source_gap","Diferença histórica do total registrado" if known_historical else "Arredondamento da fonte",
            source_gap,source_gap,"Conciliação da fonte",
            "Diferença conhecida do snapshot 60k; não é uma despesa." if known_historical else
            "Diferença em centavos por arredondamento das rubricas.")
    # Compare reserve and local subtotal independently so opposing errors
    # cannot cancel and incorrectly certify the composition.
    raw_base_gap=raw_sum(baseline_parts)-sum((Decimal(str(budget["amounts"][k])) for k in PARTS),Decimal(0))
    raw_reserve_gap=raw_sum(baseline_reserve)-Decimal(str(scenario["emergency_reserve_brl"]))
    split_gap=(sum((_ledger_cents(r["amount"]) for r in baseline_parts+baseline_reserve),Decimal(0))
               -sum((_ledger_cents(budget["amounts"][k]) for k in PARTS),Decimal(0))
               -_ledger_cents(scenario["emergency_reserve_brl"]))
    split_rounding=(abs(raw_base_gap)<=CENT and abs(raw_reserve_gap)<=CENT
                    and abs(split_gap)<=CENT*(len(baseline_parts)+len(baseline_reserve)+len(PARTS)+1))
    if not split_rounding:
        issues.append("Agregado da estadia ou reserva não coincide com o detalhamento de referência.")
    elif split_gap:
        add("split_gap","Arredondamento entre agregados e detalhamento",split_gap,split_gap,
            "Conciliação da fonte","Diferença de apresentação em centavos.")
    total=_ledger_cents(result["total"])
    residual=total-sum((r["amount_brl"] for r in rows if r["amount_brl"] is not None),Decimal(0))
    if not issues and abs(residual)<=PROJECTION_ROUNDING_LIMIT:
        if residual:
            add("projection_gap","Arredondamento da projeção",0,residual,"Conciliação da projeção",
                "Diferença em centavos; não atribuída a despesa.")
    elif residual:
        issues.append("A composição não explica integralmente o total canônico; diferença não alocada.")
    outstanding=total-sum((r["amount_brl"] for r in rows if r["amount_brl"] is not None),Decimal(0))
    pending.extend(("Preços e disponibilidade de 2027 não confirmados.",
                    "Passagens, deslocamentos entre etapas, seguro e despesas diversas: conferir escopo e cotações."))
    if automatic_italy is not None:
        pending.extend("Itália — "+ITALY_ESTIMATE_LABELS[key]+": "+component["reason"]
                       for key,component in automatic_italy["components"].items()
                       if component["coverage"] in ("partial","unknown"))
        pending.append("Itália: estimativa automática, não adoção nem cotação de 2027; comparação histórica não certificada.")
    elif result.get("italy_override_brl") is not None:
        pending.append("Itália: hipótese "+("adotada" if result.get("italy_decision_origin")=="adopted" else "manual")+", não cotação. Validar preços, atribuição de traslados e cobertura declarada.")
        if italy and italy.get("eligible"):
            pending.extend("Itália — validar: "+item for item in italy["coverage_items"])
    else:
        pending.append("Itália: provisão histórica mantida; hospedagem, alimentação e bilhetes ainda não adotados.")
        if italy_days!=reference_italy_days:
            pending.append("Duração da Itália diverge da referência; verba italiana não foi recalculada.")
    if automatic_stay is not None:
        pending.extend("Temporada — "+key+": "+v["reason"] for key,v in automatic_stay["components"].items()
                       if v["coverage"] in ("unknown","partial"))
        pending.append("Temporada: estimativa derivada, não adoção; referências parciais não são comparáveis à provisão histórica.")
    housing_conditions_pending = not housing or not housing.get("complete_expense")
    if housing_conditions_pending:
        pending.append("Moradia: verificar taxas, contas e condições ainda não reconciliadas.")
    if housing:
        covered=_ledger_cents(result.get("included_housing_fee_brl",0))
        known_fees=_ledger_cents(housing.get("reconcilable_fee_brl",0))
        if not covered or known_fees>covered:
            housing_conditions_pending = True
            pending.append("Moradia adotada: confirmar se taxas não deduzidas já estão contempladas na provisão; não deduzir automaticamente.")
    if terms.get("one_time_fee_expense_brl") is not None and _ledger_cents(terms["one_time_fee_expense_brl"])!=_ledger_cents(terms.get("applied_fee_brl",0)):
        housing_conditions_pending = True
        pending.append("Taxas manuais informadas, mas não aplicadas integralmente; reconciliar.")
    if country!="França":
        pending.append("Base fora da França: provisões herdadas não são preços locais.")
    if hypothetical_base:
        pending.append("Bilhetes do roteiro oficial não foram recalculados para a base hipotética.")
    if not outings_available or outing_missing:
        pending.append("Passeios: preços ou seleção do roteiro pendentes.")
        pending.extend("Passeios do roteiro oficial: "+item for item in dict.fromkeys(outing_missing))
    if not use_catalog:
        pending.append("Excedente de bilhetes desativado nesta simulação.")
    pending.append("Retornos, última milha, atrações e pernoites externos precisam de cobertura explícita; não presumir custo zero.")
    if source_gap or split_gap or residual or issues:
        pending.append("Conciliação da fonte/projeção: verificar diferenças explícitas na composição.")
    deposit=terms.get("refundable_deposit_brl") if custom else None
    if automatic_stay is not None and automatic_stay.get("deposit") is not None:
        deposit=automatic_stay["deposit"]["amount_brl"]
    if deposit is None:
        pending.append("Caução não informada; exposição de caixa incompleta.")
    reserve=_ledger_cents(result["reserve_already_in_total"])
    return {"rows":rows,"total_brl":total,"expense_brl":total-reserve,"reserve_brl":reserve,
            "deposit_brl":None if deposit is None else _ledger_cents(deposit),
            "resources_with_known_deposit_brl":None if deposit is None else total+_ledger_cents(deposit),
            "source_gap_brl":source_gap,"split_gap_brl":split_gap,"projection_gap_brl":residual,
            "composition_reconciled":not issues and outstanding==0,
            "unexplained_brl":outstanding,"issues":issues,
            "assumptions_complete":False,"confirmed_2027":False,"pending":pending,
             "housing_conditions_pending":bool(housing_conditions_pending),
            "reference_tax_provision_brl":budget.get("reference_tax_provision_brl"),
            "source":source,"reference_label":scenario.get("label",scenario["id"]),
            "reference_days":scenario["days"],"reference_base_days":budget["french_days"],
            "reference_italy_days":reference_italy_days,
            "reference_total_brl":_ledger_cents(scenario["reported_total_brl"]),
            "days":days,"lodging_nights":result.get("lodging_nights"),
            "window":dict(window) if custom and window is not None else None,
            "travelers":2,
            **({"stay_estimate_coverage":automatic_stay["coverage"],
                "stay_automatic_keys":tuple(sorted(automatic_stay["components"])),
                "stay_deposit_reference":automatic_stay.get("deposit")} if automatic_stay is not None else {}),
            **({"italy_estimate_coverage":automatic_italy["coverage"],
                "italy_reference_brl":_ledger_cents(result["italy_reference_brl"]),
                "italy_historical_fallback":result.get("italy_historical_fallback",False),
                "italy_estimate_blocker":automatic_italy.get("blocker"),
                "italy_comparable_to_history":False,
                "italy_contingency_brl":italy_buffer,
                "italy_contingency_base_brl":italy_buffer_base,
                "italy_contingency_pct":italy_buffer_pct} if automatic_italy is not None else {})}
