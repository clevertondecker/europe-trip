"""Central Streamlit-session adapter to one canonical, versioned TripPlan.

No API writes happen here. A user interaction creates one revision and copies
read-only compatibility projections for older UI components.
"""
from __future__ import annotations
from copy import deepcopy
import streamlit as st
from planning_store import (create_from_legacy,change_plan,set_package,
                            add_assignment,remove_assignment,
                            sync_legacy_view,summary)
from trip_plan_model import new_plan
from plan_read_models import legacy_plan_projection
from attractions_model import load_attractions
from catalog_plan_validation import allowed_attractions

def bootstrap()->dict:
    """Initialize early, before navigation/widgets are rendered."""
    if "advisor_plan" not in st.session_state:
        try:
            plan=create_from_legacy(st.session_state)
        except (ValueError,KeyError,TypeError):
            plan=new_plan()
        st.session_state["advisor_plan"]=plan
    plan=st.session_state["advisor_plan"]
    # Initialize compatibility keys only before widget instantiation.
    # Existing widget keys must not be overwritten during reruns.
    for key,value in legacy_plan_projection(plan).items():
        if key not in st.session_state:
            st.session_state[key]=deepcopy(value)
    return plan

def active_plan()->dict:
    return bootstrap()

def _commit(next_plan:dict)->dict:
    before=bootstrap()
    if next_plan==before:return before
    # Reconcile the existing sidecar at the explicit mutation boundary, not on read.
    groups=st.session_state.get("ux48_weekend_groups")
    from ux48_weekend_groups_model import prepare_plan_groups
    reconciled=prepare_plan_groups(before,next_plan,groups,load_attractions()) if groups is not None else None
    from financial_adoption_model import reconcile_session_fares
    reconcile_session_fares(st.session_state,before,next_plan,groups,reconciled)
    st.session_state["advisor_plan"]=next_plan
    if reconciled!=groups:
        st.session_state["ux48_weekend_groups"]=reconciled
        st.session_state["ux48_weekend_message"]="Agrupamentos ajustados às mudanças do roteiro; revise datas e destinos."
    sync_legacy_view(next_plan,st.session_state)
    if before["base_city"]!=next_plan["base_city"]:
        new_base=next_plan["base_city"]
        # Do not mutate an instantiated widget; only set a different value
        # when changed in another page or before the control is rendered.
        if st.session_state.get("explore_base")!=new_base:
            st.session_state["explore_base"]=new_base
        city_name=new_base.capitalize()
        if st.session_state.get("unified_city")!=city_name:
            st.session_state["unified_city"]=city_name
    if before["budget_scenario"]!=next_plan["budget_scenario"]:
        if st.session_state.get("unified_scenario")!=next_plan["budget_scenario"]:
            st.session_state["unified_scenario"]=next_plan["budget_scenario"]
    st.session_state.pop("advisor_proposals",None)
    st.session_state.pop("ux35_proposals",None)
    st.session_state.pop("ux35_review_proposal",None)
    st.session_state.pop("ux35_confirm_ack",None)
    st.session_state["advisor_local_changed"]=True
    st.session_state["ux36_cloud_dirty"]=True
    # UX75: changes never queue automatic publication to a public repository.
    st.session_state["advisor_autosave_pending"]=False
    return next_plan

def save_weekend_groups(value, message="Agrupamentos atualizados"):
    """Confirmed session mutation; private persistence remains explicit."""
    previous=st.session_state.get("ux48_weekend_groups")
    if previous!=value:
        from financial_adoption_model import reconcile_session_fares
        plan=bootstrap()
        reconcile_session_fares(st.session_state,plan,plan,previous,value)
        st.session_state.pop("ux35_review_proposal",None)
        st.session_state.pop("ux35_proposals",None)
        st.session_state.pop("ux35_confirm_ack",None)
    st.session_state["ux48_weekend_groups"]=value
    st.session_state["ux36_cloud_dirty"]=True
    st.session_state["ux48_weekend_message"]=message + (
        ". Alteração registrada nesta sessão. Salve uma cópia privada ou exporte "
        "um backup para preservar as alterações. Reservas continuam a confirmar.")


def confirm_financial_review(data,source_live,review,candidate,*,confirmed=False,
                             candidate_groups=None,eur_fx=6.3,chf_fx=7.1,group_message=None):
    """Revalidate the reviewed domain action, then commit once to the session.

    The caller supplies the same candidate action, not a saved financial
    total. Cancellation never enters the mutation path. This does not
    publish a private backup or imply successful remote persistence.
    """
    if not confirmed:
        return None
    from financial_comparison_model import review_itinerary_change,require_current_review
    from financial_adoption_model import decisions
    before=bootstrap()
    records=decisions(st.session_state,before)
    collection=None
    if records.get("private_quotes"):
        from quote_research_ui import read_current_private_quotes
        collection=read_current_private_quotes()
    refreshed=review_itinerary_change(data,source_live,before,candidate,
        identity=st.session_state.get("rec03a_identity"),
        groups=st.session_state.get("ux48_weekend_groups"),candidate_groups=candidate_groups,
        adoptions=records,eur_fx=eur_fx,chf_fx=chf_fx,
        private_quote_collection=collection)
    require_current_review(review,refreshed)
    if refreshed["group_only"]:
        save_weekend_groups(refreshed["groups"],group_message or "Agrupamentos atualizados")
    else:
        _commit(refreshed["candidate"])
    return refreshed


def accept_approved_plan(next_plan:dict)->dict:
    """Adopt a reviewed optimizer proposal; may queue opt-in persistence."""
    return _commit(next_plan)

def validate_timing_groups(before:dict,candidate:dict)->None:
    groups=st.session_state.get("ux48_weekend_groups")
    if groups is not None:
        from ux48_weekend_groups_model import validate_plan_timing_groups
        validate_plan_timing_groups(before,candidate,groups,load_attractions())


def update_fields(**changes)->dict:
    before=bootstrap()
    candidate=change_plan(before,changes)
    validate_timing_groups(before,candidate)
    return _commit(candidate)

def select_package(destination:str,items:list[str])->dict:
    # Enforce catalog membership at the canonical UI mutation boundary.
    catalog=load_attractions()
    destinations={d["id"] for d in catalog["destinations"]}
    valid=allowed_attractions(catalog,destination)
    return _commit(set_package(bootstrap(),destination,items,
                               valid_destinations=destinations,
                               valid_attractions=valid))

def commit_outing(destination:str,attraction_ids:list[str],
                  period:str|None=None,*,confirmed:bool=False):
    """Confirmed canonical change plus structured feedback for every UI entry."""
    from ux45_outing_contract import apply_outing
    next_plan,result=apply_outing(bootstrap(),load_attractions(),destination,
                                  attraction_ids,period,confirmed=confirmed)
    _commit(next_plan)
    return result



def commit_undated_destinations(destinations:list[str],stage:str,*,
                                confirmed:bool=False)->dict:
    """Single confirmed, atomic selection from wishlist to canonical TripPlan."""
    if not confirmed:
        raise ValueError("Confirme os destinos antes de incluir no roteiro")
    from itinerary_flow_model import add_undated_choices
    next_plan=add_undated_choices(bootstrap(),load_attractions(),destinations,stage)
    return _commit(next_plan)


def delete_outing(destination:str,*,confirmed:bool=False):
    """Explicit removal including assigned dates; Italy remains stage-specific."""
    from ux45_outing_contract import remove_outing
    next_plan,result=remove_outing(bootstrap(),load_attractions(),destination,
                                   confirmed=confirmed)
    _commit(next_plan)
    return result


def schedule_italy_visit(destination:str,day:str|None)->dict:
    """Precise Italian day, optional and independent from French assignments."""
    from itinerary_flow_model import schedule_italy_day
    return _commit(schedule_italy_day(bootstrap(),load_attractions(),
                                      destination,day))


def accept_italy_starter(variant:str,*,confirmed:bool=False,configuration:dict|None=None,
                         remove_destinations:list[str]|None=None,
                         new_visit_destinations:list[str]|None=None,
                         new_visit_attractions:dict[str,list[str]]|None=None)->dict:
    from itinerary_flow_model import adopt_italy_starter
    before=bootstrap()
    candidate=adopt_italy_starter(before,load_attractions(),variant,
                                  confirmed=confirmed,configuration=configuration,
                                  remove_destinations=remove_destinations,new_visit_destinations=new_visit_destinations,
                                  new_visit_attractions=new_visit_attractions)
    validate_timing_groups(before,candidate)
    return _commit(candidate)


def schedule_package(day:str,destination:str)->dict:
    return _commit(add_assignment(bootstrap(),day,destination))

def unschedule_package(day:str)->dict:
    return _commit(remove_assignment(bootstrap(),day))

def update_interest(attraction_id:str,preference:str)->dict:
    if preference not in {"Quero visitar","Opcional","Descartar"}:
        raise ValueError("Interesse inválido")
    plan=bootstrap()
    marks=dict(plan.get("preferences") or {})
    marks[attraction_id]=preference
    return update_fields(preferences=marks)

def statistics()->dict:
    return summary(bootstrap())

