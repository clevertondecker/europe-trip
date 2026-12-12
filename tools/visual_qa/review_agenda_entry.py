"""Isolated, real app entrypoint for the paired UX139 capture."""
import os
from pathlib import Path
import runpy
import sys

repo=Path(os.environ["QA02_REPO"]).resolve()
sys.path.insert(0,str(repo))
from tools.visual_qa.global_qa.isolation import require_isolation
require_isolation(repo)
import streamlit as st
from tools.visual_qa.review_agenda_fixture import build_review_fixture, build_review_groups

if not st.session_state.get("_ux139_initialized"):
    plan,wishes=build_review_fixture()
    st.session_state["advisor_plan"]=plan
    st.session_state["ux502_interests"]=wishes
    st.session_state["ux48_weekend_groups"]=build_review_groups(plan)
    st.session_state["_ux139_initialized"]=True
runpy.run_path(str(repo/"app.py"),run_name="__main__")
