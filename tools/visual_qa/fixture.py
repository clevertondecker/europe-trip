"""Browser-only harness for the real comparison renderer, not app.py."""
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import streamlit as st

root = Path(os.environ["QA_REPO"]).resolve()
sys.path.insert(0, str(root))
case = st.query_params.get("case", "2")
sidebar = st.query_params.get("sidebar", "collapsed")
st.set_page_config(page_title="Nossa Europa 2027", page_icon="🌍", layout="wide",
                   initial_sidebar_state=sidebar)
st.markdown("<style>" + (root / "assets/styles.css").read_text(encoding="utf-8")
            + "</style>", unsafe_allow_html=True)
# A synthetic sidebar reproduces the available main width, not private navigation.
with st.sidebar:
    st.markdown('<div class="sidebar-brand"><strong>Nossa Europa 2027</strong>'
                '<span>Visual QA · cenário sintético</span></div>', unsafe_allow_html=True)
    st.markdown("**Explorar**")
    st.caption("Comparar cidades-base")

from rec03a_suggestions_ui import render_recommendation_activity
from rec03b_handoffs import CHOICE
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import new_plan
from ux502_destination_interests_model import empty_interests, set_interest
from formatting import eur
from comparison_cost_presentation import equivalent_amounts, housing_range_text
from practical_trip_comparison_ui import distribution, overnight_candidates
import rec09_base_fit_ui as summary
import rec08_economic_comparison_ui as economy

BASES = ("strasbourg", "mulhouse", "colmar", "lille", "metz")
DESTINATIONS = ("paris", "colmar", "basel", "strasbourg", "obernai")
if case not in {"2", "3", "5", "partial"} or sidebar not in {"expanded", "collapsed"}:
    st.error("Unknown visual QA case")
    st.stop()

s = st.session_state
discovery = build_exploration_discovery()
if "advisor_plan" not in s:
    s["advisor_plan"] = {**new_plan(), "plan_id": "trip-qa01-fixture"}
    s["rec03a_identity"] = "qa01-fixture"
    wishes = empty_interests()
    for dest in DESTINATIONS:
        wishes = set_interest(wishes, dest, "interested", discovery)
    s["ux502_interests"] = wishes

if s.get("rec03a_scope", {}).get("confirmed") and not s.get("_qa01_seeded"):
    s[CHOICE] = list(BASES[:2 if case == "partial" else int(case)])
    s["_qa01_seeded"] = True

# Browser assertions compare visible fields against canonical projections,
# not against HTML strings or expected values copied from the renderer.
render_summary = summary.render_decision_summary


def observe(projection, **kwargs):
    bases = projection["base_ids"]
    rows = {row["base_id"]: row for row in (kwargs.get("practical") or {}).get("rows", [])}
    preview, samples = kwargs.get("preview"), kwargs.get("samples")
    if set(rows) != set(bases) or samples is None or (preview is None) != (case == "partial"):
        raise RuntimeError("QA fixture did not produce the intended projection")
    amounts = equivalent_amounts(preview, bases)
    if case != "partial" and any(amounts.get(base) is None for base in bases):
        raise RuntimeError("QA nominal fixture has no comparable subtotal")
    expected = {}
    for base in bases:
        row = rows[base]
        n = row["coverage"]["nonlocal"]
        counts = distribution(row)
        if not n:
            raise RuntimeError("QA fixture unexpectedly has no nonlocal destinations")
        ret = sum(c["state"] != "local" and c["inbound"]["state"] == "classified"
                  for c in row["destinations"])
        expected[base] = {
            "name": projection["names"][base],
            "near_pct": f'{round(100 * counts["near"] / n)}%',
            "near": f'{counts["near"]}/{n}',
            "returns": f"{ret}/{n}",
            "overnight": str(len(overnight_candidates(row))),
            "subtotal": eur(amounts.get(base), missing="Pendente"),
            "housing_range": housing_range_text(samples[base]) if base in samples else "Faixa indisponível",
        }
    render_summary(projection, **kwargs)
    path = Path(os.environ["QA_ORACLE"]) / (case + ".json")
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(expected, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)


# Explicit fault injection only in this isolated scenario: retain housing
# samples and logistics while exercising the real financial fallback.
with patch.object(summary, "render_decision_summary", observe):
    if case == "partial":
        with patch.object(economy, "preview_stay_scenarios",
                          side_effect=ValueError("QA01 synthetic unavailable preview")):
            render_recommendation_activity(plan=s["advisor_plan"], discovery=discovery)
    else:
        render_recommendation_activity(plan=s["advisor_plan"], discovery=discovery)
