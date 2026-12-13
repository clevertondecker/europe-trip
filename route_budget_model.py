"""FIN04A: independent itinerary-cost projection, not a target-constrained quote.

Reuse the canonical calculator for non-outing provisions and package_cost for
the selected destinations. Replace the entire existing outing allowance once.
Unknown costs remain unknown; an optional range is a user hypothesis only.
"""
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite
from hashlib import sha256
import json

from data_model import get_scenario
from official_budget_model import planned_outing_costs, REFERENCE_EUR_BRL, REFERENCE_CHF_BRL
from rec08_economic_comparison_model import housing_window
from unified_budget import resolve_french_budget, scenario_total
from budget_composition_model import compose_budget, simulation_origins
from base_scenario_model import base_country
from itinerary_flow_model import selected_rows_for_stage, FRANCE_STAGE
from ux62_supplemental_outings import supplemental_attractions
from destination_identity import outing_destination_id
from money_units import amount, money_delta, known_brl as convert_known_brl
from financial_adoption_model import LABELS

CENT = Decimal("0.01")


def _nonnegative_cents(value):
    """Validate with the shared money model, then quantize for reconciliation."""
    return amount(value).quantize(CENT, rounding=ROUND_HALF_UP)


def itinerary_cost_basis(data, source_live, plan, *, active=None, italy_estimate=None, stay_estimate=None):
    """Canonical baseline with actual stage duration, no cap comparison.

    Other provisions remain historical. Italy's indivisible historical amount
    is not prorated or treated as a fresh quote; FIN03B can replace it in a
    custom simulation.
    """
    scenario = get_scenario(data, plan["budget_scenario"])
    budget = resolve_french_budget(scenario, source_live)
    window = housing_window(plan)
    active = active or {}
    housing = active.get("housing", {}).get("value")
    italy = active.get("italy", {}).get("value")
    food_record = active.get("food", {})
    food = food_record.get("value", {})
    if italy:
        italy_estimate = None  # Valid explicit choice takes precedence.
    if italy_estimate is not None:
        from financial_adoption_model import italy_financial_scope
        from financial_adoption_archive import canonical
        from unified_budget import normalize_italy_estimate
        italy_estimate=normalize_italy_estimate(italy_estimate)
        if canonical(italy_estimate["scope"])!=canonical(italy_financial_scope(plan)):
            raise ValueError("Escopo da estimativa italiana incompatível com o roteiro")
    if stay_estimate is not None:
        from stay_financial_projection import stay_financial_scope
        from financial_adoption_archive import canonical
        from unified_budget import normalize_stay_estimate
        stay_estimate=normalize_stay_estimate(stay_estimate)
        if canonical(stay_estimate["scope"])!=canonical(stay_financial_scope(plan)):
            raise ValueError("Escopo da temporada incompatível com o roteiro")
        if (housing and "rent" in stay_estimate["components"] or food_record and
                set(stay_estimate["components"])&{"groceries","dining"}):
            raise ValueError("Estimativa da temporada sobrepõe uma adoção válida")
    result = scenario_total(scenario, budget,
                            french_days=plan["total_days"] - plan["italy_days"],
                            lodging_nights=window["nights"], outings_weekly=food.get("outings", 0),
                            outing_couple_eur=food.get("spend", 0),
                            use_budget_dining=food.get("use_budget_dining", True),
                            groceries_override_eur_day=food.get("groceries_eur_day"),
                            fx_brl_per_eur=food_record.get("eur_fx", REFERENCE_EUR_BRL), compare_historical_cap=False,
                            rent_override_total_brl=housing["rent_brl"] if housing else None,
                            housing_fee_brl=housing["fees_brl"] if housing else 0,
                            included_housing_fee_brl=housing["included_fee_brl"] if housing else 0,
                            italy_override_brl=italy["replacement_brl"] if italy else None,
                            italy_override_origin="adopted", italy_estimate=italy_estimate,
                            stay_estimate=stay_estimate)
    return result


def itinerary_cost_composition(data, source_live, plan, result, *, active=None):
    """Use FIN03A to explain the actual-duration default result."""
    scenario = get_scenario(data, plan["budget_scenario"])
    budget = resolve_french_budget(scenario, source_live)
    window = housing_window(plan)
    active = active or {}
    h = active.get("housing", {})
    housing = h.get("value")
    italy = active.get("italy", {}).get("value")
    food_record = active.get("food", {})
    food = food_record.get("value", {})
    origins = simulation_origins(budget, result, fx=food_record.get("eur_fx", REFERENCE_EUR_BRL),
                                 chf_fx=REFERENCE_CHF_BRL, window=window,
                                 housing=housing, housing_fx=h.get("eur_fx"),
                                 housing_chf_fx=h.get("chf_fx"),
                                 groceries_override=food.get("groceries_eur_day"),
                                 use_budget_dining=food.get("use_budget_dining", True),
                                 outings=food.get("outings", 0), spend=food.get("spend", 0))
    if food.get("reference"):
        from financial_adoption_model import grocery_origin
        origins["groceries"] = grocery_origin(origins["groceries"], food["reference"])
    terms = {"refundable_deposit_brl": housing["deposit_brl"]} if housing else None
    return compose_budget(scenario, budget, result, custom=True, origins=origins,
                          country=base_country(plan["base_city"]),
                          italy_days=plan["italy_days"], window=window, housing=housing, terms=terms, italy=italy)


def itinerary_projection_inputs(data, source_live, plan, *, result=None, composition=None,
                                manual_outing_delta=0, catalog_excess=0,
                                eur_fx=REFERENCE_EUR_BRL, chf_fx=REFERENCE_CHF_BRL,
                                target=None, catalog=None, adoptions=None, groups=None, italy_estimate=None,
                                use_researched_italy=False, use_researched_stay=False, stay_estimate=None,
                                use_researched_outings=False, private_quote_collection=None,
                                private_quote_choices=()):
    """Single composition path for all standard and hypothetical route estimates."""
    status = {}
    private_status = {}
    if use_researched_stay and (result is not None or stay_estimate is not None):
        raise ValueError("Escolha apenas uma origem de estimativa da temporada")
    if use_researched_italy and (result is not None or italy_estimate is not None):
        raise ValueError("Escolha apenas uma origem de estimativa italiana")
    if result is None:
        from financial_adoption_model import resolve_adoptions
        budget = resolve_french_budget(get_scenario(data, plan["budget_scenario"]), source_live)
        active, status = resolve_adoptions(plan, adoptions, budget["reference_tax_provision_brl"])
        if use_researched_italy and "italy" not in active:
            from italy_financial_projection import researched_italy_estimate
            italy_estimate=researched_italy_estimate(plan,eur_fx)
        if use_researched_stay:
            from stay_financial_projection import researched_stay_estimate
            stay_estimate=researched_stay_estimate(plan,eur_fx,chf_fx,active=active)
        result=itinerary_cost_basis(data,source_live,plan,active=active,italy_estimate=italy_estimate,stay_estimate=stay_estimate)
        composition=itinerary_cost_composition(data,source_live,plan,result,active=active)
    elif composition is None or italy_estimate is not None or stay_estimate is not None:
        raise ValueError("Composição da simulação indisponível ou estimativa duplicada")
    if use_researched_outings and (adoptions or {}).get("private_quotes"):
        if private_quote_choices:
            raise ValueError("Não misture adoções persistidas e escolhas transitórias")
        from attractions_model import load_attractions
        from financial_adoption_model import resolve_private_quote_adoptions
        catalog=load_attractions() if catalog is None else catalog
        private_quote_choices,private_status=resolve_private_quote_adoptions(
            plan,adoptions,private_quote_collection,catalog,groups)
    kwargs=dict(composition=composition,manual_outing_delta=manual_outing_delta,
                catalog_excess=catalog_excess,eur_fx=eur_fx,chf_fx=chf_fx,target=target,
                catalog=catalog, adoption_status=status, fare_adoptions=(adoptions or {}).get("fares"), groups=groups,
                use_researched_outings=use_researched_outings,
                private_quote_collection=private_quote_collection,private_quote_choices=private_quote_choices,
                private_quote_status=private_status)
    return result,kwargs


GROUNDED_OPTIONS={"use_researched_italy":True,"use_researched_stay":True,"use_researched_outings":True}


def grounded_itinerary_projection(data, source_live, plan, **options):
    """Production default; the explicit historical/legacy API stays available."""
    return current_itinerary_projection(data,source_live,plan,**{**GROUNDED_OPTIONS,**options})


def current_itinerary_projection(data, source_live, plan, **options):
    basis,kwargs=itinerary_projection_inputs(data,source_live,plan,**options)
    return route_budget_projection(plan,basis,**kwargs)


def outing_hypothesis_scope(identity, plan, report):
    """Only inputs relevant to pending outing costs; no revision, notes or target.

    Dates can affect discounts and overnight costs. Account changes and
    restores also clear FIN04A widget state through REC03A.
    """
    chosen = set(report["destination_ids"])
    assignments = sorted((day, outing_destination_id(dest))
                         for day, dest in plan.get("assignments", {}).items()
                         if outing_destination_id(dest) in chosen)
    payload = [identity, plan["plan_id"], plan["base_city"],
               plan["departure_date"], plan["total_days"], plan["italy_days"],
               report["basket"], assignments, report["breakdown"],
               report["pending"], report["conditional"],
               report["fx_eur"], report["fx_chf"]]
    supplements=[(dest, detail.get("grouping_unresolved"), detail.get("complementary_references",[]))
                 for dest,detail in sorted(report.get("destination_details",{}).items())
                 if detail.get("complementary_references")]
    if supplements:
        payload.append(supplements)
    from outing_cost_evidence import lunch_baseline_context,lunch_calendar_context
    dining_context=[(dest,d.get("dining_references",[]),lunch_calendar_context(d))
                    for dest,d in sorted(report.get("destination_details",{}).items())
                    if d.get("dining_references")]
    if dining_context:
        # Invalidate on a changed comparable baseline, alternative or calendar,
        # not on group titles, notes or unrelated itinerary edits.
        payload.append([dining_context,lunch_baseline_context(report)])
    if report.get("group_details"):
        payload.append([(gid,d["scope"],d["legs"],d["hotel"]) for gid,d in sorted(report["group_details"].items())])
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:24]


def route_budget_projection(plan, result, *, catalog=None, routes=None,
                            eur_fx=REFERENCE_EUR_BRL, chf_fx=REFERENCE_CHF_BRL,
                            pending_range=None, target=None, composition=None,
                            manual_outing_delta=0, catalog_excess=0, adoption_status=None, fare_adoptions=None, groups=None,
                            use_researched_outings=False,private_quote_collection=None,
                            private_quote_choices=(),private_quote_status=None):
    """Distinct, partial planning projection from a reconciled cost basis.

    The target is used only after calculating the amount. The return fare is
    illustrative and one round-trip per destination, not an optimized itinerary.
    """
    if result.get("italy_estimate") is not None:
        from financial_adoption_model import italy_financial_scope
        from financial_adoption_archive import canonical
        from unified_budget import normalize_italy_estimate
        estimate=normalize_italy_estimate(result["italy_estimate"])
        if canonical(estimate["scope"])!=canonical(italy_financial_scope(plan)):
            raise ValueError("Escopo da estimativa italiana incompatível com a alternativa")
        if (composition is None or composition.get("italy_estimate_coverage")!=estimate["coverage"]
                or composition.get("italy_historical_fallback")!=result.get("italy_historical_fallback")):
            raise ValueError("Estimativa automática exige composição compatível")
    if result.get("stay_estimate") is not None:
        from stay_financial_projection import stay_financial_scope
        from financial_adoption_archive import canonical
        from unified_budget import normalize_stay_estimate
        stay=normalize_stay_estimate(result["stay_estimate"])
        if (canonical(stay["scope"])!=canonical(stay_financial_scope(plan)) or composition is None
                or composition.get("stay_estimate_coverage")!=stay["coverage"]
                or set(composition.get("stay_automatic_keys",()))!=set(stay["components"])):
            raise ValueError("Escopo/composição da temporada incompatível com a alternativa")
    from attractions_model import load_attractions, load_base_routes
    catalog = load_attractions() if catalog is None else catalog
    routes = load_base_routes() if routes is None else routes
    for fx in (eur_fx, chf_fx):
        if type(fx) not in (int, float) or not isfinite(fx) or fx <= 0:
            raise ValueError("Câmbio inválido")
    if private_quote_choices and not use_researched_outings:
        raise ValueError("Cotações privadas exigem a projeção pesquisada")
    from financial_adoption_model import grouped_journey
    costs = planned_outing_costs(plan, catalog, routes)
    available = costs.get("available", True)
    references, fare_status, fare_error = {}, {}, None
    researched_decisions={}
    shared_destinations=set()
    from outing_cost_evidence import load_outing_evidence, planning_references_for_destination, evidence_for_outing
    supplementary=None
    supplement_error=False
    if use_researched_outings and available and costs.get("destination_ids"):
        try:
            supplementary=load_outing_evidence(catalog=catalog)
        except (OSError,ValueError,KeyError,TypeError,ArithmeticError):
            supplementary={"schema_version":1,"items":[]}
            supplement_error=True
    if available and costs.get("destination_ids"):
        from log01d_fare_planning_model import itinerary_fare_references
        from financial_adoption_model import resolve_fares
        try:
            references = itinerary_fare_references(plan, costs["destination_ids"])
        except (ValueError, OSError, KeyError, TypeError):
            fare_error = ("Referências direcionais indisponíveis; nenhum retorno presumido." if use_researched_outings else
                          "Referências direcionais indisponíveis; referências históricas mantidas.")
        overrides, fare_status = resolve_fares(plan, costs["destination_ids"], references, fare_adoptions, groups)
        if use_researched_outings:
            from outing_financial_projection import resolve_researched_outings,resolve_grouped_outings
            shared,shared_destinations,shared_status=resolve_grouped_outings(
                plan,costs["by_destination"],catalog,supplementary,groups,fare_records=fare_adoptions,
                active_fares=overrides)
            fare_status.update(shared_status)
            overrides,supplements,researched_decisions=resolve_researched_outings(
                plan,costs["by_destination"],references,overrides,catalog,supplementary,groups,
                shared_destinations=shared_destinations)
            if private_quote_choices:
                from outing_financial_projection import apply_reviewed_private_quotes
                overrides,supplements,researched_decisions=apply_reviewed_private_quotes(
                    plan,catalog,groups,private_quote_collection,private_quote_choices,
                    overrides,supplements,researched_decisions,shared_destinations)
            costs=planned_outing_costs(plan,catalog,routes,fare_overrides=overrides,
                                       researched_supplements=supplements,grouped_components=shared)
            available=costs.get("available",True)
        elif overrides:
            costs = planned_outing_costs(plan, catalog, routes, fare_overrides=overrides)
            available = costs.get("available", True)
    if private_quote_choices and (not available or not costs.get("destination_ids")):
        raise ValueError("Projeção de cotações privadas indisponível")
    known = costs["known_by_currency"]
    known_brl = _nonnegative_cents(convert_known_brl(known, eur_fx, chf_fx))
    original_outings = _nonnegative_cents(result["new_components"]["excursions"])
    manual = money_delta(manual_outing_delta).quantize(CENT, rounding=ROUND_HALF_UP)
    excess = _nonnegative_cents(catalog_excess)
    inherited = original_outings - manual - excess
    if inherited < 0:
        raise ValueError("Rubrica de passeios incompatível")
    if result["days"] != plan["total_days"] - plan["italy_days"]:
        raise ValueError("Duração do cálculo não corresponde ao roteiro simulado")
    non_outing_total = _nonnegative_cents(result["total"]) - original_outings
    if non_outing_total < 0:
        raise ValueError("Composição financeira incompatível")
    reserve = _nonnegative_cents(result["reserve_already_in_total"])
    if reserve > non_outing_total:
        raise ValueError("Reserva incompatível com a composição")
    ids = tuple(costs.get("destination_ids", ()))
    selected = selected_rows_for_stage(plan, catalog, FRANCE_STAGE) if available else []
    names = {row["id"]: row["name"] for row in selected}
    basket = tuple((dest, tuple(sorted(costs.get("by_destination", {}).get(dest, ()))))
                   for dest in sorted(ids))
    attraction_index = {a["id"]: a for a in (*catalog["attractions"], *supplemental_attractions())}
    free_visits = tuple(attraction_index[key]["name"] for _, keys in basket for key in keys
                        if attraction_index[key]["ticket"]["status"] == "not_applicable")
    price_state = ("unavailable" if not available else "empty" if not ids else
                   "partial" if costs.get("breakdown") else "unknown")

    def readable(item):
        for dest, name in names.items():
            for pattern in ("Transporte entre " + plan["base_city"] + " e ",
                            "Transporte urbano em ", "Atividades a definir em "):
                if item == pattern + dest:
                    return pattern + name
            prefix = plan["base_city"] + " ↔ " + dest + ":"
            if item.startswith(prefix):
                return plan["base_city"] + " ↔ " + name + ":" + item[len(prefix):]
        return item

    missing = list(costs.get("missing", ()))
    conditional = list(costs.get("conditional", ()))
    overnight = {d["id"]: d["name"] for d in catalog["destinations"] if d["kind"] == "overnight"}
    for dest in ids:
        if dest in overnight and dest not in shared_destinations:
            missing.append("Pernoite a verificar: " + overnight[dest])
    if ids:
        missing.append("Retornos, última milha e despesas complementares dos passeios a validar")
    missing = [readable(item) for item in missing]
    conditional = [readable(item) for item in conditional]
    # The same package_cost breakdown drives both aggregate and per-destination
    # amounts. Cumulative cent rounding allocates the same aggregate exactly.
    destination_details = {}
    if supplementary is None:
        try:
            supplementary=load_outing_evidence() if ids else {"schema_version":1,"items":[]}
        except (OSError,ValueError,KeyError,TypeError,ArithmeticError):
            supplementary={"schema_version":1,"items":[]}
            supplement_error=True
    if ids and supplement_error:
        missing.append("Referências complementares indisponíveis; última milha e pernoites a revisar")
    cumulative = {"EUR": Decimal(0), "CHF": Decimal(0)}
    previous_brl = Decimal("0.00")
    enriched_breakdown=[]
    for dest in sorted(ids):
        entry = costs.get("destination_details", {})[dest]
        rows = entry["breakdown"]
        if use_researched_outings:
            rows=[{**row} for row in rows]
        for row in rows:
            before=_nonnegative_cents(convert_known_brl(cumulative,eur_fx,chf_fx)) if use_researched_outings else None
            cumulative[row["currency"]] += amount(row["known_eur"])
            if use_researched_outings:
                after=_nonnegative_cents(convert_known_brl(cumulative,eur_fx,chf_fx))
                row.update(fx=eur_fx if row["currency"]=="EUR" else chf_fx,
                           amount_brl=float(after-before),rounding_basis="cumulative_cent_allocation")
                enriched_breakdown.append(row)
        cumulative_brl = _nonnegative_cents(convert_known_brl(cumulative, eur_fx, chf_fx))
        pending = [readable(p) for p in entry["pending"]]
        if dest in overnight and dest not in shared_destinations:
            pending.append("Pernoite a verificar: " + overnight[dest])
        grouped=grouped_journey(plan,dest,groups) or (use_researched_outings and
            researched_decisions.get(dest,{}).get("grouping_unresolved",False))
        if grouped and dest not in shared_destinations:
            pending.append("Viagem agrupada: tarifas independentes excluídas do subtotal; percurso e custo conjunto pendentes."
                           if use_researched_outings else "Viagem agrupada: tarifas independentes são apenas ilustração; percurso e custo conjunto pendentes.")
        if use_researched_outings and researched_decisions.get(dest,{}).get("dates_incompatible") and fare_status.get(dest)=="adopted":
            fare_status[dest]="review"
        if fare_status.get(dest) == "review":
            pending.append("Hipótese direcional incompatível; estimativa reavaliada." if use_researched_outings else
                           "Hipótese direcional incompatível; referência histórica mantida até revisão.")
        destination_details[dest] = {
            "name": names[dest], "travelers": 2, "attraction_ids": tuple(entry["attraction_ids"]),
            "breakdown": tuple(rows), "known_brl": cumulative_brl - previous_brl if rows else None,
            "free_visits": tuple(attraction_index[key]["name"] for key in entry["attraction_ids"]
                                 if attraction_index[key]["ticket"]["status"] == "not_applicable"),
            "pending": tuple(pending), "conditional": tuple(readable(p) for p in entry["conditional"]),
            "directional_references": references.get(dest), "fare_adoption_state": fare_status.get(dest),
            "grouping_unresolved": grouped,
            **({"group_id":next(gid for gid,group in costs["group_details"].items()
                                if dest in group["scope"]["destinations"])} if dest in shared_destinations else {}),
            **({"financial_selection":researched_decisions.get(dest,{}),
                "coverage":"partial" if rows else "unknown"} if use_researched_outings else {}),
            "complementary_references": (researched_decisions[dest]["contextual_references"] if use_researched_outings else
                                         planning_references_for_destination(dest,supplementary)),
            "selected_ticket_research":tuple({**r,**({"included_in_budget":r["status"]=="official_published" and r.get("attraction_id") in
                researched_decisions[dest]["included_supplement_ids"]} if use_researched_outings else {})}
                for r in evidence_for_outing(dest,entry["attraction_ids"],supplementary)["items"]
                if r["category"]=="ticket" and r.get("attraction_id") in entry["attraction_ids"]
                and r["status"] in ("official_published","conditional") and r["amount"] is not None),
            "dining_references":tuple({**r,"included_in_budget":False}
                for r in evidence_for_outing(dest,entry["attraction_ids"],supplementary)["items"]
                if r["category"]=="dining" and r["status"]=="conditional" and r["amount"] is not None),
            "complementary_pending": ("Última milha e transporte local: quantidade/cobertura a confirmar",
                "Pernoite externo, apenas se necessário: confirmar noites e preço; não duplicar moradia principal",
                "Alimentação: FIN09A já cobre consumo na temporada; somente diferencial de ocasião comparável, ainda pendente"),
        }
        previous_brl = cumulative_brl
    group_details={}
    for gid,detail in sorted(costs.get("group_details",{}).items()):
        rows=[{**row} for row in detail["breakdown"]]
        for row in rows:
            before=_nonnegative_cents(convert_known_brl(cumulative,eur_fx,chf_fx))
            cumulative[row["currency"]]+=amount(row["known_eur"])
            after=_nonnegative_cents(convert_known_brl(cumulative,eur_fx,chf_fx))
            row.update(fx=eur_fx if row["currency"]=="EUR" else chf_fx,
                       amount_brl=float(after-before),rounding_basis="cumulative_cent_allocation")
            enriched_breakdown.append(row)
        cumulative_brl=_nonnegative_cents(convert_known_brl(cumulative,eur_fx,chf_fx))
        shared_amount=cumulative_brl-previous_brl if rows else None
        destination_amounts=[destination_details[d]["known_brl"] for d in detail["scope"]["destinations"]
                             if destination_details[d]["known_brl"] is not None]
        group_details[gid]={**detail,"breakdown":tuple(rows),"known_brl":shared_amount,
                            "destination_known_brl":sum(destination_amounts,Decimal(0)) if destination_amounts else None,
                            "total_known_brl":sum(destination_amounts,shared_amount or Decimal(0))
                                if destination_amounts or rows else None}
        previous_brl=cumulative_brl
    if available and previous_brl != known_brl:
        raise ValueError("Composição dos passeios por destino/grupo não reconciliada")
    for dest in ids:
        if dest not in shared_destinations and (grouped_journey(plan, dest, groups) or (use_researched_outings and researched_decisions.get(dest,{}).get("grouping_unresolved"))):
            missing.append("Percurso e custo agrupados a revisar: " + names[dest])
    for dest, status in fare_status.items():
        if status == "review":
            missing.append("Hipótese de transporte a revisar: " + names.get(dest, dest))
    if fare_error:
        missing.append(fare_error)
    if not available:
        missing.append("Seleção do roteiro indisponível; revise os destinos antigos")
    elif not ids:
        missing.append("Nenhum passeio europeu selecionado; valor não representa visitas futuras")
    partial = non_outing_total + known_brl if available else None
    ledger = None
    if composition is not None:
        rows = composition["rows"]
        outing_rows = [row for row in rows if row["key"] == "excursions"]
        if (not composition["composition_reconciled"]
                or composition["total_brl"] != _nonnegative_cents(result["total"])
                or len(outing_rows) != 1 or outing_rows[0]["amount_brl"] != original_outings):
            raise ValueError("Composição FIN03A não reconciliada; revise a referência")
        ledger = [{**row} for row in rows if row["key"] != "excursions"]
        if available:
            if use_researched_outings:
                ledger.append({**outing_rows[0],"label":"Passeios europeus selecionados",
                    "amount_brl":known_brl if costs.get("breakdown") else None,"delta_brl":None,
                    "category":"outings","decision_origin":"automatic","evidence_kind":"estimate" if costs.get("breakdown") else
                    "unknown" if ids else "not_applicable","coverage":"partial" if costs.get("breakdown") else "unknown" if ids else "not_applicable",
                    "historical_reference_brl":outing_rows[0]["original_brl"],
                    "origin":"Referências fundamentadas" if costs.get("breakdown") else "A pesquisar" if ids else "Não selecionado",
                    "detail":("Trechos compartilhados por grupo e ingressos por destino; sem provisão sobreposta." if group_details else
                              "Ida/retorno independentes; escolhas válidas preservadas. Sem retorno presumido ou provisão sobreposta."),
                    "provenance":tuple(enriched_breakdown)})
            else:
                ledger.append({**outing_rows[0], "label": "Passeios europeus selecionados",
                               "amount_brl": known_brl,
                               "delta_brl": known_brl - outing_rows[0]["original_brl"],
                               "origin": "Referências parciais do roteiro",
                               "detail": "Referências direcionais adotadas ou ida e volta histórica ilustrativa; custos pendentes não somados."})
            if sum((row["amount_brl"] for row in ledger if row["amount_brl"] is not None),Decimal(0)) != partial:
                raise ValueError("Composição FIN04A não reconciliada")

    interval = None
    if pending_range is not None:
        if not available or not ids or not missing:
            raise ValueError("Provisão adicional exige roteiro disponível com passeios pendentes")
        if len(pending_range) != 2:
            raise ValueError("Informe os dois extremos da hipótese")
        low, high = map(_nonnegative_cents, pending_range)
        if low > high:
            raise ValueError("A provisão mínima não pode exceder a máxima")
        interval = (partial + low, partial + high)
    if target is not None:
        target = _nonnegative_cents(target)
        if target <= 0:
            raise ValueError("Meta inválida")
    return {
        "available": available,
        "projection_mode":"grounded" if use_researched_outings or result.get("italy_estimate") is not None or result.get("stay_estimate") is not None else "historical",
        "base_id": plan["base_city"],
        "departure_date": plan["departure_date"],
        "budget_scenario": plan["budget_scenario"],
        "base_days": result["days"],
        "italy_days": plan["italy_days"],
        "italy_hypothesis_adopted": result.get("italy_decision_origin")=="adopted",
        "italy_hypothesis_applied": result.get("italy_override_brl") is not None or result.get("italy_estimate") is not None,
        "italy_decision_origin": result.get("italy_decision_origin","historical"),
        **({"italy_estimate_coverage":composition["italy_estimate_coverage"],
            "italy_reference_brl":composition["italy_reference_brl"],
            "italy_historical_fallback":composition["italy_historical_fallback"],
            "italy_estimate_blocker":composition.get("italy_estimate_blocker"),
            "italy_comparable_to_history":False,
            "italy_contingency_brl":composition.get("italy_contingency_brl",Decimal(0)),
            "italy_contingency_base_brl":composition.get("italy_contingency_base_brl",Decimal(0)),
            "italy_contingency_pct":composition.get("italy_contingency_pct",0)} if composition and "italy_estimate_coverage" in composition else {}),
        **({"stay_estimate_coverage":composition["stay_estimate_coverage"],
            "stay_automatic_keys":composition["stay_automatic_keys"],
            "stay_deposit_reference":composition.get("stay_deposit_reference")} if composition and "stay_estimate_coverage" in composition else {}),
        "destination_ids": ids,
        "known_by_currency": dict(known),
        "known_outings_brl": known_brl if available and (not use_researched_outings or costs.get("breakdown") or not ids) else None,
        **({"outing_estimate_coverage":"unknown" if not available else "partial" if costs.get("breakdown") else "unknown" if ids else "not_applicable",
            "outing_comparable_to_history":False} if use_researched_outings else {}),
        "removed_outing_amount_brl": original_outings,
        "inherited_outing_provision_brl": inherited,
        "removed_manual_outing_delta_brl": manual,
        "removed_catalog_excess_brl": excess,
        "destination_names": tuple(names[dest] for dest in ids),
        "basket": basket,
        "destination_details": destination_details,
        "group_details": group_details,
        "free_visits": free_visits,
        "price_state": price_state,
        "rows": ledger,
        "reference_label": composition["reference_label"] if composition else None,
        "reference_source": composition["source"] if composition else None,
        "other_pending": (tuple(composition["pending"]) if composition else ()) + tuple(
            f"Hipótese de {LABELS[kind].lower()} precisa de revisão: {v['reason']}; "
            +("projeção fundamentada reavaliada." if (kind=="italy" and result.get("italy_estimate")
                or kind in ("housing","food") and result.get("stay_estimate")) else "provisão histórica mantida.")
            for kind, v in (adoption_status or {}).items() if v["state"] == "review") + tuple(
            "Cotação privada precisa de revisão; referência automática reavaliada."
            for v in (private_quote_status or {}).values() if v["state"]=="review"),
        "adoption_status": adoption_status or {},
        **({"private_quote_status":private_quote_status} if private_quote_status else {}),
        "housing_conditions_pending": composition.get("housing_conditions_pending") if composition else None,
        "reference_tax_provision_brl":composition.get("reference_tax_provision_brl") if composition else None,
        "deposit_brl": composition["deposit_brl"] if composition else None,
        "italy_reference_days": composition["reference_italy_days"] if composition else None,
        "other_provisions_with_reserve_brl": non_outing_total,
        "reserve_brl": reserve,
        "partial_total_brl": partial,
        "conditional_range_brl": interval,
        "target_brl": target,
        "partial_difference_to_target_brl": partial - target if partial is not None and target is not None
            and not (result.get("italy_estimate") and result["italy_estimate"]["coverage"]!="complete")
            and not (result.get("stay_estimate") and result["stay_estimate"]["coverage"]!="complete")
            and not use_researched_outings else None,
        "range_difference_to_target_brl": tuple(v-target for v in interval) if interval is not None and target is not None
            and not (result.get("italy_estimate") and result["italy_estimate"]["coverage"]!="complete")
            and not (result.get("stay_estimate") and result["stay_estimate"]["coverage"]!="complete")
            and not use_researched_outings else None,
        "breakdown": tuple({**row, "item": next(
            ("Transporte " + names.get(plan["base_city"], plan["base_city"]) + " ↔ " + name
             for dest, name in names.items()
             if row["item"] == "Transporte " + plan["base_city"] + " ↔ " + dest),
            row["item"])} for row in (enriched_breakdown if use_researched_outings else costs.get("breakdown", ()))),
        "pending": tuple(dict.fromkeys(missing)),
        "conditional": tuple(conditional),
        "fx_eur": eur_fx,
        "fx_chf": chf_fx,
        "confirmed_2027": False,
        "complete": False,
    }


def simulation_evidence_inputs(plan, inputs, *, eur_fx, chf_fx, adopted_food=False, deposit=None):
    """Resolve only unedited categories of a simulated alternative.
    
    The caller still owns manual inputs and the single scenario_total calculation.
    A separate historical view retains its original arithmetic.
    """
    from stay_financial_projection import researched_stay_estimate
    from italy_financial_projection import researched_italy_estimate
    manual=set()
    if (inputs.get("rent_override_total_brl") is not None or inputs.get("rent_override_eur_month") is not None
            or inputs.get("rent_delta_brl") or inputs.get("housing_fee_brl")
            or inputs.get("included_housing_fee_brl") or deposit is not None):
        manual.add("housing")
    if adopted_food or inputs.get("groceries_override_eur_day") is not None:
        manual.add("groceries")
    if adopted_food or not inputs.get("use_budget_dining",True):
        manual.add("dining")
    if inputs.get("local_transport_delta_brl"):
        manual.add("transport")
    return {"stay_estimate":researched_stay_estimate(plan,eur_fx,chf_fx,manual_components=manual,
                manual_outings_weekly=inputs.get("outings_weekly",0) if not inputs.get("use_budget_dining",True) else None),
            "italy_estimate":None if inputs.get("italy_override_brl") is not None else researched_italy_estimate(plan,eur_fx)}
