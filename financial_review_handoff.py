"""FIN06B1 contextual navigation; never writes a financial adoption or TripPlan."""
from financial_quote_handoff import (plan_scope, simulation_draft, GENERAL_INPUTS, _local_keys,
    invalidate_local_assumptions, revoke_italy_approval, SIM_DRAFT, ACTIVE, PENDING,
    open_financial_quotes)
from ux64_navigation_model import select_public_task

REQUEST = "fin06b1_review_request"
FOCUS = "fin06b1_review_focus"
RESET = "fin06b1_reset_confirmed"
ENTRY = "fin06b1_simulation_entry"
KINDS = ("flight", "italy", "food", "housing", "outings", "simulation")


def request_review(state, plan, kind):
    if kind not in KINDS:
        raise ValueError("Categoria financeira desconhecida")
    if kind == "housing":
        from financial_adoption_model import decisions
        saved=decisions(state,plan).get("housing",{})
        row=saved.get("inputs",{}).get("row",{})
        if row:
            state["fin06b1_housing_review"]={"scope":plan_scope(plan,state.get("rec03a_identity")),"id":row["id"],"kind":row["kind"]}
        open_financial_quotes(state,"official")
        return
    if kind == "outings":
        state["fin06b1_outings_open"] = plan_scope(plan,state.get("rec03a_identity"))
        return
    state[REQUEST] = {"scope":plan_scope(plan,state.get("rec03a_identity")),"kind":kind}
    select_public_task(state,"Orçamento","Simulações")


def _start_current(state, plan, *, preserve_range=False):
    city, days = plan["base_city"],plan["total_days"]-plan["italy_days"]
    old_city = state.get("scenario_base_selected",city)
    old_days = state.get("ux_days_value",days)
    old_italy = state.get("fin05c_italy_days",plan["italy_days"])
    invalidate_local_assumptions(state,plan,old_city,old_days,city,days,
                                 old_italy=old_italy,italy=plan["italy_days"])
    for key in (*GENERAL_INPUTS,*_local_keys(old_city,old_days),*_local_keys(city,days)):
        state.pop(key,None)
    for key in list(state):
        if isinstance(key,str) and key.startswith(("fin02_","fin03b_") if preserve_range else ("fin02_","fin03b_","fin04a_")):
            state.pop(key,None)
    revoke_italy_approval(state)
    state.pop("_unified_previous_style",None)
    state.pop("ux94_simulation_city",None)
    state.pop("fin06b1_review_fx",None)
    state.pop("fin06b1_food_fx",None)
    for key in (SIM_DRAFT,ACTIVE,PENDING,"fin05c_distribution_draft","rec03a_rec04_context"):
        state.pop(key,None)
    state.update(ux_mode="Simulação",ux_mode_value="Simulação",ux127_custom_simulation=True,
                 scenario_base_selected=city,scenario_sidebar=city,ux_last_candidate=city,
                 ux_days=days,ux_days_value=days,unified_stay=days,
                 unified_scenario=plan["budget_scenario"],fin05c_italy_days=plan["italy_days"])


def confirm_reset(state, plan, kind="simulation"):
    state[REQUEST]={"scope":plan_scope(plan,state.get("rec03a_identity")),"kind":kind}
    state[RESET]=True


def cancel_review(state):
    state.pop(REQUEST,None)
    state.pop(RESET,None)


def apply_review(state, plan):
    """Return a pending category only when a reset would discard another alternative."""
    request=state.get(REQUEST)
    if not request:
        return None
    scope=plan_scope(plan,state.get("rec03a_identity"))
    if request.get("scope")!=scope or request.get("kind") not in KINDS:
        cancel_review(state)
        return None
    kind=request["kind"]
    draft=simulation_draft(state,plan)
    reset=state.pop(RESET,False)
    if draft and not reset:
        if kind=="simulation":
            cancel_review(state)
            return None
        # Any existing alternative may contain edited amounts even if its
        # city/days match. Do not discard or replace it without consent.
        return kind
    _start_current(state,plan)
    if kind in ("food","italy"):
        state["fin06b_inherit_"+kind]=False
    state[ENTRY]=scope
    state[FOCUS]={"scope":scope,"kind":kind}
    if kind=="food":
        from financial_adoption_model import decisions
        record=decisions(state,plan).get("food",{})
        value=record.get("value",{})
        if value:
            state.update(ux127_use_budget_dining=value["use_budget_dining"],unified_style="Personalizado",
                         unified_outings=int(value["outings"]),unified_outing_cost=max(15,min(150,int(value["spend"]))),
                         fin01_grocery_override=value["groceries_eur_day"] is not None,
                         fin06b_common_grocery=value["reference"] is not None)
            if value["groceries_eur_day"] is not None:
                state["fin01_grocery_daily"]=float(value["groceries_eur_day"])
            state["fin06b1_review_fx"]=record["eur_fx"]
    cancel_review(state)
    return None


def review_focus(state,plan):
    entry=state.get(FOCUS)
    if entry and entry.get("scope")==plan_scope(plan,state.get("rec03a_identity")):
        return entry["kind"]
    return None


def enter_simulations(state,plan):
    """Default once per plan/window; respect explicit read-only mode and handoffs."""
    scope=plan_scope(plan,state.get("rec03a_identity"))
    previous=state.get(ENTRY)
    if previous==scope:
        return
    state[ENTRY]=scope
    active=state.get(ACTIVE)
    if state.get(REQUEST) or simulation_draft(state,plan) or (isinstance(active,dict) and active.get("scope")==scope):
        return
    from rec04_simulation_handoff import valid_context, CONTEXT
    handoff=valid_context(state)
    if handoff is not None:
        if previous is not None:
            # Clear the obsolete alternative, then keep the explicit candidate
            # selected in the new, validated recommendation context.
            _start_current(state,plan)
            city=handoff["city_id"]
            state.update(scenario_base_selected=city,scenario_sidebar=city,ux_last_candidate=city)
            state[CONTEXT]=handoff
        return
    _start_current(state,plan,preserve_range=previous is None)


def housing_review(state,plan):
    request=state.pop("fin06b1_housing_review",None)
    return request if request and request.get("scope")==plan_scope(plan,state.get("rec03a_identity")) else None
