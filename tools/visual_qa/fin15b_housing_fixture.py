"""Public QA fixture for the actual FIN02/FIN05D/BASE04B renderers."""
import os
from pathlib import Path
import sys
import streamlit as st

root = Path(os.environ["FIN15B_QA_REPO"]).resolve()
sys.path.insert(0, str(root))
st.set_page_config(page_title="Nossa Europa 2027", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style>" + (root/"assets/styles.css").read_text(encoding="utf-8") + "</style>",
            unsafe_allow_html=True)
from financial_quote_handoff import load_housing_references
from housing_finance_ui import render_housing_catalog
from financial_quotes_ui import _render_housing
from data_model import load_data
from trip_plan_model import new_plan

window = {"checkin":"2027-09-23","checkout":"2027-11-11","nights":49,"travelers":2}
case = st.query_params.get("case","catalog")
if case == "catalog":
    st.header("Comparar referências de moradia")
    research, rows = load_housing_references(window,"fin15b-public-qa")
    names = {r["id"]:r["name"] for r in research["cities"]}
    render_housing_catalog(rows,research,names,{"colmar","selestat","mulhouse","metz","strasbourg"},
                           window,6.30,7.10)
elif case == "quotes":
    st.header("Cotações · hospedagem")
    plan = {**new_plan(base="mulhouse"), "departure_date":"2027-09-08",
            "italy_days":15, "total_days":65, "plan_id":"fin15b-public-qa"}
    _render_housing(load_data(),plan,False,None,current_report=None)
elif case == "italy":
    from italy_housing_ui import render_housing_inputs
    st.header("Hospedagem · Itália")
    plan={**new_plan(),"departure_date":"2027-09-08","italy_days":15,"total_days":65}
    distribution={"days":15,"rome_nights":5,"coast_nights":8,"naples_nights":1,"coast_base_proposed":"maiori"}
    render_housing_inputs(plan,distribution,"qa_",["rome_hotel_night","coast_hotel_night","naples_hotel_night","food_couple_per_day"])
elif case == "candidates":
    from tests.test_base04b_research_comparison import fixture
    from base_research_expanded_model import load_research
    from base04b_research_comparison_ui import render_candidate_research
    discovery,value,scope=fixture()
    render_candidate_research(value,scope,discovery=discovery,
        research=load_research(include_candidates=True),selected=["colmar","benfeld","rouffach"])
else:
    st.error("Invalid QA case")
