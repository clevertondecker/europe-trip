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
    plan,wishes=build_fixture(os.environ["QA02_FIXTURE"])
    state["advisor_plan"] = plan
    state["ux502_interests"] = wishes
    if os.environ["QA02_FIXTURE"]=="grouped":
        state["ux48_weekend_groups"]=build_group_fixture(plan)
    if os.environ["QA02_FIXTURE"]=="review":
        from tools.visual_qa.global_qa.fixtures import build_review_groups
        state["ux48_weekend_groups"]=build_review_groups(plan)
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
elif journey:
    from tools.visual_qa.global_qa.journey_observer import observe_script
    observe_script(lambda:runpy.run_path(str(repo / "app.py"),run_name="__main__"),
                   state,os.environ["QA02_OUTPUT"],st)
else:
    runpy.run_path(str(repo / "app.py"), run_name="__main__")
