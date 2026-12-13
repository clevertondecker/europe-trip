"""FIN04A AppTest: actual displayed amounts and state isolation."""
import unittest
from streamlit.testing.v1 import AppTest
from data_model import load_data, money_brl
from route_budget_model import itinerary_cost_basis, route_budget_projection


class RouteBudgetAppTest(unittest.TestCase):
    def test_rendered_subtotal_range_target_and_account_reset(self):
        script = """
import streamlit as st
from route_budget_ui import render_route_budget
from data_model import load_data
from trip_plan_model import new_plan
from rec03a_session import sync_identity
if "test_plan" not in st.session_state:
    plan = new_plan()
    plan["packages"] = {"colmar": [], "interlaken": []}
    st.session_state["test_plan"] = plan
sync_identity(st.session_state, st.session_state.get("test_identity", "a"))
if st.session_state.get("test_restore"):
    from rec03a_session import clear_recommendation_context
    clear_recommendation_context(st.session_state, clear_finance=True)
    st.session_state["test_restore"] = False
if st.session_state.get("test_visible", True):
    render_route_budget(load_data(), False, st.session_state["test_plan"],
                        eur_fx=st.session_state.get("test_fx", 6.3),
                        target=st.session_state.get("test_target", 70000))
"""
        app = AppTest.from_string(script, default_timeout=120).run()
        self.assertFalse(app.exception, [x.message for x in app.exception])
        plan = app.session_state["test_plan"]
        expected = route_budget_projection(plan, itinerary_cost_basis(load_data(), False, plan))
        self.assertEqual(app.metric[0].value, money_brl(expected["partial_total_brl"]))
        scope = app.session_state["fin04a_scope"]
        app.checkbox(key="fin04a_range_" + scope).check().run()
        app.number_input(key="fin04a_low_" + scope).set_value(1000.).run()
        self.assertFalse(any("Com adicionais hipotéticos:" in x.value for x in app.markdown))
        app.number_input(key="fin04a_high_" + scope).set_value(2000.).run()
        self.assertFalse(app.exception, [x.message for x in app.exception])
        markdown = [x.value for x in app.markdown]
        ranges = [i for i, value in enumerate(markdown) if "Com adicionais hipotéticos:" in value]
        self.assertEqual(len(ranges), 1)
        self.assertIn(money_brl(expected["partial_total_brl"] + 1000), markdown[ranges[0]])
        self.assertIn(money_brl(expected["partial_total_brl"] + 2000), markdown[ranges[0]])
        reserve = next(i for i, value in enumerate(markdown) if value == "**" + money_brl(expected["reserve_brl"]) + "**")
        self.assertLess(ranges[0], reserve)
        self.assertEqual(app.metric[0].value, money_brl(expected["partial_total_brl"]))
        app.number_input(key="fin04a_high_" + scope).set_value(500.).run()
        self.assertTrue(any("mínima não pode exceder" in x.value for x in app.warning))
        self.assertFalse(any("Com adicionais hipotéticos:" in x.value for x in app.markdown))
        app.number_input(key="fin04a_high_" + scope).set_value(2000.).run()
        app.checkbox(key="fin04a_range_" + scope).uncheck().run()
        self.assertFalse(any("Com adicionais hipotéticos:" in x.value for x in app.markdown))
        app.checkbox(key="fin04a_range_" + scope).check().run()
        app.number_input(key="fin04a_low_" + scope).set_value(1000.).run()
        app.number_input(key="fin04a_high_" + scope).set_value(2000.).run()
        app.session_state["test_visible"] = False
        app.run()
        self.assertFalse(any(x.key == "fin04a_low_" + scope for x in app.number_input))
        self.assertEqual(app.session_state["fin04a_low_" + scope + "_shadow"], 1000.)
        app.session_state["test_visible"] = True
        app.run()
        self.assertTrue(app.checkbox(key="fin04a_range_" + scope).value)
        self.assertEqual(app.number_input(key="fin04a_low_" + scope).value, 1000.)
        self.assertEqual(app.number_input(key="fin04a_high_" + scope).value, 2000.)
        app.session_state["test_target"] = 80000
        app.run()
        self.assertEqual(app.metric[0].value, money_brl(expected["partial_total_brl"]))
        self.assertEqual(app.number_input(key="fin04a_low_" + scope).value, 1000.)
        plan = dict(app.session_state["test_plan"])
        plan["revision"] += 1
        app.session_state["test_plan"] = plan
        app.run()
        self.assertEqual(app.session_state["fin04a_scope"], scope)
        self.assertEqual(app.number_input(key="fin04a_high_" + scope).value, 2000.)
        app.session_state["test_fx"] = 8.0
        app.run()
        self.assertNotEqual(app.session_state["fin04a_scope"], scope)
        self.assertFalse(app.checkbox(key="fin04a_range_" + app.session_state["fin04a_scope"]).value)
        scope = app.session_state["fin04a_scope"]
        app.checkbox(key="fin04a_range_" + scope).check().run()
        app.number_input(key="fin04a_low_" + scope).set_value(123.).run()
        app.session_state["test_restore"] = True
        app.run()
        self.assertEqual(app.session_state["fin04a_scope"], scope)
        self.assertFalse(app.checkbox(key="fin04a_range_" + scope).value)
        app.checkbox(key="fin04a_range_" + scope).check().run()
        app.number_input(key="fin04a_low_" + scope).set_value(321.).run()
        app.session_state["test_identity"] = "b"
        app.run()
        self.assertFalse(app.exception, [x.message for x in app.exception])
        self.assertNotEqual(app.session_state["fin04a_scope"], scope)
        self.assertFalse(app.checkbox(key="fin04a_range_" + app.session_state["fin04a_scope"]).value)

    def test_unknown_does_not_show_zero_and_italy_warning(self):
        script = """
from route_budget_ui import render_route_budget
from data_model import load_data
from trip_plan_model import new_plan
plan = new_plan()
plan.update(italy_days=15, total_days=75, packages={"interlaken": []})
render_route_budget(load_data(), False, plan)
"""
        app = AppTest.from_string(script, default_timeout=120).run()
        self.assertFalse(app.exception, [x.message for x in app.exception])
        row = next(frame.value for frame in app.dataframe
                   if {"Categoria","Valor considerado"} <= set(frame.value.columns))
        self.assertEqual(row.loc[row["Categoria"] == "Passeios europeus selecionados", "Valor considerado"].iloc[0],
                         "Custos a pesquisar")
        self.assertTrue(any("15 dias" in x.value and "10 dias" in x.value for x in app.warning))

    def test_manual_adjustment_guidance_and_alternative_italy_duration(self):
        script = """
import streamlit as st
from route_budget_ui import render_route_budget
from data_model import load_data, get_scenario
from trip_plan_model import new_plan
from unified_budget import resolve_french_budget, scenario_total
from budget_composition_model import compose_budget
data = load_data()
if "test_plan" not in st.session_state:
    st.session_state["test_plan"] = new_plan()
plan = dict(st.session_state["test_plan"])
plan.update(italy_days=15, total_days=75, packages=st.session_state.get("test_packages", {}))
scenario = get_scenario(data, plan["budget_scenario"])
scenario["reference_italy_days"] = 12
budget = resolve_french_budget(scenario, False)
result = scenario_total(scenario, budget, french_days=60, outings_weekly=0,
                        outing_couple_eur=0, fx_brl_per_eur=6.3, use_budget_dining=True,
                        excursions_delta_brl=2000, compare_historical_cap=False)
composition = compose_budget(scenario, budget, result, custom=True, italy_days=15)
audit=st.expander("Detalhes financeiros e auditoria")
render_route_budget(data, False, plan, result=result, composition=composition,
                    manual_outing_delta=2000,details_container=audit)
"""
        app = AppTest.from_string(script, default_timeout=120).run()
        self.assertFalse(app.exception, [x.message for x in app.exception])
        self.assertTrue(any("12 dias" in x.value and "15 dias" in x.value for x in app.warning))
        warning = next(x.value for x in app.warning if "ajuste manual anterior" in x.value)
        self.assertIn("Selecione destinos", warning)
        self.assertFalse(any("ajuste manual anterior" in x.value for x in app.expander[0].warning))
        self.assertNotIn("faixa adicional abaixo", warning)
        self.assertFalse(any(x.key and x.key.startswith("fin04a_range_") for x in app.checkbox))
        app.session_state["test_packages"] = {"colmar": []}
        app.run()
        self.assertFalse(app.exception, [x.message for x in app.exception])
        warning = next(x.value for x in app.warning if "ajuste manual anterior" in x.value)
        self.assertIn("parcela não coberta", warning)
        self.assertTrue(any(x.key and x.key.startswith("fin04a_range_") for x in app.checkbox))
        scope = app.session_state["fin04a_scope"]
        app.checkbox(key="fin04a_range_" + scope).check().run()
        app.number_input(key="fin04a_low_" + scope).set_value(500.).run()
        app.session_state["test_packages"] = {"interlaken": []}
        app.run()
        self.assertFalse(app.exception, [x.message for x in app.exception])
        self.assertNotEqual(app.session_state["fin04a_scope"], scope)
        self.assertFalse(app.checkbox(key="fin04a_range_" + app.session_state["fin04a_scope"]).value)
