"""FIN03A: explain an existing canonical budget, never calculate a second total."""
from decimal import Decimal, ROUND_HALF_UP
from unified_budget import PARTS, LIVE_MATCH

SNAPSHOT_BASE = "França (moradia, compras, lazer)"
RESERVE = "Reserva emergencial (incluída)"
FLIGHT = "Passagens e deslocamentos aéreos do casal"
LABELS = {"rent":"Moradia principal","groceries":"Supermercado",
          "dining":"Restaurantes e bares","transport":"Transporte urbano",
          "excursions":"Passeios e viagens"}
PROVISION = "Provisão de referência"
MANUAL = "Hipótese manual"


def _money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)


def compose_budget(scenario, budget, result, *, custom=False, origins=None,
                   housing=None, terms=None, country="França", italy_days=10,
                   outing_missing=(), outings_available=True, hypothetical_base=False,
                   catalog_extra=0., use_catalog=True, window=None):
    """A read-only ledger of the exact result; missing details remain gaps.

    Canonical amounts come from scenario_total or official_simulation_result.
    Never allocate unidentified residual to an expense or add a second reserve.
    All inputs are current-render values, not persisted or cached.
    """
    origins=origins or {}
    terms=terms or {}
    rows=[]
    def add(key,label,original,amount,origin=PROVISION,detail=""):
        original=_money(original) if original is not None else None
        amount=_money(amount) if amount is not None else None
        rows.append({"key":key,"label":label,"original_brl":original,
                     "amount_brl":amount,"delta_brl":amount-original if amount is not None and original is not None else None,
                     "origin":origin,"detail":detail})
    source="Planilha sincronizada" if budget["source"]=="drive" else "Snapshot histórico de 2026"
    # Keep source-specific aggregation: only the exact five known local
    # categories are replaced. Other worksheet categories remain intact.
    components=scenario["components"]
    replaced=set(LIVE_MATCH.values()) if budget["source"]=="drive" else {SNAPSHOT_BASE}
    baseline_parts=[r for r in components if r["name"] in replaced]
    baseline_reserve=[r for r in components if r["name"]==RESERVE]
    pending=[]
    for index,item in enumerate(components):
        label=item["name"]
        if label in replaced or label==RESERVE:
            continue
        amount=_money(item["amount"])
        delta=_money(result.get("flight_delta",0)) if label==FLIGHT else Decimal(0)
        add("reference_"+str(index),label,amount,amount+delta,
            MANUAL+" + provisão" if delta else PROVISION,
            source+"; valor de referência, não cotação.")
    if not any(r["name"]==FLIGHT for r in components) and result.get("flight_delta",0):
        add("flight_adjustment","Ajuste de voos sem rubrica identificada",0,result["flight_delta"],MANUAL,
            "Ajuste do cálculo canônico; provisão original não identificada.")
        pending.append("Identificar a rubrica original de passagens.")
    days=result["days"]
    for key in PARTS:
        origin,detail=origins.get(key,(PROVISION,source+"; sem preço confirmado para 2027."))
        if key=="excursions" and catalog_extra:
            detail+=" Excedente conhecido de bilhetes incluído uma vez."
            origin+=" + referência parcial de bilhetes"
        add(key,LABELS[key],budget["amounts"][key],result["new_components"][key],origin,detail)
    # FIN01 deliberately subtracts the explicitly identified portion of
    # existing fees. Keep the inherited aggregate unmodified and show this
    # credit as a separate signed reconciliation, not a second expense.
    if custom:
        fee=_money(result.get("housing_fee_brl",0))
        covered=_money(result.get("included_housing_fee_brl",0))
        utilities=_money(housing.get("utilities_brl",0)) if housing else Decimal(0)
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
    add("reserve","Reserva de emergência",scenario["emergency_reserve_brl"],
        result["reserve_already_in_total"],MANUAL if custom and origins.get("reserve") else PROVISION,
        "Já incluída no total, protegida para imprevistos.")
    # Three distinct differences: original component sum vs reported total;
    # aggregate France/reserve vs their existing decompositions; rounding
    # after canonical calculation. No hidden balancing expense.
    source_gap=_money(scenario["reported_total_brl"])-sum((_money(r["amount"]) for r in components),Decimal(0))
    if source_gap:
        add("source_gap","Diferença do total registrado da fonte",source_gap,source_gap,"Conciliação da fonte",
            "Total publicado menos soma de rubricas; não atribuído a uma despesa.")
    split_gap=(sum((_money(r["amount"]) for r in baseline_parts+baseline_reserve),Decimal(0))
               -sum((_money(budget["amounts"][k]) for k in PARTS),Decimal(0))
               -_money(scenario["emergency_reserve_brl"]))
    if split_gap:
        add("split_gap","Diferença entre agregados e detalhamento",split_gap,split_gap,"Conciliação da fonte",
            "A fonte e sua decomposição não coincidem; revisar, sem inventar rubrica.")
    total=_money(result["total"])
    residual=total-sum((r["amount_brl"] for r in rows),Decimal(0))
    if residual:
        add("projection_gap","Diferença de conciliação da projeção",0,residual,"Conciliação da projeção",
            "Diferença explícita do cálculo canônico; não atribuída a despesa.")
    pending.extend(("Preços e disponibilidade de 2027 não confirmados.",
                    "Itália: provisão histórica; hospedagem, alimentação e bilhetes ainda não integrados.",
                    "Passagens, deslocamentos entre etapas, seguro e despesas diversas: conferir escopo e cotações."))
    if italy_days!=scenario.get("reference_italy_days",10):
        pending.append("Duração da Itália diverge da referência; verba italiana não foi recalculada.")
    if not housing or not housing.get("complete_expense"):
        pending.append("Moradia: verificar taxas, contas e condições ainda não reconciliadas.")
    if housing and not result.get("included_housing_fee_brl"):
        pending.append("Moradia adotada: verificar eventual sobreposição com provisão de taxas.")
    if terms.get("one_time_fee_expense_brl") is not None and _money(terms["one_time_fee_expense_brl"])!=_money(terms.get("applied_fee_brl",0)):
        pending.append("Taxas manuais informadas, mas não aplicadas integralmente; reconciliar.")
    if country!="França":
        pending.append("Base fora da França: provisões herdadas não são preços locais.")
    if hypothetical_base:
        pending.append("Bilhetes do roteiro oficial não foram recalculados para a base hipotética.")
    if not outings_available or outing_missing:
        pending.append("Passeios: preços ou seleção do roteiro pendentes.")
    if not use_catalog:
        pending.append("Excedente de bilhetes desativado nesta simulação.")
    pending.append("Retornos, última milha, atrações e pernoites externos precisam de cobertura explícita; não presumir custo zero.")
    if source_gap or split_gap or residual:
        pending.append("Conciliação da fonte/projeção: verificar diferenças explícitas abaixo.")
    deposit=terms.get("refundable_deposit_brl") if custom else None
    if deposit is None:
        pending.append("Caução não informada; exposição de caixa incompleta.")
    reserve=_money(result["reserve_already_in_total"])
    return {"rows":rows,"total_brl":total,"expense_brl":total-reserve,"reserve_brl":reserve,
            "deposit_brl":None if deposit is None else _money(deposit),
            "resources_with_known_deposit_brl":None if deposit is None else total+_money(deposit),
            "source_gap_brl":source_gap,"split_gap_brl":split_gap,"projection_gap_brl":residual,
            "composition_reconciled":sum((r["amount_brl"] for r in rows),Decimal(0))==total,
            "assumptions_complete":False,"confirmed_2027":False,"pending":pending,
            "source":source,"days":days,"lodging_nights":result.get("lodging_nights"),
            "window":dict(window) if custom and window is not None else None,
            "travelers":2}
