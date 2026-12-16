"""FIN06B integration: synthetic fixtures, public producers and real renderers."""
import unittest
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch

from attractions_model import load_attractions
from base_research_expanded_model import load_research
from data26a_housing_evidence_model import CHECKS, project_housing_evidence
from data_model import load_data, get_scenario, money_brl
from financial_adoption_model import (KEY, decisions, adopt_housing, adopt_italy,
    adopt_food, adopt_fare, remove_adoption, remove_fare)
from financial_dashboard_model import dashboard_projection
from housing_finance_model import housing_finance_options
from itinerary_flow_model import add_undated_choices, remove_choice, FRANCE_STAGE
from italy_honeymoon_model import (load_honeymoon, flexible_proposal_snapshot,
    ticket_sample, AIRPORT_TICKET_IDS, italy_budget_preview)
from rec06_base_research_model import load_rec06
from rec08_economic_comparison_model import housing_window
from route_budget_model import current_itinerary_projection
from tools.audit_fin06a_financial_traceability import consumer_fixture
from unified_budget import resolve_french_budget


def housing_fixture(plan):
    window = housing_window(plan)
    q = {"base_id": "metz", "checkin": window["checkin"], "checkout": window["checkout"],
         "source_url": "https://example.org/listing/synthetic-fin06b", "checked_at": "2026-11-27",
         "currency": "EUR", "travelers": 2, **dict.fromkeys(CHECKS, True),
         "rent_total": 2000, "cleaning_fee": 100, "service_fee": 50,
         "mandatory_taxes": 30, "utilities_total": 20, "refundable_deposit": 500}
    record = {"id": "fin06b-fixture", "listing_id": "fixture:1", "quote": q,
              "evidence_url": "https://example.org/evidence/synthetic-fin06b",
              "contract_terms": "Synthetic test only", "cancellation_terms": "Synthetic test only"}
    research = load_research(include_candidates=True)
    evidence = project_housing_evidence({"schema_version": 1, "quotes": [record]}, research=research)
    rows = housing_finance_options(window, research, evidence, load_rec06(), (), (), plan["plan_id"])
    row = next(x for x in rows if x["kind"] == "structured")
    return {"row": row, "window": window, "scenario_id": plan["budget_scenario"],
            "eur_fx": 6.3, "chf_fx": 7.1, "charged_months": None,
            "supplements": {}, "included_fee_brl": 0.0}


def italy_fixture(plan):
    data = load_honeymoon()
    days = plan["italy_days"]
    snapshot = flexible_proposal_snapshot(data, "balanced", rome_nights=4 if days == 10 else 5,
        coast_nights=5 if days == 10 else 8, naples_nights=0 if days == 10 else 1,
        coast_base="maiori", reset_editorial=True)
    plan["italy_proposal"] = snapshot
    values = dict(rome_hotel_night=150, coast_hotel_night=130, naples_hotel_night=90,
                  food_couple_per_day=75, extra_local_transport=150, additional_admissions=0)
    sample = ticket_sample(data, "balanced", snapshot=snapshot, visits=[])
    allocations = {row["id"]: "italy" for row in sample["items"] if row["id"] in AIRPORT_TICKET_IDS}
    return {"snapshot": snapshot, "days": days, "visits": [], "variant": "balanced",
            "values": values, "fx": 6.3, "remaining": 100, "allocations": allocations}


class FinancialAdoptionTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_attractions()
        self.plan = consumer_fixture(self.catalog)
        self.data = load_data()
        self.state = {"rec03a_identity": "synthetic-owner"}
        self.tax = resolve_french_budget(get_scenario(self.data, self.plan["budget_scenario"]),
                                         False)["reference_tax_provision_brl"]

    def project(self, plan=None, **kw):
        p = self.plan if plan is None else plan
        return current_itinerary_projection(self.data, False, p, catalog=self.catalog,
                                            adoptions=decisions(self.state, p), **kw)

    def ledger(self, report, key):
        return next(row["amount_brl"] for row in report["rows"] if row["key"] == key)

    def check_reconciliation(self, report):
        self.assertEqual(sum(row["amount_brl"] for row in report["rows"]), report["partial_total_brl"])
        self.assertEqual(sum(d["known_brl"] for d in report["destination_details"].values()
                             if d["known_brl"] is not None), report["known_outings_brl"])
        dashboard_projection(report)

    def test_housing_replaces_rent_fees_and_deposit_are_separate(self):
        before = deepcopy(self.plan)
        baseline = self.project()
        inputs = housing_fixture(self.plan)
        self.assertEqual(self.project()["partial_total_brl"], baseline["partial_total_brl"])
        adopt_housing(self.state, self.plan, inputs, self.tax)
        result = self.project()
        self.assertEqual(self.ledger(result, "rent"), Decimal("12600.00"))
        self.assertEqual(result["deposit_brl"], Decimal("3150.00"))
        self.assertEqual(result["partial_total_brl"] - baseline["partial_total_brl"],
                         Decimal("13860.00") - self.ledger(baseline, "rent"))
        self.assertEqual(result["adoption_status"]["housing"]["state"], "adopted")
        from stage_expense_distribution_ui import STAY_KEYS, stage_distribution, deposit_label
        view=dashboard_projection(result)
        item=next(i for i in stage_distribution(view,result,STAY_KEYS)["expenses"] if i["key"]=="housing")
        self.assertIn("Hipótese adotada",item["status"])
        self.assertEqual(item["value"],view["by_key"]["housing"]["amount_brl"])
        self.assertEqual(deposit_label(view,result),"R$ 3.150,00")
        self.check_reconciliation(result)
        self.assertEqual(self.plan, before)
        revised = {**self.plan, "revision": self.plan["revision"] + 1}
        self.assertEqual(self.project(revised)["partial_total_brl"], result["partial_total_brl"])
        changed = {**self.plan, "base_city": "strasbourg"}
        changed_report=self.project(changed)
        self.assertEqual(changed_report["adoption_status"]["housing"]["state"], "review")
        self.assertIsNone(changed_report["deposit_brl"])
        changed_view=dashboard_projection(changed_report)
        item=next(i for i in stage_distribution(changed_view,changed_report,STAY_KEYS)["expenses"] if i["key"]=="housing")
        self.assertIn("Hipótese incompatível",item["status"])
        self.assertEqual(deposit_label(changed_view,changed_report),"A pesquisar")
        self.assertEqual(decisions(self.state, {**self.plan, "plan_id": "other-plan"}), {})
        other = {**self.state, "rec03a_identity": "other-account"}
        self.assertEqual(decisions(other, self.plan), {})
        remove_adoption(self.state, self.plan, "housing")
        self.assertEqual(self.project()["partial_total_brl"], baseline["partial_total_brl"])

    def test_italian_adoption_scope_and_reconciliation(self):
        for italy_days, total_days in ((10, 70), (15, 70), (15, 75)):
            with self.subTest(italy_days=italy_days, total_days=total_days):
                self.state = {"rec03a_identity": "synthetic-owner"}
                plan = {**deepcopy(self.plan), "italy_days": italy_days, "total_days": total_days}
                inputs = italy_fixture(plan)
                baseline = self.project(plan)
                adopt_italy(self.state, plan, inputs)
                result = self.project(plan)
                self.assertTrue(result["italy_hypothesis_adopted"])
                self.assertEqual(result["adoption_status"]["italy"]["state"], "adopted")
                self.assertEqual(result["known_outings_brl"], baseline["known_outings_brl"])
                self.assertEqual(self.ledger(result, "rent"), self.ledger(baseline, "rent"))
                self.check_reconciliation(result)
                from italy_expense_distribution_ui import italy_distribution
                distribution=italy_distribution(dashboard_projection(result))
                self.assertEqual(len(distribution["expenses"]),1)
                self.assertIn("Hipótese adotada",distribution["expenses"][0]["status"])
                self.assertEqual(distribution["subtotal"],dashboard_projection(result)["by_key"]["italy"]["amount_brl"])
                self.assertIsNone(distribution["margin"])
                changed = {**plan, "italy_days": 11 if italy_days == 10 else 14}
                changed_report=self.project(changed)
                self.assertFalse(changed_report["italy_hypothesis_adopted"])
                self.assertEqual(changed_report["adoption_status"]["italy"]["state"], "review")
                changed_distribution=italy_distribution(dashboard_projection(changed_report))
                self.assertFalse(any("Hipótese adotada" in item["status"] for item in changed_distribution["expenses"]))

    def test_food_only_replaces_explicit_components_and_preserves_fx(self):
        baseline = self.project()
        adopt_food(self.state, self.plan, base_id=self.plan["base_city"],
                   window=housing_window(self.plan), scenario_id=self.plan["budget_scenario"],
                   fx=6.3, groceries_eur_day=20, use_budget_dining=True)
        result = self.project()
        self.assertEqual(self.ledger(result, "groceries"), Decimal("7560.00"))
        self.assertEqual(self.ledger(result, "rent"), self.ledger(baseline, "rent"))
        self.assertEqual(result["known_outings_brl"], baseline["known_outings_brl"])
        self.assertEqual(result["partial_total_brl"] - baseline["partial_total_brl"],
                         self.ledger(result, "groceries") - self.ledger(baseline, "groceries"))
        self.check_reconciliation(result)
        self.assertEqual(self.project(target=70000)["partial_total_brl"], result["partial_total_brl"])
        remove_adoption(self.state, self.plan, "food")
        self.assertEqual(self.project()["partial_total_brl"], baseline["partial_total_brl"])

    def test_directional_adoption_explicit_reversible_and_reconciled(self):
        plan = add_undated_choices(self.plan, self.catalog, ["colmar"], FRANCE_STAGE)
        baseline = self.project(plan)
        refs = baseline["destination_details"]["colmar"]["directional_references"]
        out = next(r for r in refs["outbound"]["references"] if r["couple_eur"] == 58)
        self.assertEqual(refs["inbound"]["range_eur"],[88,88])
        self.assertIsNone(baseline["destination_details"]["colmar"]["known_brl"])
        adopt_fare(self.state, plan, "colmar", {"outbound": out, "inbound": None})
        partial = self.project(plan)
        self.assertEqual(partial["destination_details"]["colmar"]["known_brl"], Decimal("365.40"))
        self.assertTrue(partial["destination_details"]["colmar"]["pending"])
        # A real return is now documented. Keep the synthetic alternative to
        # exercise selection and revalidation when that evidence disappears.
        from rec08_economic_comparison_model import _itinerary_rail_sources
        sources = deepcopy(_itinerary_rail_sources())
        original = next(r for r in sources["fares"]["references"]
                        if r["origin_id"]=="metz" and r["destination_id"]=="colmar"
                        and r["status"]=="observed_calendar")
        sources["fares"]["return_references"].append({
            **original, "origin_id":"colmar", "destination_id":"metz",
            "amount_minor":4000, "source_url":"https://www.sncf-connect.com/train/trajet/colmar/metz",
            "evidence_note":"Synthetic return for test only, not observed evidence"})
        with patch("rec08_economic_comparison_model._itinerary_rail_sources", return_value=sources):
            full_refs = self.project(plan)["destination_details"]["colmar"]["directional_references"]
            back = next(r for r in full_refs["inbound"]["references"] if r["couple_eur"] == 80)
            adopt_fare(self.state, plan, "colmar", {"outbound": out, "inbound": back})
            result = self.project(plan)
            self.assertEqual(result["partial_total_brl"] - baseline["partial_total_brl"], Decimal("869.40"))
            self.assertEqual(result["destination_details"]["colmar"]["known_brl"], Decimal("869.40"))
            self.check_reconciliation(result)
            with self.assertRaises(ValueError):
                adopt_fare(self.state, plan, "colmar", {"outbound": {**out, "couple_eur": 59}, "inbound": back})
            self.assertEqual(self.project(plan)["partial_total_brl"], result["partial_total_brl"])
        # Removing the synthetic evidence requires review, not a guessed return.
        self.assertEqual(self.project(plan)["destination_details"]["colmar"]["fare_adoption_state"], "review")
        removed = remove_choice(plan, self.catalog, "colmar")
        self.assertNotIn("colmar", self.project(removed)["destination_details"])
        remove_fare(self.state, plan, "colmar")
        self.assertEqual(self.project(plan)["partial_total_brl"], baseline["partial_total_brl"])

    def test_financial_metadata_is_opt_in(self):
        from log01d_fare_planning_model import project_fare_planning, itinerary_fare_references
        from rec08_economic_comparison_model import project_itinerary_intercity
        plan = add_undated_choices(self.plan, self.catalog, ["colmar"], FRANCE_STAGE)
        raw = project_itinerary_intercity(plan, ["colmar"])
        legacy = project_fare_planning(raw)["cities"]["metz"]["visits"]["colmar"]
        finance = itinerary_fare_references(plan, ["colmar"])["colmar"]
        self.assertEqual(legacy["outbound"]["range_eur"], finance["outbound"]["range_eur"])
        self.assertNotIn("origin_station", legacy["outbound"]["references"][0])
        self.assertIn("origin_station", finance["outbound"]["references"][0])
        self.assertIn("destination_station", finance["outbound"]["references"][0])

    def test_grouped_fare_requires_review_and_is_not_adoptable(self):
        plan = add_undated_choices(self.plan, self.catalog, ["colmar"], FRANCE_STAGE)
        refs = self.project(plan)["destination_details"]["colmar"]["directional_references"]
        choices = {"outbound": refs["outbound"]["references"][0], "inbound": None}
        adopt_fare(self.state, plan, "colmar", choices)
        from ux48_weekend_groups_model import empty_groups, create_group
        groups = create_group(empty_groups(plan), plan, self.catalog,
                              name="Synthetic trip", destinations=["colmar", "nancy"], nights=1)
        report = self.project(plan, groups=groups)
        self.assertEqual(report["destination_details"]["colmar"]["fare_adoption_state"], "review")
        self.assertTrue(report["destination_details"]["colmar"]["grouping_unresolved"])
        self.assertIsNone(report["destination_details"]["colmar"]["known_brl"])
        self.state["ux48_weekend_groups"] = groups
        with self.assertRaises(ValueError):
            adopt_fare(self.state, plan, "colmar", choices)

    def test_simulation_compatible_adoptions_are_read_only_and_independent(self):
        from financial_adoption_model import simulation_adoptions
        plan = deepcopy(self.plan)
        inputs = italy_fixture(plan)
        adopt_housing(self.state, plan, housing_fixture(plan), self.tax)
        adopt_italy(self.state, plan, inputs)
        adopt_food(self.state, plan, base_id=plan["base_city"], window=housing_window(plan),
                   scenario_id=plan["budget_scenario"], fx=6.7, common_basket=True)
        before = deepcopy(self.state)
        records = decisions(self.state, plan)
        active, _ = simulation_adoptions(plan, records, self.tax, use_adopted=True)
        self.assertEqual(set(active), {"housing", "italy", "food"})
        alternative = {**plan, "base_city": "strasbourg"}
        active, status = simulation_adoptions(alternative, records, self.tax, use_adopted=True)
        self.assertEqual(set(active), {"italy"})
        self.assertEqual(status["housing"]["state"], "review")
        self.assertEqual(status["food"]["state"], "review")
        self.assertEqual(simulation_adoptions(plan, records, self.tax, use_adopted=False), ({}, {}))
        self.assertEqual(self.state, before)
        report = self.project(plan)
        self.check_reconciliation(report)
        self.assertEqual(self.ledger(report, "groceries"), Decimal("7871.16"))

    def test_same_date_italy_source_revision_and_housing_version_are_checked(self):
        plan = deepcopy(self.plan)
        adopt_italy(self.state, plan, italy_fixture(plan))
        adopt_housing(self.state, plan, housing_fixture(plan), self.tax)
        payload = load_honeymoon()
        with patch("financial_adoption_model.load_honeymoon", return_value={**payload, "review_fixture": True}):
            self.assertEqual(self.project(plan)["adoption_status"]["italy"]["state"], "review")
        with patch("financial_adoption_model.housing_source_version", return_value="changed"):
            self.assertEqual(self.project(plan)["adoption_status"]["housing"]["state"], "review")

    def test_real_consumers_read_adopted_session_projection(self):
        from streamlit.testing.v1 import AppTest
        adopt_housing(self.state, self.plan, housing_fixture(self.plan), self.tax)
        adopt_italy(self.state, self.plan, italy_fixture(self.plan))
        adopt_food(self.state, self.plan, base_id=self.plan["base_city"], window=housing_window(self.plan),
                   scenario_id=self.plan["budget_scenario"], fx=6.7, common_basket=True)
        self.plan = add_undated_choices(self.plan, self.catalog, ["colmar"], FRANCE_STAGE)
        refs = self.project()["destination_details"]["colmar"]["directional_references"]
        adopt_fare(self.state, self.plan, "colmar", {"outbound": refs["outbound"]["references"][0],
                                                   "inbound": None})
        from route_budget_model import grounded_itinerary_projection
        expected = grounded_itinerary_projection(self.data,False,self.plan,catalog=self.catalog,adoptions=decisions(self.state,self.plan))
        common = """
import streamlit as st
from attractions_model import load_attractions
from data_model import load_data
plan=st.session_state["test_plan"]
catalog=load_attractions()
data=load_data()
"""
        scripts = {
            "Planejar": "from itinerary_flow_ui import _compact_budget\n_compact_budget(plan,catalog,data,False,visual=True,show_link=False)",
            "Visão financeira": "from budget_sections_ui import render_budget_summary\nrender_budget_summary(data,plan,False)",
            "Memória": "from budget_sections_ui import render_budget_details\nrender_budget_details(data,plan,False)",
            "Simulações": "from route_budget_ui import render_route_budget\nrender_route_budget(data,False,plan,context='simulation',grounded=True)",
            "Cotações": "from financial_quotes_ui import _render_housing\n_render_housing(data,plan,False,None)",
        }
        observed = {}
        for name, script in scripts.items():
            with self.subTest(name=name), patch("budget_sections_ui.render_quotes_details"):
                app = AppTest.from_string(common + script, default_timeout=120)
                app.session_state["test_plan"] = deepcopy(self.plan)
                for k, v in self.state.items():
                    app.session_state[k] = deepcopy(v)
                app.run()
                self.assertFalse(app.exception, [e.message for e in app.exception])
                label = "Moradia · valor líquido" if name == "Cotações" else "Subtotal das despesas consideradas"
                metric = next(m.value for m in app.metric if m.label == label)
                housing_net=sum(r["amount_brl"] for r in expected["rows"]
                                if r["key"] in ("rent","housing_fees","utilities","covered_fees")
                                and r["amount_brl"] is not None)
                self.assertEqual(metric, money_brl(housing_net if name == "Cotações"
                                                  else expected["partial_total_brl"]))
                if name == "Cotações":
                    self.assertTrue(any("Valor escolhido para o orçamento" in c.value for c in app.caption))
                observed[name] = metric
        print("FIN06B_UI_OBSERVED", observed)

    def test_housing_editor_requires_second_explicit_action(self):
        from streamlit.testing.v1 import AppTest
        from financial_quote_handoff import editor_namespace
        inputs = housing_fixture(self.plan)
        script = """
import streamlit as st
from housing_finance_ui import render_housing_evidence
from route_budget_ui import render_route_budget
from data_model import load_data
from rec08_economic_comparison_model import housing_window
plan=st.session_state["test_plan"]
render_housing_evidence(plan,plan["base_city"],housing_window(plan),6.3,7.1,
                        st.session_state["test_tax"],scenario_id=plan["budget_scenario"],
                        allow_current_adoption=True)
render_route_budget(load_data(),False,plan)
"""
        app = AppTest.from_string(script, default_timeout=120)
        app.session_state["test_plan"] = deepcopy(self.plan)
        app.session_state["test_tax"] = self.tax
        app.session_state["rec03a_identity"] = self.state["rec03a_identity"]
        ns = editor_namespace(self.plan, self.state["rec03a_identity"], self.plan["base_city"], inputs["window"])
        with patch("housing_finance_ui.load_housing_references", return_value=({}, [inputs["row"]])):
            app.run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            app.checkbox(key=ns+"open").check().run()
            app.selectbox(key=ns+"selected").set_value(inputs["row"]["id"]).run()
            for widget in app.checkbox:
                if widget.key and widget.key.startswith(ns) and widget.key.endswith("_scope_ack"):
                    widget.check().run()
                    break
            next(w for w in app.checkbox if w.key and w.key.startswith(ns) and w.key.endswith("_apply")).check().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertNotIn(KEY, app.session_state)
            next(w for w in app.button if w.label == "Adotar moradia no orçamento da viagem").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertIn("housing", decisions({k: app.session_state[k] for k in (KEY, "rec03a_identity") if k in app.session_state}, self.plan))
            app.button(key="fin06b_remove_summary_housing").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertNotIn("housing", decisions({k: app.session_state[k] for k in (KEY, "rec03a_identity") if k in app.session_state}, self.plan))


    def test_full_app_food_adoption_and_simulation_starting_point(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest
        root = Path(__file__).resolve().parents[1]
        with patch("quote_research_ui._store", return_value=None):
            app = AppTest.from_file(str(root/"app.py"), default_timeout=120).run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            plan = deepcopy(app.session_state["advisor_plan"])
            app.button(key="ux64_sidebar_nav_2").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
            app.checkbox(key="ux127_custom_simulation").check().run()
            app.selectbox(key="ux94_simulation_city").set_value(plan["base_city"]).run()
            app.button(key="fin01_use_plan_duration").click().run()
            app.checkbox(key="fin01_grocery_override").check().run()
            app.number_input(key="fin01_grocery_daily").set_value(20.).run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertNotIn(KEY, app.session_state)
            app.button(key="fin06b_adopt_food").click().run()
            app.run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            original = deepcopy(app.session_state[KEY])
            def totals():
                return {m.label:m.value for m in app.metric}
            self.assertEqual(app.radio(key="fin06b_simulation_basis").value, "Orçamento adotado")
            self.assertTrue(app.checkbox(key="fin06b_inherit_food").value)
            self.assertEqual(totals()["Subtotal das despesas consideradas"], totals()["Subtotal parcial · roteiro atual"])
            app.radio(key="fin06b_simulation_basis").set_value("Referência histórica").run()
            app.checkbox(key="fin01_grocery_override").uncheck().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertNotEqual(totals()["Subtotal das despesas consideradas"], totals()["Subtotal parcial · roteiro atual"])
            self.assertEqual(app.session_state[KEY], original)
            app.radio(key="fin06b_simulation_basis").set_value("Orçamento adotado").run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(totals()["Subtotal das despesas consideradas"], totals()["Subtotal parcial · roteiro atual"])
            expected = totals()["Subtotal parcial · roteiro atual"]
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual(totals()["Subtotal das despesas consideradas"], expected)
            self.assertEqual(app.session_state[KEY], original)
            self.assertEqual(app.session_state["advisor_plan"], plan)

    def test_directional_editor_requires_explicit_action(self):
        from streamlit.testing.v1 import AppTest
        plan = add_undated_choices(self.plan, self.catalog, ["colmar"], FRANCE_STAGE)
        script = """
import streamlit as st
from data_model import load_data
from route_budget_ui import render_route_budget
render_route_budget(load_data(),False,st.session_state["test_plan"])
"""
        app = AppTest.from_string(script, default_timeout=120)
        app.session_state["test_plan"] = deepcopy(plan)
        app.session_state["rec03a_identity"] = self.state["rec03a_identity"]
        app.run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        before = next(m.value for m in app.metric if m.label == "Subtotal das despesas consideradas")
        from hashlib import sha256
        refs = self.project(plan)["destination_details"]["colmar"]["directional_references"]
        suffix = sha256(repr((plan["base_city"], plan["departure_date"], plan["total_days"],
                             plan["italy_days"], "colmar", refs)).encode()).hexdigest()[:14]
        prefix = "fin06b_fare_summary_" + suffix
        selector=next(w for w in app.selectbox if w.label=="Consultar passeio ou viagem")
        selector.set_value(("destination","colmar")).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        idx = next(i for i,r in enumerate(refs["outbound"]["references"]) if r["couple_eur"]==58)
        app.selectbox(key=prefix+"_outbound").set_value(idx).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertNotIn(KEY, app.session_state)
        self.assertTrue(any("Condições:" in c.value and "elegibilidade" in c.value for c in app.caption))
        app.button(key=prefix+"_apply").click().run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertNotEqual(next(m.value for m in app.metric if m.label == "Subtotal das despesas consideradas"),before)
        self.assertIn("colmar",app.session_state[KEY]["records"]["fares"])
        app.button(key=prefix+"_remove").click().run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertEqual(next(m.value for m in app.metric if m.label == "Subtotal das despesas consideradas"),before)


if __name__ == "__main__":
    unittest.main()
