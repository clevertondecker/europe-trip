"""FIN05D: scoped, session-only navigation and drafts, never persisted prices."""
from hashlib import sha256
from copy import deepcopy
from housing_finance_model import evidence_token
from rec08_economic_comparison_model import housing_window

ITALY_DAYS = "fin05c_italy_days"
ITALY_SCOPE = "fin05c_italy_scope"
PENDING = "fin05d_pending"
ACTIVE = "fin05d_active"
ERROR = "fin05d_error"
SIM_DRAFT = "fin05d_simulation_draft"
PUBLIC_KINDS = ("historical_rec06", "historical_expanded", "monthly_data47b", "structured")
PRIVATE_KINDS = ("assisted", "simple")
GENERAL_INPUTS = ("unified_scenario", "fin07a_simulation_mode", "ux127_use_budget_dining", "unified_style",
                  "unified_outings", "unified_outing_cost", "unified_fx", "fin01_chf_fx",
                  "fin01_fx_override", "fin01_grocery_override", "fin01_grocery_daily", "fin06b_common_grocery", "fin06b_simulation_basis", "fin06b_inherit_housing",
                  "fin06b_inherit_italy", "fin06b_inherit_food",
                  "fin06b1_review_fx", "fin06b1_food_fx",
                  "fin01_reserve_override", "fin01_reserve", "fin01_compare_target",
                  "fin01_target", "unified_flight_extra", "fin06c3_airfare_handoff", "budget_use_attraction_cost")
LOCAL_INPUTS = ("unified_override_rent", "unified_rent_extra", "unified_transit_extra",
                "unified_tour_extra")


def open_financial_quotes(state, context):
    """Explicit one-shot intent; direct navigation keeps the user's filters."""
    if context not in ("official", "alternative"):
        raise ValueError("Contexto financeiro inválido")
    state["fin05c_quotes_intent"] = context
    from ux64_navigation_model import select_public_task
    select_public_task(state, "Orçamento", "Cotações")


def plan_scope(plan, identity):
    return (identity, plan["plan_id"], plan["base_city"], plan["departure_date"],
            plan["total_days"], plan["italy_days"])


def window_for_days(plan, days, italy_days=None):
    if type(days) is not int or not 30 <= days <= 80:
        raise ValueError("Duração da alternativa inválida")
    italy_days = plan["italy_days"] if italy_days is None else italy_days
    if type(italy_days) is not int or not 8 <= italy_days <= 15:
        raise ValueError("Duração italiana inválida")
    return housing_window({**plan, "italy_days": italy_days, "total_days": italy_days + days})


def row_token(row, window, scope):
    return evidence_token({k: v for k, v in row.items() if k != "related_observations"},
                          window, scope)


def editor_namespace(plan, identity, base_id, window):
    return "fin02_" + sha256(repr(((plan["plan_id"], identity, base_id), window)).encode()).hexdigest()[:20] + "_"


def _local_keys(city, days=None):
    return (*LOCAL_INPUTS, "unified_rent_month_" + city,
            "rec04_housing_terms_" + city, "rec04_fees_" + city, "rec04_deposit_" + city,
            "fin01_fee_mode_" + city, "fin01_fee_covered_" + city,
            *(() if days is None else ("fin01_months_enabled_"+city+"_"+str(days),
                                       "fin01_months_"+city+"_"+str(days))))


def revoke_italy_approval(state):
    for key in list(state):
        if isinstance(key, str) and key.startswith("fin03b_apply_"):
            state.pop(key, None)
    draft = state.get("fin03b_core_draft")
    if isinstance(draft, dict):
        state["fin03b_core_draft"] = {**draft, "values": {
            k: v for k, v in draft.get("values", {}).items()
            if not k.startswith("fin03b_apply_")}}
    state["fin03b_revoke_core_approval"] = True


def housing_snapshot(report):
    """Transient memory of the actual ledger, not an independent estimate."""
    from decimal import Decimal
    from money_units import money_delta
    if not report or not report.get("available"):
        return None
    keys=("rent","housing_fees","utilities","covered_fees")
    rows={}
    for row in report.get("rows") or ():
        if row["key"] not in keys:
            continue
        if row["key"] in rows:
            raise ValueError("Rubrica de moradia duplicada")
        rows[row["key"]]=deepcopy(row)
    if rows.get("rent",{}).get("amount_brl") is None:
        return None
    values={key:None if rows.get(key,{}).get("amount_brl") is None
            else money_delta(rows[key]["amount_brl"]) for key in keys}
    gross=sum((values[k] for k in keys[:3] if values[k] is not None),Decimal(0))
    credit=values["covered_fees"]
    return {"basis":[report["budget_scenario"],report["fx_eur"],report["fx_chf"],
                     report.get("reference_tax_provision_brl")],
            "base_id":report["base_id"],"window":housing_window({
                "departure_date":report["departure_date"],"italy_days":report["italy_days"],
                "total_days":report["italy_days"]+report["base_days"]}),
            "rent":values["rent"],"fees":values["housing_fees"],"utilities":values["utilities"],
            "covered":None if credit is None else -credit,
            "gross_brl":gross,"net_brl":gross+(credit if credit is not None else Decimal(0)),
            "deposit_brl":report.get("deposit_brl"),
            "conditions_pending":report.get("housing_conditions_pending"),
            "rows":rows,
            "coverage":{k:rows.get(k,{}).get("coverage","not_itemized") for k in keys}}


def remember_simulation(state, plan, city, days, custom, housing=None):
    if not custom:
        state.pop(ITALY_DAYS, None)
        state.pop(ITALY_SCOPE, None)
        state.pop("fin05c_distribution_draft", None)
        state.pop(SIM_DRAFT, None)
        return
    state[ITALY_SCOPE] = plan_scope(plan, state.get("rec03a_identity"))
    keys = (*GENERAL_INPUTS, *_local_keys(city, days))
    state[SIM_DRAFT] = {"scope": plan_scope(plan, state.get("rec03a_identity")),
                        "city": city, "days": days, "italy_days": state.get("fin05c_italy_days", plan["italy_days"]), "housing": deepcopy(housing),
                        "values": {k: deepcopy(state[k]) for k in keys if k in state}}


def simulation_draft(state, plan):
    draft = state.get(SIM_DRAFT)
    if (isinstance(draft, dict) and draft.get("scope") == plan_scope(plan, state.get("rec03a_identity"))
            and state.get("ux_mode_value") == "Simulação"):
        return draft
    return None


def invalidate_local_assumptions(state, plan, old_city, old_days, city, days, *, old_italy=None, italy=None):
    """One transition policy for direct edits and quote handoffs."""
    old_italy = plan["italy_days"] if old_italy is None else old_italy
    italy = plan["italy_days"] if italy is None else italy
    if old_italy != italy:
        revoke_italy_approval(state)
        state.pop("fin05c_distribution_draft", None)
    if (old_city, old_days, old_italy) == (city, days, italy):
        return False
    for key in set((*_local_keys(old_city, old_days), *_local_keys(city, days))):
        state.pop(key, None)
    state["unified_override_rent"] = False
    for base, duration, italian in ((old_city, old_days, old_italy), (city, days, italy)):
        _clear_editor(state, editor_namespace(plan, state.get("rec03a_identity"), base,
                                             window_for_days(plan, duration, italian)))
    state.pop(ACTIVE, None)
    return True


def restore_simulation(state, plan):
    draft = simulation_draft(state, plan)
    scope = plan_scope(plan, state.get("rec03a_identity"))
    if state.get(ITALY_SCOPE) != scope:
        state.pop(ITALY_DAYS, None)
        state.pop("fin05c_distribution_draft", None)
        state[ITALY_SCOPE] = scope
        revoke_italy_approval(state)
    if draft is None:
        state.pop(ITALY_DAYS, None)
        state.pop(SIM_DRAFT, None)
        return False
    city = state.get("scenario_base_selected", plan["base_city"])
    days = state.get("ux_days_value", plan["total_days"]-plan["italy_days"])
    old_italy = draft.get("italy_days", plan["italy_days"])
    italy = state.setdefault("fin05c_italy_days", old_italy)
    changed = invalidate_local_assumptions(state, plan, draft["city"], draft["days"], city, days,
                                           old_italy=old_italy, italy=italy)
    for key, value in draft["values"].items():
        if key not in state and (key in GENERAL_INPUTS or not changed):
            state[key] = deepcopy(value)
    if changed:
        remember_simulation(state, plan, city, days, True)
    return changed


def private_allowed(state, plan, kind):
    identity = state.get("rec03a_identity")
    if kind == "simple":
        context = state.get("ux38_context")
        return (isinstance(context, tuple) and len(context) == 2 and context[0] == identity
                and state.get("ux38_quotes") is not None
                and not state.get("ux38_refresh_failed", False))
    if kind == "assisted":
        return state.get("housing01_context") == (identity, plan["plan_id"])
    return kind in PUBLIC_KINDS or kind is None


def request_reference(state, plan, row, window, italy_days=None):
    scope = plan_scope(plan, state.get("rec03a_identity"))
    days = window["nights"] + 1
    italy_days = plan["italy_days"] if italy_days is None else italy_days
    if (row["kind"] not in (*PUBLIC_KINDS, *PRIVATE_KINDS)
            or not private_allowed(state, plan, row["kind"]) or not row["applicable"] or row["amount"] is None
            or (row["kind"] == "simple" and row.get("quote", {}).get("plan_id") != plan["plan_id"])
            or window != window_for_days(plan, days, italy_days)):
        raise ValueError("Referência não elegível para esta janela")
    state[PENDING] = {"scope": scope, "base_id": row["base_id"], "id": row["id"],
                      "kind": row["kind"], "days": days, "italy_days": italy_days,
                      "token": row_token(row, window, scope), "window": dict(window)}


def _clear_editor(state, ns):
    for key in list(state):
        if isinstance(key, str) and key.startswith(ns):
            state.pop(key, None)


def apply_reference_request(state, plan):
    pending = state.pop(PENDING, None)
    if pending is None:
        return False
    from base_scenario_model import base_options
    try:
        valid = (isinstance(pending, dict)
                 and pending.get("scope") == plan_scope(plan, state.get("rec03a_identity"))
                 and pending.get("window") == window_for_days(plan, pending.get("days"), pending.get("italy_days"))
                 and pending.get("base_id") in {x["id"] for x in base_options(include_candidates=True)}
                 and private_allowed(state, plan, pending.get("kind")))
    except (KeyError, TypeError, ValueError):
        valid = False
    if not valid:
        state.pop(ACTIVE, None)
        state[ERROR] = "A referência selecionada perdeu a compatibilidade com o roteiro."
        return False
    city, days = pending["base_id"], pending["days"]
    ns = editor_namespace(plan, state.get("rec03a_identity"), city, pending["window"])
    previous = state.get(ACTIVE)
    same = isinstance(previous, dict) and all(previous.get(k) == v for k, v in pending.items())
    # Re-entering the same evidence preserves its reviewed draft. A new
    # reference, changed source, city or window always needs a new confirmation.
    draft = simulation_draft(state, plan)
    old_city = state.get("scenario_base_selected", plan["base_city"])
    old_days = state.get("ux_days_value", plan["total_days"] - plan["italy_days"])
    if draft:
        old_city, old_days = draft["city"], draft["days"]
        for key in GENERAL_INPUTS:
            if key in draft["values"]:
                state.setdefault(key, deepcopy(draft["values"][key]))
    old_italy = draft.get("italy_days", plan["italy_days"]) if draft else plan["italy_days"]
    italy = pending.get("italy_days", plan["italy_days"])
    changed = invalidate_local_assumptions(state, plan, old_city, old_days, city, days,
                                           old_italy=old_italy, italy=italy)
    state["fin05c_italy_days"] = italy
    if not changed and draft:
        for key in _local_keys(city, days):
            if key in draft["values"]:
                state.setdefault(key, deepcopy(draft["values"][key]))
    if changed or not same:
        _clear_editor(state, ns)
        state[ACTIVE] = {**pending, "fresh": True, "draft": {}}
        if draft and not changed:
            state[ACTIVE]["previous_housing"] = deepcopy(draft.get("housing"))
        state["unified_override_rent"] = False
    state.update(scenario_base_selected=city, scenario_sidebar=city,
                 ux_last_candidate=city, ux_mode="Simulação", ux_mode_value="Simulação",
                 ux_days=days, ux_days_value=days, unified_stay=days)
    state.pop("rec03a_rec04_context", None)
    # The old snapshot must not restore incompatible local values on entry.
    remember_simulation(state, plan, city, days, True)
    # Only an accepted reference changes the visual stage. ACTIVE is not a
    # navigation command on later reruns.
    from financial_review_handoff import select_review_stage
    select_review_stage(state, "housing")
    from ux64_navigation_model import select_public_task
    select_public_task(state, "Orçamento", "Simulações")
    return True


def active_reference(state, plan, base_id, window):
    ctx = state.get(ACTIVE)
    if not isinstance(ctx, dict):
        return None
    if (ctx.get("scope") != plan_scope(plan, state.get("rec03a_identity"))
            or ctx.get("base_id") != base_id or ctx.get("window") != window
            or not private_allowed(state, plan, ctx.get("kind"))):
        _clear_editor(state, editor_namespace(plan, state.get("rec03a_identity"),
                                             ctx["base_id"], ctx["window"]))
        state.pop(ACTIVE, None)
        return None
    return ctx


def matching_reference(ctx, rows, window):
    if ctx is None or ctx.get("id") is None:
        return None
    return next((r for r in rows if r["id"] == ctx["id"] and r["base_id"] == ctx["base_id"]
                 and r["applicable"] and r["kind"] == ctx["kind"]
                 and row_token(r, window, ctx["scope"]) == ctx["token"]), None)


def load_housing_references(window, plan_id, *, market=(), simple=(), research=None):
    """FIN02 and Cotações consume the same validated adapters."""
    from base_research_expanded_model import load_research
    from data26a_housing_evidence_model import project_housing_evidence
    from rec06_base_research_model import load_rec06
    from housing_finance_model import housing_finance_options
    research = load_research(include_candidates=True) if research is None else research
    return research, housing_finance_options(window, research, project_housing_evidence(research=research),
                                             load_rec06(), market, simple, plan_id)

def switch_editor_reference(state, ctx, row, window, rendered):
    """Retain the journey and selection, but never another property's approval."""
    if row is None:
        ctx = {**ctx, "id": None, "kind": None, "token": None}
    else:
        ctx = {**ctx, "id": row["id"], "kind": row["kind"],
               "token": row_token(row, window, ctx["scope"])}
    ctx.update(fresh=False, draft=dict(rendered))
    state[ACTIVE] = ctx
    return ctx
