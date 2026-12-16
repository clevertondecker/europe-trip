"""QA-only entrypoint; executes app.py on every real Streamlit rerun."""
import os
from pathlib import Path
import runpy
import sys

repo = Path(os.environ["QA02_REPO"]).resolve()
sys.path.insert(0, str(repo))
from tools.visual_qa.global_qa.isolation import require_isolation
require_isolation(repo)

import streamlit as st
from tools.visual_qa.global_qa.fixtures import build_fixture, build_group_fixture
from unittest.mock import patch
from rec03b_handoffs import CHOICE

state = st.session_state
journey = os.environ.get("QA02_JOURNEY") == "1"
if journey and os.environ["QA02_FIXTURE"] != "filled":
    raise RuntimeError("Integrated journey requires the synthetic filled fixture")
if not state.get("_qa02_initialized"):
    fixture_name=os.environ["QA02_FIXTURE"]
    # The QA harness can exercise the previous main, whose fixture module
    # does not yet know quote-linked. Construct the identical public plan.
    if fixture_name=="ux154-workspace":
        from tools.visual_qa.ux154_workspace_fixture import build_workspace_fixture
        plan,wishes,groups=build_workspace_fixture()
        state["ux48_weekend_groups"]=groups
    elif fixture_name=="agenda-composition":
        from tools.visual_qa.global_qa.agenda_composition import composition_fixture
        plan,wishes,groups=composition_fixture()
        state["ux48_weekend_groups"]=groups
    elif fixture_name=="quote-linked":
        from trip_plan_model import new_plan,validate_plan
        from itinerary_flow_model import upsert_choice,UNASSIGNED
        from attractions_model import load_attractions
        from ux502_destination_interests_model import empty_interests
        plan={**new_plan(base="selestat"),"departure_date":"2027-09-08","italy_days":15,"total_days":65}
        plan["plan_id"]="trip-qa02-quote-linked"
        plan=upsert_choice(plan,load_attractions(),"basel",["basel_munster"],UNASSIGNED)
        plan["assignments"]={"2027-10-09":"basel"}
        validate_plan(plan)
        wishes=empty_interests()
    else:
        plan,wishes=build_fixture(fixture_name)
    state["advisor_plan"] = plan
    state["ux502_interests"] = wishes
    if os.environ["QA02_FIXTURE"]=="grouped":
        state["ux48_weekend_groups"]=build_group_fixture(plan)
    count=int(st.query_params.get("qa02_bases","2"))
    if count not in (2,3,5): raise ValueError("Invalid QA comparison size")
    state["_qa02_base_count"]=count
    state["_qa02_initialized"] = True

# Initial comparison selection is a fixture, not a replacement for navigation.
# The scope must first be confirmed via the real browser button.
if not journey and state.get("rec03a_scope", {}).get("confirmed") and not state.get("_qa02_comparison_seeded"):
    bases=["strasbourg","mulhouse","angers","lille","metz"] if os.environ["QA02_FIXTURE"]=="dense" else ["strasbourg","mulhouse","colmar","lille","metz"]
    state[CHOICE] = bases[:state["_qa02_base_count"]]
    state["_qa02_comparison_seeded"] = True

if os.environ["QA02_FIXTURE"]=="partial":
    import rec08_economic_comparison_ui as economy
    with patch.object(economy,"preview_stay_scenarios",side_effect=ValueError("QA02 synthetic unavailable preview")):
        runpy.run_path(str(repo / "app.py"), run_name="__main__")
elif os.environ["QA02_FIXTURE"]=="quote-linked":
    from types import SimpleNamespace
    import quote_research_ui as quote_ui
    from quote_research_model import new_quote,empty_collection,upsert_quote
    from private_continuity_store import StorageUnavailable
    if "_qa146_collection" not in state:
        quote=new_quote(state["advisor_plan"]["plan_id"],"Ingresso Basel · exemplo QA","ticket","12.50","CHF","person",
            city_id="basel",quantity=2,travelers=2,start_date="2027-10-09",end_date="2027-10-09",
            source_url="https://example.org/ticket",researched_at="2026-11-16",
            binding={"destination_id":"basel","attraction_id":"basel_munster","documented_free":False,
                     "conditions":"Ingresso adulto · fixture sintética"})
        state["_qa146_collection"]=upsert_quote(empty_collection(),quote)
    # This fixture has its own loopback-only process. Use session-local
    # functions, not nested temporary module patches that can race on rerun.
    def qa_store():
        return SimpleNamespace(key="qa-only/ux38_quotes.json")
    def qa_load(_store):
        return st.session_state["_qa146_collection"],1
    def qa_save(*args,**kwargs):
        raise StorageUnavailable("QA somente leitura")
    quote_ui._store=qa_store
    quote_ui.cloud_load=qa_load
    quote_ui.cloud_save=qa_save
    runpy.run_path(str(repo / "app.py"), run_name="__main__")
elif os.environ["QA02_FIXTURE"]=="ux154-workspace":
    # Acknowledgement from an in-memory QA adapter, never a network write.
    from types import SimpleNamespace
    import continuity_ui
    def save(raw,generation):
        state["_ux154_mock_saved_bytes"]=len(raw)
        return (generation or 0)+1
    store=SimpleNamespace(load=lambda:None,save=save)
    # Keep the adapter installed across Streamlit reruns, including widget
    # callbacks. This process serves only this fixture under network isolation.
    continuity_ui._private_store=lambda:store
    runpy.run_path(str(repo/"app.py"),run_name="__main__")
elif journey:
    from tools.visual_qa.global_qa.journey_observer import observe_script
    observe_script(lambda:runpy.run_path(str(repo / "app.py"),run_name="__main__"),
                   state,os.environ["QA02_OUTPUT"],st)
else:
    runpy.run_path(str(repo / "app.py"), run_name="__main__")
