"""FIN05C: compare real ledgers, preserve missing data and avoid UI state mutation."""
from copy import deepcopy
from decimal import Decimal
import unittest

from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_comparison_model import compare_route_estimates


class FinancialComparisonTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data()
        self.plan = new_plan(base="strasbourg")
        self.plan.update(total_days=75, italy_days=15)
        self.current = current_itinerary_projection(self.data, False, self.plan)

    def test_qa_b2_actual_duration_roundtrip_reset_preserves_plan(self):
        from pathlib import Path
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        from tests.nav_helpers import open_public
        from tools.visual_qa.global_qa.fixtures import build_fixture
        from financial_quote_handoff import simulation_draft
        plan,wishes=build_fixture("filled")
        days=plan["total_days"]-plan["italy_days"]
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120)
        with patch("continuity_ui._private_store",return_value=None):
            app.run()
            app.session_state["advisor_plan"]=deepcopy(plan)
            app.session_state["ux502_interests"]=deepcopy(wishes)
            open_public(app,"Orçamento","Simulações")
            before=deepcopy(app.session_state["advisor_plan"])
            interests=deepcopy(app.session_state["ux502_interests"])
            def clean():
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertEqual(app.session_state["advisor_plan"],before)
                self.assertEqual(app.session_state["ux502_interests"],interests)
            def scope(n):
                return f'{plan["italy_days"]+n} dias · Itália {plan["italy_days"]} · base {n}'
            def pair(n):
                clean()
                captions=[c.value for c in app.caption]
                # The compact comparison combines city and duration in one caption.
                # Match the complete duration suffix, preserving counts and values.
                def count_scope(expected):
                    return sum(c==expected or c.endswith(" · "+expected) for c in captions)
                self.assertEqual(count_scope(scope(days)),2 if n==days else 1)
                if n!=days:
                    self.assertEqual(count_scope(scope(n)),1)
                return next(m.value for m in app.metric if m.label=="Subtotal parcial · roteiro atual")
            app.checkbox(key="ux127_custom_simulation").uncheck().run()
            clean()
            from route_budget_model import grounded_itinerary_projection
            from financial_dashboard_model import dashboard_projection
            from stage_expense_distribution_ui import STAY_KEYS, SHARED_KEYS
            from data_model import money_brl
            official=dashboard_projection(grounded_itinerary_projection(self.data,False,plan))
            def rows_markup():
                return [m.value for m in app.markdown if 'class="ux142-expense"' in m.value]
            official_rows=rows_markup()
            self.assertEqual(len(official_rows),6)
            for key in STAY_KEYS+SHARED_KEYS:
                g=official["by_key"].get(key)
                if g and not g["no_selection"] and any(r["amount_brl"] is not None for r in g["rows"]):
                    self.assertIn(money_brl(g["amount_brl"])," ".join(official_rows))
            self.assertTrue(app.slider(key="unified_stay").disabled)
            self.assertFalse(any(m.label=="Subtotal parcial · roteiro atual" for m in app.metric))
            app.checkbox(key="ux127_custom_simulation").check().run()
            original=pair(days)
            app.slider(key="unified_stay").set_value(days+1).run()
            self.assertEqual(pair(days+1),original)
            self.assertEqual(simulation_draft(app.session_state,before)["days"],days+1)
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            clean()
            app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
            self.assertEqual(pair(days+1),original)
            app.button(key="fin06b1_reset_alternative").click().run()
            self.assertEqual(pair(days),original)
            self.assertEqual(simulation_draft(app.session_state,before)["days"],days)
            app.checkbox(key="ux127_custom_simulation").uncheck().run()
            clean()
            self.assertEqual(rows_markup(),official_rows)

    def test_identical_reports(self):
        before = deepcopy(self.current)
        view = compare_route_estimates(self.current, self.current)
        self.assertEqual(view["partial_delta_brl"], Decimal("0.00"))
        self.assertEqual(view["unallocated_delta_brl"], Decimal("0.00"))
        self.assertFalse(view["coverage_differs"])
        self.assertEqual(self.current, before)

    def test_real_alternatives_reconcile(self):
        before = deepcopy(self.plan)
        for city in ("mulhouse", "colmar"):
            alternative = current_itinerary_projection(
                self.data, False, {**self.plan, "base_city": city, "total_days": 70})
            view = compare_route_estimates(self.current, alternative)
            self.assertTrue(view["coverage_differs"])
            self.assertEqual(view["partial_delta_brl"],
                             alternative["partial_total_brl"] - self.current["partial_total_brl"])
            self.assertEqual(sum((row["delta_brl"] for row in view["rows"]
                                  if row["delta_brl"] is not None), Decimal("0"))
                             + view["unallocated_delta_brl"], view["partial_delta_brl"])
            housing = next(row for row in view["rows"] if row["key"] == "housing")
            self.assertIn("não equivalentes", housing["status"])
        self.assertEqual(self.plan, before)

    def test_ux140_stage_partition_reconciles_and_keeps_missing_values(self):
        from financial_comparison_ui import _STAGE_GROUPS, _stage_amount
        from financial_dashboard_model import dashboard_projection, ZERO
        from data_model import money_brl
        from route_budget_model import grounded_itinerary_projection
        from tests.test_fin07a_consumer_projection import fixture
        for report in (self.current,grounded_itinerary_projection(self.data,False,fixture())):
            before=deepcopy(report)
            view=dashboard_projection(report)
            keys=[key for stage in _STAGE_GROUPS for key in stage]+["reserve","reconciliation"]
            self.assertEqual(len(keys),len(set(keys)))
            self.assertTrue(set(view["by_key"])<=set(keys))
            self.assertEqual(sum((view["by_key"][key]["amount_brl"] for key in keys
                                  if key in view["by_key"]),ZERO),view["total_brl"])
            self.assertEqual(view["reserve_brl"],view["by_key"]["reserve"]["amount_brl"])
            self.assertEqual(_stage_amount(view,("reserve",)),money_brl(view["reserve_brl"]))
            self.assertEqual(report,before)
        self.assertEqual(_stage_amount(None,("italy",)),"Indisponível")
        self.assertEqual(_stage_amount({"by_key":{}},("italy",)),"A pesquisar")
        self.assertEqual(_stage_amount({"by_key":{"italy":{"amount_brl":ZERO,
            "missing":True,"rows":[{"amount_brl":None}]}}},("italy",)),"A pesquisar")

    def test_unknown_outings_not_zero_or_savings(self):
        alternative = deepcopy(self.current)
        alternative["price_state"] = "unknown"
        alternative["destination_ids"] = ("interlaken",)
        view = compare_route_estimates(self.current, alternative)
        row = next(row for row in view["rows"] if row["key"] == "outings")
        self.assertIsNone(row["alternative_brl"])
        self.assertIsNone(row["delta_brl"])
        self.assertTrue(view["coverage_differs"])

    def test_unavailable_and_inconsistent(self):
        self.assertIsNone(compare_route_estimates(self.current, None))
        self.assertIsNone(compare_route_estimates(self.current, {**self.current, "available": False}))
        with self.assertRaises(ValueError):
            compare_route_estimates(self.current, {**self.current,
                "partial_total_brl": self.current["partial_total_brl"] + Decimal(".01")})

    def test_signed_adjustment_and_deposit_not_added(self):
        alternative = deepcopy(self.current)
        alternative["rows"].append({"key": "covered_fees", "label": "Dedução",
                                    "amount_brl": Decimal("-100.00"), "origin": "Conciliação explícita"})
        alternative["partial_total_brl"] -= Decimal("100.00")
        alternative["deposit_brl"] = Decimal("2000.00")
        view = compare_route_estimates(self.current, alternative)
        self.assertEqual(view["partial_delta_brl"], Decimal("-100.00"))
        row = next(row for row in view["rows"] if row["key"] == "reconciliation")
        self.assertEqual(row["delta_brl"], Decimal("-100.00"))

    def test_italy_window_and_draft_roundtrip(self):
        from financial_quote_handoff import (window_for_days, remember_simulation,
            restore_simulation, simulation_draft)
        state = {"ux_mode_value": "Simulação", "fin05c_italy_days": 10,
                 "scenario_base_selected": "strasbourg", "ux_days_value": 60,
                 "unified_override_rent": True}
        remember_simulation(state, self.plan, "strasbourg", 60, True)
        self.assertEqual(simulation_draft(state, self.plan)["italy_days"], 10)
        state.pop("fin05c_italy_days")
        self.assertFalse(restore_simulation(state, self.plan))
        self.assertEqual(state["fin05c_italy_days"], 10)
        state["fin05c_italy_days"] = 12
        self.assertTrue(restore_simulation(state, self.plan))
        self.assertFalse(state["unified_override_rent"])
        self.assertNotEqual(window_for_days(self.plan, 60, 10),
                            window_for_days(self.plan, 60, 12))
        self.assertEqual(self.plan["italy_days"], 15)

    def test_reserve_only_change_and_assumptions(self):
        alternative = deepcopy(self.current)
        reserve = next(r for r in alternative["rows"] if r["key"] == "reserve")
        reserve["amount_brl"] += Decimal("500")
        alternative["reserve_brl"] += Decimal("500")
        alternative["partial_total_brl"] += Decimal("500")
        view = compare_route_estimates(self.current, alternative)
        self.assertEqual(view["reserve_delta_brl"], Decimal("500"))
        self.assertEqual(view["expense_delta_brl"], Decimal("0"))
        self.assertTrue(view["assumptions_differ"])
        self.assertFalse(view["coverage_differs"])

    def test_alternative_italy_calculator_uses_selected_days(self):
        from italy_budget_ui import exploratory_italy_plan
        from italy_honeymoon_model import load_honeymoon, italy_budget_preview, ticket_sample, AIRPORT_TICKET_IDS
        data = load_honeymoon()
        before = deepcopy(self.plan)
        for days in (8, 10, 15):
            plan = exploratory_italy_plan(self.plan, data, days, "balanced", 3, 0, "maiori")
            snapshot = plan["italy_proposal"]
            sample = ticket_sample(data, "balanced", snapshot=snapshot, visits=[])
            allocations = {r["id"]:"italy" for r in sample["items"] if r["id"] in AIRPORT_TICKET_IDS}
            preview = italy_budget_preview(data, "balanced", dict(rome_hotel_night=100,
                coast_hotel_night=100, food_couple_per_day=50, extra_local_transport=100,
                additional_admissions=0), 6.3, italy_days=days, remaining_allowance_eur=100,
                airport_allocations=allocations, snapshot=snapshot, visits=[])
            self.assertTrue(preview["eligible"])
            self.assertEqual(preview["components_eur"]["food_couple_per_day"], days*50)
            self.assertEqual(preview["window"]["nights"], days-1)
        self.assertEqual(self.plan, before)

    def test_italy_state_cleared_on_plan_change(self):
        from financial_quote_handoff import remember_simulation, restore_simulation
        state = {"ux_mode_value":"Simulação", "fin05c_italy_days":8,
                 "fin03b_apply_stale":True}
        remember_simulation(state, self.plan, "strasbourg", 60, True)
        restore_simulation(state, {**self.plan, "plan_id":"new"})
        self.assertNotIn("fin05c_italy_days", state)
        self.assertNotIn("fin03b_apply_stale", state)

    def test_same_duration_without_compatible_italy_snapshot(self):
        from italy_budget_ui import needs_exploratory_italy
        self.assertTrue(needs_exploratory_italy(self.plan, 15))
        self.assertTrue(needs_exploratory_italy({**self.plan, "italy_proposal":{"days":10}}, 15))
        self.assertFalse(needs_exploratory_italy({**self.plan, "italy_proposal":{"days":15}}, 15))
        self.assertFalse(needs_exploratory_italy({**self.plan, "italy_days":10}, 10))
        self.assertTrue(needs_exploratory_italy(self.plan, 10))

    def test_short_italy_housing_transfer_is_exploratory_only(self):
        from italy_budget_ui import exploratory_italy_plan
        from italy_honeymoon_model import load_honeymoon
        from italy_housing_model import prepare_fin03b_inputs, FOOD_FIELDS
        for days in (8, 9):
            snapshot = exploratory_italy_plan(self.plan, load_honeymoon(), days,
                "balanced", 3, 0, "maiori")["italy_proposal"]
            stays = {slot:{"city":city, "nightly_eur":100, "mandatory_fees_eur":0}
                     for slot, city in (("rome","rome"),("coast","maiori"))}
            food = {field:10 for field in FOOD_FIELDS}
            with self.assertRaises(ValueError):
                prepare_fin03b_inputs(snapshot, stays, food, breakfasts_covered=0)
            values = prepare_fin03b_inputs(snapshot, stays, food, breakfasts_covered=0,
                                           simulation_only=True)
            self.assertEqual(values["rome_hotel_night"],100)
            self.assertEqual(values["coast_hotel_night"],100)
            self.assertEqual(values["food_couple_per_day"],len(FOOD_FIELDS)*10)

    def test_italy_conflict_blocks_alternative_approval(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
import streamlit as st
from data_model import load_data, get_scenario
from trip_plan_model import new_plan
from italy_budget_ui import render_alternative_italy_budget
plan = new_plan(base="strasbourg")
plan.update(total_days=75, italy_days=15, flexible_visits=[
    {"stage":"Itália","destination_id":"italy_rome","attractions":[],
     "period":"Durante Roma","exact_date":"2027-09-20"}])
st.session_state["test_result"] = render_alternative_italy_budget(
    get_scenario(load_data(),"70k"),plan,6.3,8)
""", default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any("Conflitos de calendário" in w.value for w in app.warning))
        self.assertFalse(any(c.key and c.key.startswith("fin03b_apply_") for c in app.checkbox))
        self.assertIsNone(app.session_state["test_result"])

    def test_priorities_survive_unavailable_comparison_only_if_alternative_valid(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
import streamlit as st
from decimal import Decimal
from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_comparison_ui import render_financial_comparison
p = new_plan(base="strasbourg")
p.update(total_days=75, italy_days=15)
r = current_itinerary_projection(load_data(), False, p)
broken = {**r,"partial_total_brl":r["partial_total_brl"] + Decimal(".01")}
mode = st.radio("Cenário",["Atual indisponível","Atual inconsistente","Alternativa inconsistente","Alternativa ausente"])
if mode == "Atual indisponível":
    render_financial_comparison(None,r)
elif mode == "Atual inconsistente":
    render_financial_comparison(broken,r)
elif mode == "Alternativa inconsistente":
    render_financial_comparison(r,broken)
else:
    render_financial_comparison(r,None)
""", default_timeout=120).run()
        for mode in ("Atual indisponível","Atual inconsistente","Alternativa inconsistente","Alternativa ausente"):
            app.radio[0].set_value(mode).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any("Comparação indisponível" in w.value for w in app.warning))
            self.assertFalse(app.metric)
            self.assertFalse(any("Diferença aritmética dos subtotais" in m.value for m in app.markdown))
            self.assertEqual(any("Prioridades da alternativa simulada" in m.value for m in app.markdown),
                             mode.startswith("Atual"))
            self.assertEqual(app.button(key="fin05c_open_quotes").label,"Consultar cotações")

    def test_primary_summary_range_and_fallback_without_duplicate_amounts(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
import streamlit as st
from decimal import Decimal
from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_comparison_ui import render_financial_comparison
p = new_plan(base="strasbourg")
p.update(total_days=75, italy_days=15)
r = current_itinerary_projection(load_data(), False, p)
a = {**r, "conditional_range_brl":(r["partial_total_brl"]+Decimal("100"),r["partial_total_brl"]+Decimal("200")),
     "target_brl":Decimal("100000"), "partial_difference_to_target_brl":r["partial_total_brl"]-Decimal("100000"),
     "range_difference_to_target_brl":(r["partial_total_brl"]-Decimal("99900"),r["partial_total_brl"]-Decimal("99800"))}
st.session_state["expected"] = r["partial_total_brl"]
fallback = st.checkbox("Sem relatório atual")
render_financial_comparison(None if fallback else r, a, primary_summary=True)
""", default_timeout=120).run()
        from data_model import money_brl
        for fallback in (False,True):
            app.checkbox[0].set_value(fallback).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertEqual(len(app.metric),1 if fallback else 2)
            self.assertEqual(next(m.value for m in app.metric if m.label=="Subtotal das despesas consideradas"),
                             money_brl(app.session_state["expected"]))
            self.assertEqual(sum("Com adicionais hipotéticos:" in m.value for m in app.markdown),1)
            self.assertEqual(sum("Meta de comparação:" in m.value for m in app.caption),1)
            self.assertTrue(any("Total parcial mais a faixa" in m.value and "Não é previsão probabilística" in m.value
                                and "outras despesas ainda podem variar" in m.value for m in app.caption))
            self.assertEqual(sum("Câmbio dos passeios:" in m.value for m in app.caption),1 if fallback else 2)
            self.assertEqual(any("Diferença aritmética dos subtotais" in m.value for m in app.markdown),not fallback)

    def test_summary_outing_status_and_expense_highlights(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
import streamlit as st
from copy import deepcopy
from decimal import Decimal
from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_comparison_ui import render_financial_comparison
p = new_plan(base="strasbourg")
p.update(total_days=75, italy_days=15)
r = current_itinerary_projection(load_data(),False,p)
a = deepcopy(r)
# Synthetic changes on a reconciled report. Reserve and credit exceed expense deltas.
deltas = {"reserve":Decimal("9000"),"rent":Decimal("500"),"groceries":Decimal("400"),"transport":Decimal("300")}
for row in a["rows"]:
    if row["key"] in deltas:
        row["amount_brl"] += deltas[row["key"]]
        a["partial_total_brl"] += deltas[row["key"]]
a["reserve_brl"] += deltas["reserve"]
a["rows"].append({"key":"covered_fees","label":"Dedução de teste","origin":"Conciliação explícita","amount_brl":Decimal("-8000")})
a["partial_total_brl"] -= Decimal("8000")
mode = st.radio("Passeios",["empty","unknown","partial"])
a["price_state"] = mode
a["destination_ids"] = () if mode=="empty" else ("interlaken",)
outing = next(row for row in a["rows"] if row["key"]=="excursions")
known = Decimal("1234") if mode=="partial" else Decimal("0")
a["partial_total_brl"] += known - outing["amount_brl"]
outing["amount_brl"] = known
a["known_outings_brl"] = known if mode=="partial" else None
fallback = st.checkbox("Sem relatório atual")
render_financial_comparison(None if fallback else r,a,primary_summary=True)
""",default_timeout=120).run()
        from data_model import money_brl
        expected = {"empty":"Nenhum passeio selecionado","unknown":"Custos a pesquisar",
                    "partial":money_brl(Decimal("1234"))+" em referências parciais"}
        for mode, label in expected.items():
            app.radio[0].set_value(mode).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertTrue(any(m.value in (
                "Projeção fundamentada · Passeios: "+label,
                "Referência histórica · Passeios: "+label,
            ) for m in app.caption))
            self.assertTrue(any("Ajustes de conciliação (não são despesas):" in m.value for m in app.caption))
            markup = [m.value for m in app.markdown]
            for category in ("Moradia principal","Alimentação","Transporte urbano"):
                self.assertTrue(any(m.startswith("**"+category+"** · ") for m in markup),category)
            self.assertFalse(any(m.startswith(("**Reserva de emergência** · ","**Ajustes de cálculo (não são despesas)** · ")) for m in markup))
            self.assertTrue(any("Ajustes de cálculo" in frame.value.to_string() for frame in app.dataframe))
        app.checkbox[0].check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any(m.value=="Passeios: "+expected["partial"] for m in app.caption))
        self.assertEqual(sum("Câmbio dos passeios:" in m.value for m in app.caption),1)

    def test_real_ui_read_only(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string("""
import streamlit as st
from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_comparison_ui import render_financial_comparison
p = new_plan(base="strasbourg")
p.update(total_days=75, italy_days=15)
r = current_itinerary_projection(load_data(), False, p)
st.session_state["fin04a_scope"] = "existing-scope"
render_financial_comparison(r, r)
""", default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertEqual(len(app.metric), 2)
        self.assertEqual(app.session_state["fin04a_scope"], "existing-scope")
        self.assertEqual(app.button(key="fin05c_open_quotes").label, "Consultar cotações")


if __name__ == "__main__":
    unittest.main()
