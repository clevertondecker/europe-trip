import unittest
from copy import deepcopy
from time import perf_counter

from base04b_research_comparison_model import project_research_comparison, research_catalog, CANDIDATES
from base_research_expanded_model import load_research
from comparison_destinations_model import ComparisonDestinations
from recommendation_scope_model import confirm_scope
from trip01_supplemental_discovery import build_exploration_discovery
from destination_identity import canonical_destination_id
from base_scenario_model import base_options
from trip_plan_model import BASES
from attractions_model import VALID_BASES
from base_scenario_impact import SUPPORTED_ROUTE_BASES
from base_recommendation_model import recommend_bases


def fixture():
    discovery=build_exploration_discovery()
    ids={canonical_destination_id(r["id"]):r["id"] for r in discovery["destinations"]}
    entries=((ids["paris"],"must_visit","must_visit",False),
             (ids["strasbourg"],"interested","interested",False),
             (ids["mulhouse"],"planned_only",None,True),
             (ids["colmar"],"maybe","maybe",False),
             (ids["obernai"],"discarded","discarded",False))
    value=ComparisonDestinations("synthetic",1,entries,())
    scope=confirm_scope(value,[r[0] for r in entries if r[1]!="discarded"],discovery)
    return discovery,value,scope


class Base04BResearchComparisonTest(unittest.TestCase):
    def test_scope_and_capabilities_preserved(self):
        discovery,value,scope=fixture()
        research=load_research(include_candidates=True)
        before=deepcopy(research)
        before_recommendation=recommend_bases(value,scope,discovery=discovery,research=research)
        expanded=research_catalog(research)
        self.assertEqual(len(expanded["cities"]),39)
        self.assertEqual(research,before)
        self.assertFalse(set(CANDIDATES)&set(BASES))
        self.assertFalse(set(CANDIDATES)&set(VALID_BASES))
        self.assertFalse(set(CANDIDATES)&set(SUPPORTED_ROUTE_BASES))
        self.assertFalse(set(CANDIDATES)&{r["id"] for r in base_options(include_candidates=True)})
        from rec04_candidate_capabilities import candidate_capabilities
        old_caps=candidate_capabilities()
        scoped=candidate_capabilities(include_base04b_research=True)
        self.assertEqual({k:v for k,v in scoped.items() if k not in CANDIDATES},old_caps)
        for b in CANDIDATES:
            self.assertTrue(scoped[b]["comparable"])
            for key in ("recommendable","scenario_selectable","detailed_budget_supported","official_plan_supported"):
                self.assertFalse(scoped[b][key])
        result=project_research_comparison(value,scope,["colmar","benfeld","brumath"],discovery=discovery,research=research)
        self.assertEqual(len(result["destinations"]),4)
        self.assertEqual({d["priority"] for d in result["destinations"]},{"must_visit","interested","maybe","planned_only"})
        for r in result["bases"].values():
            self.assertEqual(r["denominator"],4)
            self.assertEqual(sum(v["count"] for v in r["references"].values()),4)
        b=result["bases"]["benfeld"]
        self.assertEqual(b["references"]["minimum_reference"]["count"],0)
        self.assertGreater(b["references"]["dated_or_option"]["count"],0)
        self.assertEqual(b["cells"]["paris"]["category"],"pending")
        self.assertTrue(b["cells"]["paris"]["candidate_samples"])
        self.assertGreater(b["by_date"]["2026-12-19"]["direct"]["outbound"]["shared_operator_feed"]["destinations"],0)
        self.assertFalse(result["ranking_available"])
        self.assertEqual(recommend_bases(value,scope,discovery=discovery,research=research),before_recommendation)
        self.assertEqual(research,before)
        with self.assertRaises(ValueError):
            project_research_comparison(value,scope,["colmar","colmar"],discovery=discovery,research=research)

    def test_supplement_states_from_real_snapshot(self):
        from base04b_candidate_evidence_model import candidate_pair_index, DATES
        from base04b_research_comparison_ui import direction_notes
        pairs=candidate_pair_index()
        direction=pairs["benfeld","amsterdam"]["directions"]["inbound"]
        self.assertIn("Retorno diurno", " ".join(direction_notes(direction,DATES[0])))
        terminal=next(d for p in pairs.values() for d in p["directions"].values()
                      if d["status"]=="preliminary_terminal_only")
        self.assertIn("Última milha", " ".join(direction_notes(terminal,DATES[0])))
        documentary=next(d for p in pairs.values() for d in p["directions"].values()
                         if d.get("documentary_supplement_status"))
        self.assertIn("Alternativa documental", " ".join(direction_notes(documentary,DATES[0])))

    def test_durable_audit_and_modes(self):
        import json
        from base04b_candidate_evidence_model import SCOPE, canonical_digest, candidate_pair_index, sample_mode, DATES
        report=json.loads(SCOPE.with_name("base04b_public_comparison_2026_12.json").read_text(encoding="utf-8"))
        self.assertEqual(report["payload_sha256"],canonical_digest({k:v for k,v in report.items() if k!="payload_sha256"}))
        self.assertEqual(len(report["public_audit"]["rows"]),39)
        self.assertEqual(len(report["public_audit"]["pair_comparisons"]),170)
        self.assertEqual(len(report["regional_replay"]["results"]),10)
        self.assertEqual(report["independent_baseline_snapshot"]["cases"]["public"]["cells"],2312)
        self.assertEqual(report["official_admission_count"],0)
        for row in report["public_audit"]["rows"].values():
            self.assertEqual(sum(v["count"] for v in row["reference_bands"].values()),68)
        pairs=candidate_pair_index()
        modes={sample_mode(o) for p in pairs.values() for d in p["directions"].values()
               for o in d["days"].values() if o}
        self.assertEqual(modes,{"rail","mixed_rail_nonrail","nonrail_unspecified"})
        from base04b_candidate_evidence_model import indicative_bands
        empty=indicative_bands({},["paris"],day=DATES[0],direction="outbound")
        self.assertEqual(empty["missing"],1)
        self.assertEqual(empty["sampled"],0)
        self.assertFalse(empty["mode_counts"])

    def test_alias_and_discarded_scope(self):
        from tools.base04b_public_comparison_audit import synthetic_scope
        discovery=build_exploration_discovery()
        value,ids=synthetic_scope(discovery,{"luxembourg":"must_visit","paris":"interested","obernai":"discarded"})
        scope=confirm_scope(value,ids,discovery)
        result=project_research_comparison(value,scope,["luxembourg_city","benfeld"],discovery=discovery)
        self.assertEqual(set(result["bases"]["benfeld"]["cells"]),{"luxembourg","paris"})
        self.assertEqual(result["bases"]["luxembourg_city"]["references"]["local"]["count"],1)
        self.assertEqual(result["base_ids"],["luxembourg_city","benfeld"])
        self.assertEqual(result["bases"]["benfeld"]["denominator"],2)

    def test_five_city_scope_benchmark(self):
        from tools.base04b_public_comparison_audit import synthetic_scope
        discovery=build_exploration_discovery()
        value,ids=synthetic_scope(discovery)
        scope=confirm_scope(value,ids,discovery)
        selected=["colmar","selestat","strasbourg","benfeld","brumath"]
        from base04b_candidate_evidence_model import _cached
        from base04b_research_comparison_model import _candidate_direct_index,_qualified_candidate_overlay
        from rec06_base04b_direct import _registry,_indexes
        for cache in (_cached,_candidate_direct_index,_qualified_candidate_overlay,_registry,_indexes):
            cache.cache_clear()
        timings=[]
        for _ in range(2):
            start=perf_counter()
            result=project_research_comparison(value,scope,selected,discovery=discovery)
            timings.append(round(perf_counter()-start,3))
            self.assertEqual(result["base_ids"],selected)
            self.assertEqual(len(result["destinations"]),68)
        print("BASE04B_BENCHMARK_5x68",timings,flush=True)


class Base04BResearchAppTest(unittest.TestCase):
    def test_opt_in_comparison_and_existing_selection_unchanged(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
import streamlit as st
from tests.test_base04b_research_comparison import fixture
from base_research_expanded_model import load_research
from base04b_research_comparison_ui import render_candidate_research
discovery,value,scope=fixture()
st.session_state.setdefault("test_existing_selection",["colmar"])
if st.checkbox("Reduzir escopo",key="test_scope_change"):
    from recommendation_scope_model import confirm_scope
    scope=confirm_scope(value,["strasbourg"],discovery)
render_candidate_research(value,scope,discovery=discovery,
    research=load_research(include_candidates=True),selected=st.session_state["test_existing_selection"])
""",default_timeout=30)
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.multiselect),1)
        app.multiselect(key="base04b_research_bases").set_value(["colmar","benfeld"]).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.warning)
        rendered="\n".join(m.value for m in app.markdown)
        self.assertIn("Serviços diretos corroborados",rendered)
        self.assertIn("Amostras preliminares",rendered)
        self.assertIn("≤90:",rendered)
        self.assertIn("Benfeld",rendered)
        self.assertIn("Moradia nas candidatas",rendered)
        self.assertIn("Le Rohan",rendered)
        self.assertTrue(any("1,138.67" in c.value and "por mês exibido" in c.value for c in app.caption))
        self.assertFalse(any("fin05d_send_reference" == button.key for button in app.button))
        self.assertEqual(app.session_state["test_existing_selection"],["colmar"])
        app.selectbox(key="base04b_detail_destination").set_value("paris").run()
        app.checkbox(key="test_scope_change").set_value(True).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.warning)
        self.assertEqual(app.selectbox(key="base04b_detail_destination").value,"strasbourg")
        self.assertEqual(app.session_state["test_existing_selection"],["colmar"])
        self.assertEqual(app.multiselect(key="base04b_research_bases").value,["colmar","benfeld"])


if __name__=="__main__":
    unittest.main()
