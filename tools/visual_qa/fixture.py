"""Browser-only deterministic harness for the real comparison renderer.

Run outside production; never boot app.py, auth, Drive or private persistence.
The harness is shared unchanged by the baseline and candidate checkouts.
"""
import os
import sys
from pathlib import Path

import streamlit as st

root = Path(os.environ["QA_REPO"]).resolve()
sys.path.insert(0, str(root))
st.set_page_config(page_title="Nossa Europa 2027", layout="wide",
                   initial_sidebar_state="collapsed")

from rec03a_suggestions_ui import render_recommendation_activity
from rec03b_handoffs import CHOICE
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import new_plan
from ux502_destination_interests_model import empty_interests, set_interest

BASES = ("strasbourg", "mulhouse", "colmar", "lille", "metz")
DESTINATIONS = ("paris", "colmar", "basel", "strasbourg", "obernai")

case = st.query_params.get("case", "2")
if case not in {"2", "3", "5", "partial"}:
    st.error("Unknown visual QA case")
    st.stop()

s = st.session_state
discovery = build_exploration_discovery()
if "advisor_plan" not in s:
    s["advisor_plan"] = {**new_plan(), "plan_id": "trip-qa01-fixture"}
    s["rec03a_identity"] = "qa01-fixture"
    wishes = empty_interests()
    for dest in (("paris", "basel") if case == "partial" else DESTINATIONS):
        wishes = set_interest(wishes, dest, "interested", discovery)
    s["ux502_interests"] = wishes

# The browser confirms the actual scope widget. Seed only the ephemeral city
# selection once, just as the existing UX135C AppTest benchmark does.
if s.get("rec03a_scope", {}).get("confirmed") and not s.get("_qa01_seeded"):
    s[CHOICE] = list(BASES[:2 if case == "partial" else int(case)])
    s["_qa01_seeded"] = True

render_recommendation_activity(plan=s["advisor_plan"], discovery=discovery)
