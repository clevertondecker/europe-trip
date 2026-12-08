"""QA-only entrypoint; executes app.py on every real Streamlit rerun."""
import os
from pathlib import Path
import runpy
import sys

repo = Path(os.environ["QA02_REPO"]).resolve()
sys.path.insert(0, str(repo))
from isolation import require_isolation
require_isolation(repo)

import streamlit as st
from trip_plan_model import new_plan, validate_plan
from trip01_supplemental_discovery import build_exploration_discovery
from ux502_destination_interests_model import empty_interests, set_interest
from rec03b_handoffs import CHOICE

state = st.session_state
if not state.get("_qa02_initialized"):
    plan = new_plan()
    plan["plan_id"] = "trip-qa02-public-fixture"
    validate_plan(plan)
    discovery = build_exploration_discovery()
    wishes = empty_interests()
    for dest in ("paris", "colmar", "basel", "strasbourg", "obernai", "wengen", "interlaken"):
        wishes = set_interest(wishes, dest, "must_visit" if dest in {"paris","wengen"} else "interested", discovery)
    state["advisor_plan"] = plan
    state["ux502_interests"] = wishes
    state["_qa02_initialized"] = True

# Initial comparison selection is a fixture, not a replacement for navigation.
# The scope must first be confirmed via the real browser button.
if state.get("rec03a_scope", {}).get("confirmed") and not state.get("_qa02_comparison_seeded"):
    state[CHOICE] = ["strasbourg", "mulhouse"]
    state["_qa02_comparison_seeded"] = True

runpy.run_path(str(repo / "app.py"), run_name="__main__")
