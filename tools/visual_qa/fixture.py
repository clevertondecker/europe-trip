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

# FIN16 component fixture uses the production renderer and research catalog.
# No private plan, external requests or official financial inputs.
if case == "fin16":
    from base04b_research_comparison_model import research_catalog, CANDIDATES
    from base04b_research_comparison_ui import render_candidate_housing_references
    st.title("Moradia · candidatas em pesquisa")
    render_candidate_housing_references(research_catalog(), list(CANDIDATES), CANDIDATES)
    st.stop()

from rec03a_suggestions_ui import render_recommendation_activity
from rec03b_handoffs import CHOICE
from trip01_supplemental_discovery import build_exploration_discovery
from trip_plan_model import new_plan
from ux502_destination_interests_model import empty_interests, set_interest
from formatting import eur
from comparison_cost_presentation import equivalent_amounts, housing_range_text
from practical_trip_comparison_ui import (distribution, overnight_candidates, contrast_rows,
                                          _indicative_candidates, ROLE, SEMANTICS)
from rail_reference_projection_model import format_minutes
from contract import BASES, case_base_count
import rec09_base_fit_ui as summary
import rec08_economic_comparison_ui as economy

DESTINATIONS = ("paris", "colmar", "basel", "strasbourg", "obernai")
if case not in {"2", "3", "5", "partial", "rail", "discovery", "regional", "ux156"} or sidebar not in {"expanded", "collapsed"}:
    st.error("Unknown visual QA case")
    st.stop()

s = st.session_state
discovery = build_exploration_discovery()
if "advisor_plan" not in s:
    s["advisor_plan"] = {**new_plan(), "plan_id": "trip-qa01-fixture"}
    s["rec03a_identity"] = "qa01-fixture"
    wishes = empty_interests()
    # Separate fixture exercises both directions of the Jungfrau highlights
    # without replacing any of the nine original scenarios.
    if case == "discovery":
        from tools.audit_rec12_recommendations import MUST, INTERESTED
        for dest in (*MUST, *INTERESTED):
            wishes = set_interest(wishes, dest, "must_visit" if dest in (*MUST, "vianden")
                                  else "interested", discovery)
    elif case == "ux156":
        for dest in ("paris", "colmar", "basel", "strasbourg", "obernai", "vianden",
                     "belfort", "freiburg", "interlaken", "riquewihr",
                     "haut_koenigsbourg", "wengen", "eguisheim", "kaysersberg"):
            wishes = set_interest(wishes, dest, "must_visit" if dest in ("paris", "colmar")
                                  else "interested", discovery)
    elif case == "regional":
        for dest in ("eguisheim", "kaysersberg", "gengenbach", "titisee", "triberg",
                     "heidelberg", "thun", "rhine_falls", "grindelwald"):
            wishes = set_interest(wishes, dest, "interested", discovery)
    else:
        for dest in ("wengen", "interlaken") if case == "rail" else DESTINATIONS:
            wishes = set_interest(wishes, dest, "must_visit" if case == "rail" else "interested", discovery)
    s["ux502_interests"] = wishes

if case == "discovery":
    from hashlib import sha256
    # Separate each browser session: a sequential desktop/mobile run must
    # not accept the other browser's checkpoint.
    token = st.query_params.get("qa_run", "")
    if token not in ("1440", "390"):
        st.error("Invalid discovery QA run")
        st.stop()
    render_recommendation_activity(plan=s["advisor_plan"], discovery=discovery)
    s["_rec13a_qa_sequence"] = s.get("_rec13a_qa_sequence", 0) + 1
    def digest(value):
        return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                 default=str).encode()).hexdigest()
    checkpoint = {
        "sequence": s["_rec13a_qa_sequence"], "selection": list(s.get(CHOICE, [])),
        "view": s.get("ux112_active_view_shadow"),
        "group": s.get("rec03a_discovery_group_shadow"),
        "group_widget": s.get("rec03a_discovery_group_active_widget"),
        "destination": s.get("rec03a_discovery_destination_shadow"),
        "page": s.get("rec03a_page_shadow"),
        "checkbox": s.get("rec03a_pick_saint_louis"),
        "plan_hash": digest(s["advisor_plan"]),
        "wishes_hash": digest(s["ux502_interests"]),
        "scope_hash": digest(s.get("rec03a_scope")),
    }
    path = Path(os.environ["QA_ORACLE"]) / ("discovery-" + token + ".json")
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(checkpoint, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)
    st.stop()

if case == "ux156":
    count = st.query_params.get("count", "5")
    if count not in ("2", "3", "5"):
        st.error("Invalid UX156 comparison count")
        st.stop()
    if s.get("rec03a_scope", {}).get("confirmed") and not s.get("_qa01_seeded"):
        s[CHOICE] = ["benfeld", "metz", "mulhouse", "saint_louis", "selestat"][:int(count)]
        s["_qa01_seeded"] = True
    render_recommendation_activity(plan=s["advisor_plan"], discovery=discovery)
    st.stop()

if case == "regional":
    if s.get("rec03a_scope", {}).get("confirmed") and not s.get("_qa01_seeded"):
        s[CHOICE] = ["colmar", "selestat", "strasbourg", "mulhouse"]
        s["_qa01_seeded"] = True
    render_recommendation_activity(plan=s["advisor_plan"], discovery=discovery)
    st.stop()

if s.get("rec03a_scope", {}).get("confirmed") and not s.get("_qa01_seeded"):
    s[CHOICE] = list(BASES[:case_base_count(case)])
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
    if case == "rail":
        # Derive assertions from the real versioned projection, not the
        # prototype's fixed example times. Require both directions to be
        # represented by material highlights, or report an explicit gap.
        destinations = {d["id"]: d for d in projection["destinations"]}
        if not {"wengen", "interlaken"} <= set(destinations):
            raise RuntimeError("QA rail fixture lost Wengen or Interlaken")
        practical = kwargs["practical"]
        chosen, _ = summary.summary_highlights(contrast_rows(practical), _indicative_candidates(practical))
        roles = {group[0]["role"] for group in chosen}
        if not {"outbound", "inbound"} <= roles:
            raise RuntimeError("QA rail fixture lacks material highlights in both directions")
        checks = []
        for group in chosen:
            first = group[0]
            checks.append({
                "destinations": ", ".join(("★ " if claim["mandatory"] else "") +
                    destinations[claim["destination_id"]]["name"] for claim in group),
                "role": ROLE[first["role"]],
                "duration": format_minutes(abs(first["delta_minutes"])) + " a menos",
                "base": projection["names"][first["favored"]],
                "semantics": SEMANTICS[first["semantics"]],
                "grouped": len(group) > 1,
            })
        rail_path = Path(os.environ["QA_ORACLE"]) / "rail-highlights.json"
        rail_path.write_text(json.dumps(checks, ensure_ascii=False), encoding="utf-8")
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
