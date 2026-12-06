"""REC03B: validated one-shot handoffs across existing areas, session only.

Keys use REC03A's namespace so its account/restore invalidation also clears
all REC03B context. The wishlist and TripPlan remain authoritative.
"""
from __future__ import annotations

from copy import deepcopy
from recommendation_scope_model import reconcile_scope
from ux64_navigation_model import select_public_task
from ux_navigation import set_task

PENDING = "rec03a_handoff_pending"
CONTEXT = "rec03a_handoff_context"
ERROR = "rec03a_handoff_error"
PREVIOUS = "rec03a_handoff_previous_manual"
CHOICE = "rec03a_handoff_base_selection"
SCOPE = "rec03a_scope"


def reconcile_comparison_selection(state, selected):
    """Invalidate only DATA47E, whose context includes the comparison selection.

    Observe even 0/1/overlimit selections. REC08 adopted hypotheses intentionally
    retain their different shared-basket contract across comparison/simulation.
    """
    current=list(selected)
    previous=state.get("rec03a_scenario_selection")
    if previous!=current:
        # First observation also clears old deployments' unbound scenario
        # state; it cannot establish that the selection was unchanged.
        for key in list(state.keys()):
            if isinstance(key,str) and key.startswith("data47e_") and key!="data47e_documentary_details":
                state.pop(key,None)
        state["rec03a_scenario_selection"]=current


def set_comparison_selection(state, selected):
    selected=list(selected)
    if state.get(CHOICE)!=selected:
        reconcile_comparison_selection(state,selected)
        state[CHOICE]=selected


def _ids(value, allowed, *, minimum=1, maximum=None):
    if (not isinstance(value, list) or len(value) < minimum
            or (maximum is not None and len(value) > maximum)
            or any(not isinstance(x, str) or x not in allowed for x in value)
            or len(set(value)) != len(value)):
        raise ValueError("Seleção inválida ou desatualizada.")
    return list(value)


def validate_handoff(scope, interests, discovery, research, bases, kind):
    """Do not infer stages, include new interests or truncate a confirmed scope."""
    # manual is a read-only compatibility token for pre-UX128 pending requests.
    if kind not in ("manual", "profile", "map", "planning"):
        raise ValueError("Destino do encaminhamento inválido.")
    checked = reconcile_scope(interests, scope, discovery)
    if checked["state"] != "ready" or checked["scope"] != scope:
        raise ValueError("A lista mudou. Revise o escopo antes de continuar.")
    ids = {c["id"] for c in research["cities"]}
    if kind=="planning":
        if bases!=[]:
            raise ValueError("Planejamento não seleciona uma base.")
        chosen=[]
    else:
        chosen = _ids(bases, ids, minimum=2 if kind=="manual" else 1,
                      maximum=5 if kind=="manual" else 1)
    return {"kind":kind, "base_ids":chosen, "scope":deepcopy(scope)}


def planning_handoff_projection(context, plan, interests, discovery, catalog):
    """Use #195 eligibility, limited to the confirmed REC02 stage and scope."""
    from itinerary_flow_model import FRANCE_STAGE
    from ux_planning_journey_model import project_planning
    from ux502_destination_interests_model import comparison_document
    view=project_planning(plan,comparison_document(interests,discovery),discovery,catalog)
    wanted=set(context["scope"]["destination_ids"])
    eligible=[r["id"] for r in view["batches"][FRANCE_STAGE]["eligible"] if r["id"] in wanted]
    unsupported=[r["id"] for r in view["unsupported"] if r["id"] in wanted]
    included=[r["id"] for r in view["rows"] if r["id"] in wanted]
    other_stage=sorted(wanted-set(eligible)-set(unsupported)-set(included))
    return {"eligible":eligible,"unsupported":unsupported,"included":included,
            "other_stage":other_stage,
            "action":"build" if eligible else "review" if view["rows"] else "wishlist"}


def queue_handoff(state, kind, bases):
    """Only button callbacks request a transition; no widget writes here."""
    state[PENDING] = {"kind":kind,"base_ids":deepcopy(bases),
                      "scope":deepcopy(state.get(SCOPE))}


def queue_restore_manual(state):
    state[PENDING] = {"kind":"restore_manual"}


def apply_handoff(state, *, interests=None, discovery=None, research=None):
    """Consume BEFORE relevant Streamlit widgets. No changes if validation fails."""
    request=state.pop(PENDING,None)
    if request is None:
        return None
    from comparison_destinations_model import session_comparison_interests
    from trip01_supplemental_discovery import build_exploration_discovery
    from base_research_expanded_model import load_research
    try:
        if not isinstance(request,dict):
            raise ValueError("Encaminhamento inválido.")
        interests=session_comparison_interests(state, interests)
        if discovery is None:
            discovery=build_exploration_discovery()
        if research is None:
            research=load_research(include_candidates=True)
        kind=request.get("kind")
        if kind=="restore_manual":
            # Old queued restore cannot replace a newer canonical selection.
            from ux128_comparison_migration import migrate_legacy_comparison
            migrate_legacy_comparison(state,interests,discovery,research)
            select_public_task(state,"Explorar","Comparar bases")
            state["ux112_active_view"]="Minha comparação"
            state["ux112_active_view_shadow"]="Minha comparação"
            state.pop(ERROR,None)
            return kind
        if request.get("scope")!=state.get(SCOPE):
            raise ValueError("O escopo mudou. Revise as sugestões.")
        from comparison_destinations_model import from_state
        projected=from_state(state,discovery) if "advisor_plan" in state and "plan_id" in (request.get("scope") or {}).get("snapshot",{}) else interests
        context=validate_handoff(request.get("scope"),projected,discovery,research,
                                 request.get("base_ids"),kind)
        if kind=="manual":
            # Validated old handoff opens the existing modern comparison.
            # Do not overwrite a newer explicit canonical selection.
            if CHOICE not in state:
                set_comparison_selection(state,context["base_ids"])
            select_public_task(state,"Explorar","Comparar bases")
            state["ux112_active_view"]="Minha comparação"
            state["ux112_active_view_shadow"]="Minha comparação"
        elif kind=="profile":
            set_task(state,"Explorar","Cidades-base")
            state["ux40_selected_city"]=context["base_ids"][0]
            state["expanded_bases_detail_city"]=context["base_ids"][0]
        elif kind=="planning":
            from attractions_model import load_attractions
            from itinerary_flow_model import FRANCE_STAGE
            from ux_planning_journey_ui import request_planning
            plan=state["advisor_plan"]
            projected=planning_handoff_projection(context,plan,interests,discovery,load_attractions())
            if projected["action"]=="wishlist":
                select_public_task(state,"Explorar","Minha lista")
            else:
                request_planning(state,projected["action"],FRANCE_STAGE)
        else:
            select_public_task(state,"Explorar","Mapa")
        if kind=="manual":
            state.pop(CONTEXT,None)
        else:
            state[CONTEXT]=context
        state.pop(ERROR,None)
        return kind
    except (ValueError,KeyError,TypeError,ImportError,OSError):
        state[ERROR]="Não foi possível abrir esta seleção. Revise as cidades e o escopo."
        return None


def current_context(state, kind, *, interests, discovery, research):
    context=state.get(CONTEXT)
    if not isinstance(context,dict) or context.get("kind")!=kind:
        return None
    if context.get("scope")!=state.get(SCOPE):
        return None
    try:
        from comparison_destinations_model import from_state, session_comparison_interests
        projected=from_state(state,discovery) if "plan_id" in context["scope"].get("snapshot",{}) else session_comparison_interests(state, interests)
        return validate_handoff(context["scope"],projected,discovery,research,
                                context["base_ids"],kind)
    except (ValueError,KeyError,TypeError):
        return None


def contextual_points(context, plan, *, discovery, research, exploration, catalog, map_data=None):
    """Use the same geometry as the general map, only for contextual IDs."""
    from rail_evidence_unified_model import canonical_place
    from itinerary_flow_model import selected_rows
    from ux93_map_projection import build_planning_map_catalog, map_identity
    from trip01_supplemental_discovery import build_trip_discovery
    from data_model import load_data
    from itinerary_planner import load_itinerary
    from catalog import build_catalog

    wanted={canonical_place(key) for key in context["scope"]["destination_ids"]}
    candidate=canonical_place(context["base_ids"][0])
    official=canonical_place(plan["base_city"])
    planned={canonical_place(row["id"]) for row in selected_rows(plan,catalog)}
    names={canonical_place(c["id"]):c for c in discovery["destinations"]}
    names.update({canonical_place(c["id"]):c for c in research["cities"]})
    map_data=load_data() if map_data is None else map_data
    historical=build_catalog(map_data["places"],load_itinerary(),catalog["destinations"])
    full=build_planning_map_catalog(historical,build_trip_discovery(european=discovery),
                                   exploration=exploration,research=research)
    indexed={map_identity(row["id"]):row for row in full}
    points=[]
    missing=[]
    for key in sorted(wanted|{candidate,official}):
        roles=[]
        if key==candidate: roles.append("Base candidata")
        if key==official: roles.append("Base oficial")
        if key in wanted: roles.append("Destino desejado no escopo")
        if key in planned: roles.append("Destino já no roteiro")
        row=indexed.get(map_identity(key))
        if row is None:
            missing.append(names.get(key,{}).get("name",key))
            continue
        meta=names.get(key,row)
        status="roteiro_proposto" if key==official or key in planned else (
            "candidata" if key==candidate else "opcional")
        points.append({"id":key,"name":meta["name"],"country":meta["country"],
                       "lat":row["lat"],"lon":row["lon"],"status":status,"role":" · ".join(roles)})
    return points,missing
