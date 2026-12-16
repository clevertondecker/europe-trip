"""UX127 acceptance: official financial parity across the public navigation."""
import re
import unittest
from unittest.mock import patch
from copy import deepcopy
from pathlib import Path
from streamlit.testing.v1 import AppTest
from data_model import load_data, money_brl
from official_budget_model import official_budget_for_plan
from route_budget_model import itinerary_cost_basis, route_budget_projection, grounded_itinerary_projection
from attractions_model import load_attractions

ROOT = Path(__file__).resolve().parents[1]
BRL = re.compile(r"^R\$ -?\d{1,3}(?:\.\d{3})*,\d{2}$")


class BudgetParityAppTests(unittest.TestCase):
    def assert_clean(self, app):
        self.assertFalse(app.exception, [x.message for x in app.exception])

    def assert_cards(self, app, label, amount):
        self.assertTrue(any(label in x.value and amount in x.value
                            for x in app.markdown), (label, amount))

    def assert_overview_budget(self, app, plan, catalog=None):
        expected = grounded_itinerary_projection(load_data(),False,plan,catalog=catalog)
        subtotal = money_brl(expected["partial_total_brl"])
        self.assertEqual(next(x.value for x in app.metric
                              if x.label == "Subtotal das despesas consideradas"), subtotal)
        self.assertFalse(any(x.value in ("Teto oficial", "Margem nominal") for x in app.caption))

    def assert_route_subtotal(self, app, plan, catalog=None):
        expected = grounded_itinerary_projection(load_data(),False,plan,catalog=catalog)
        self.assertEqual(next(x.value for x in app.metric
                              if x.label == "Subtotal das despesas consideradas"),
                         money_brl(expected["partial_total_brl"]))
        self.assertFalse(any("Meta de comparação:" in x.value for x in app.caption))

    def assert_money_tables(self, app):
        for table in app.dataframe:
            frame = table.value
            for column in frame.columns:
                if "(R$)" in str(column):
                    if column == "Casal · câmbio hipotético (R$)":
                        # Only the LOG02B3 documentary fare column has a range
                        # or an explicitly unavailable currency conversion.
                        self.assertIn("Moeda original", frame.columns)
                        self.assertIn("Trecho", frame.columns)
                        for _, row in frame.iterrows():
                            value = row[column]
                            self.assertIsInstance(value, str)
                            if row["Moeda original"] != "EUR":
                                self.assertEqual(value, "Sem câmbio desta moeda")
                            else:
                                parts = value.split(" – ")
                                self.assertIn(len(parts), (1, 2))
                                for part in parts:
                                    self.assertRegex(part, BRL)
                        continue
                    for value in frame[column].dropna():
                        self.assertIsInstance(value, str)
                        self.assertRegex(value, BRL)

    def test_official_simulation_restore_and_navigation(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
        self.assert_clean(app)
        plan = deepcopy(app.session_state["advisor_plan"])
        official = official_budget_for_plan(load_data(), False, plan)
        total, margin = money_brl(official["total"]), money_brl(official["margin"])

        def check_planning():
            self.assert_clean(app)
            self.assert_overview_budget(app, plan)
            self.assertEqual(app.session_state["advisor_plan"], plan)

        app.button(key="ux64_sidebar_nav_1").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Visão geral").run()
        check_planning()
        app.button(key="ux64_sidebar_nav_2").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
        self.assert_clean(app)
        self.assert_route_subtotal(app, plan)
        self.assert_cards(app, "Referência histórica de orçamento", total)
        self.assert_cards(app, "Diferença para a meta histórica", margin)
        self.assert_money_tables(app)
        # FIN05A: the real dashboard CTA navigates to the existing simulator.
        self.assertTrue(any("O que merece nossa atenção?" in x.value for x in app.markdown))
        app.button(key="ux84_go_simulations").click().run()
        self.assert_clean(app)
        self.assertFalse(app.checkbox(key="ux127_custom_simulation").value)
        self.assertTrue(app.slider(key="unified_stay").disabled)
        self.assert_route_subtotal(app, plan)
        # UX145 opens in read-only mode; explicit editing is exercised below.
        self.assert_clean(app)
        self.assert_route_subtotal(app, plan)
        self.assertEqual(app.session_state["ux64_public_task"], "Simulações")
        self.assertEqual(app.session_state["advisor_plan"], plan)
        self.assertTrue(any(x.label == "Referência histórica e conciliação" for x in app.expander))
        self.assertTrue(any(x.label == "Premissas históricas e controles avançados" for x in app.expander))
        self.assertEqual(app.segmented_control(key="unified_scenario").value, plan["budget_scenario"])
        self.assertTrue(app.segmented_control(key="unified_scenario").disabled)
        markdown = [x.value for x in app.markdown]
        primary = next(i for i, v in enumerate(markdown) if "Quanto custará nossa viagem?" in v)
        controls = next(i for i, v in enumerate(markdown) if v == "#### Despesas por etapa")
        historical = next(i for i, v in enumerate(markdown) if "#### Referência histórica do planejamento" == v)
        self.assertLess(primary, controls)
        self.assertLess(controls, historical)
        self.assertEqual(app.slider(key="unified_stay").value, plan["total_days"] - plan["italy_days"])
        self.assert_cards(app, "Referência histórica de orçamento", total)
        self.assert_cards(app, "Diferença para a meta histórica", margin)
        self.assert_cards(app, "Total pela referência histórica", total)
        self.assert_cards(app, "Diferença aritmética para a meta", margin)
        self.assertTrue(any("R$ 0,00 vs. referência da planilha" in x.value for x in app.caption))
        self.assert_money_tables(app)
        ledger=next(t.value for t in app.dataframe if "Origem" in t.value.columns and "Escopo e limitações" in t.value.columns)
        self.assertTrue(any("Itália" in x for x in ledger["Categoria"]))
        self.assertTrue(any("Reserva de emergência" in x for x in ledger["Categoria"]))
        self.assertTrue(any("Composição reconciliada" in x.value for x in app.info))
        # UX125B: only the canonical simulator owns mode and duration.
        self.assertNotIn("ux_mode", {x.key for x in app.segmented_control})
        self.assertNotIn("ux_days", {x.key for x in app.number_input})
        self.assertTrue(app.slider(key="unified_stay").disabled)
        app.checkbox(key="ux127_custom_simulation").check().run()
        self.assertEqual(app.session_state["ux_mode_value"], "Simulação")
        self.assertFalse(app.slider(key="unified_stay").disabled)
        # UX145: the comparison precedes the editor in real tree order;
        # the official projection and saved itinerary must remain intact.
        markdown = [x.value for x in app.markdown]
        editor = markdown.index("#### Despesas por etapa")
        comparison = next(i for i, value in enumerate(markdown)
                          if "Roteiro atual × alternativa" in value)
        self.assertLess(comparison, editor)
        self.assert_route_subtotal(app, plan)
        self.assertEqual(app.session_state["advisor_plan"], plan)
        alternative="60k" if plan["budget_scenario"]=="70k" else "70k"
        app.segmented_control(key="unified_scenario").set_value(alternative).run()
        self.assert_clean(app)
        self.assertTrue(any("referência selecionada R$ "+alternative[:-1]+" mil" in x.value for x in app.caption))
        app.segmented_control(key="unified_scenario").set_value(plan["budget_scenario"]).run()
        self.assert_clean(app)
        self.assertEqual(app.session_state["advisor_plan"],plan)
        city=app.selectbox(key="ux94_simulation_city").value
        stay=app.slider(key="unified_stay").value
        app.checkbox(key="unified_override_rent").check().run()
        self.assert_clean(app)
        app.number_input(key="unified_rent_month_"+city).set_value(1000.).run()
        app.checkbox(key="fin01_months_enabled_"+city+"_"+str(stay)).check().run()
        app.number_input(key="fin01_months_"+city+"_"+str(stay)).set_value(2).run()
        app.slider(key="unified_stay").set_value(75).run()
        self.assert_clean(app)
        # FIN05D: a different window invalidates the local rent hypothesis.
        self.assertFalse(app.checkbox(key="unified_override_rent").value)
        self.assertFalse(any(w.key=="fin01_months_enabled_"+city+"_75" for w in app.checkbox))
        app.checkbox(key="unified_override_rent").check().run()
        self.assert_clean(app)
        app.number_input(key="unified_rent_month_"+city).set_value(1000.).run()
        self.assertFalse(app.checkbox(key="fin01_months_enabled_"+city+"_75").value)
        app.slider(key="unified_stay").set_value(stay).run()
        self.assert_clean(app)
        self.assertFalse(app.checkbox(key="unified_override_rent").value)
        app.checkbox(key="unified_override_rent").check().run()
        app.number_input(key="unified_rent_month_"+city).set_value(1000.).run()
        self.assertFalse(app.checkbox(key="fin01_months_enabled_"+city+"_"+str(stay)).value)
        app.checkbox(key="unified_override_rent").uncheck().run()
        self.assert_clean(app)
        app.number_input(key="unified_flight_extra").set_value(500).run()
        self.assert_clean(app)
        self.assert_cards(app, "Referência histórica de orçamento", total)
        self.assert_cards(app, "Total pela referência histórica", money_brl(official["total"] + 500))
        self.assertTrue(any("+R$ 500,00 vs. referência da planilha" in x.value for x in app.caption))
        self.assertEqual(app.session_state["advisor_plan"], plan)
        app.checkbox(key="ux127_custom_simulation").uncheck().run()
        self.assert_clean(app)
        self.assert_cards(app, "Total pela referência histórica", total)
        self.assertTrue(any("R$ 0,00 vs. referência da planilha" in x.value for x in app.caption))
        app.button(key="ux64_sidebar_nav_1").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Visão geral").run()
        check_planning()

    def test_nondefault_duration_and_detailed_projection(self):
        from trip_plan_model import new_plan
        plan = new_plan()
        plan.update(total_days=65, italy_days=15, packages={"interlaken": []})
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
        app.session_state["advisor_plan"] = deepcopy(plan)
        app.run()
        self.assert_clean(app)
        plan = deepcopy(app.session_state["advisor_plan"])
        app.button(key="ux64_sidebar_nav_2").click().run()
        app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
        self.assert_clean(app)
        self.assert_route_subtotal(app, plan)
        app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
        self.assert_clean(app)
        self.assert_route_subtotal(app, plan)
        self.assertEqual(app.slider(key="unified_stay").value, 50)
        self.assertTrue(app.slider(key="unified_stay").disabled)
        self.assertFalse(app.checkbox(key="ux127_custom_simulation").value)
        app.checkbox(key="ux127_custom_simulation").check().run()
        self.assert_clean(app)
        self.assertFalse(app.slider(key="unified_stay").disabled)
        self.assertEqual(app.slider(key="unified_stay").value, 50)
        app.checkbox(key="ux127_custom_simulation").uncheck().run()
        self.assert_clean(app)
        self.assert_route_subtotal(app, plan)
        self.assertTrue(app.slider(key="unified_stay").disabled)
        self.assertEqual(app.session_state["advisor_plan"], plan)
        details = AppTest.from_string("""
from budget_sections_ui import render_budget_details
from trip_plan_model import new_plan
from data_model import load_data
plan = new_plan()
plan.update(total_days=65, italy_days=15, packages={"interlaken": []})
render_budget_details(load_data(), plan, False)
""", default_timeout=120).run()
        self.assert_clean(details)
        self.assert_route_subtotal(details, plan)
        self.assertTrue(any(x.label == "Composição detalhada das despesas" for x in details.expander))
        self.assertTrue(any(x.label == "Consultar categorias e fontes da referência histórica" for x in details.expander))

    def test_parity_with_known_outing_overage(self):
        # Synthetic ticket fixture, not a research-data change. Choose a real
        # Colmar attraction and give it a controlled published price above the allowance.
        catalog = deepcopy(load_attractions())
        attraction = next(a for a in catalog["attractions"] if a["destination_id"] == "colmar")
        attraction["ticket"] = {**attraction["ticket"], "status": "operator_published",
                                "amount": 10000, "currency": "EUR", "per": "adult"}
        with patch("attractions_model.load_attractions", return_value=catalog):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
            self.assert_clean(app)
            plan = deepcopy(app.session_state["advisor_plan"])
            plan["packages"] = {"colmar": [attraction["id"]]}
            app.session_state["advisor_plan"] = deepcopy(plan)
            official = official_budget_for_plan(load_data(), False, plan, catalog=catalog)
            self.assertGreater(official["known_excursions_overage_brl"], 0)
            total, margin = money_brl(official["total"]), money_brl(official["margin"])
            app.button(key="ux64_sidebar_nav_1").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Visão geral").run()
            self.assert_clean(app)
            self.assert_overview_budget(app, plan, catalog=catalog)
            app.button(key="ux64_sidebar_nav_2").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            self.assert_clean(app)
            self.assert_cards(app, "Referência histórica de orçamento", total)
            self.assert_cards(app, "Diferença para a meta histórica", margin)
            expected_route = grounded_itinerary_projection(load_data(),False,plan,catalog=catalog)
            self.assertEqual(next(x.value for x in app.metric
                                  if x.label == "Subtotal das despesas consideradas"),
                             money_brl(expected_route["partial_total_brl"]))
            self.assertTrue(any("Excedente conhecido de passeios" in table.value.to_string()
                                and money_brl(official["known_excursions_overage_brl"]) in table.value.to_string()
                                for table in app.dataframe))
            scope = app.session_state["fin04a_scope"]
            app.checkbox(key="fin04a_range_" + scope).check().run()
            app.number_input(key="fin04a_low_" + scope).set_value(1000.).run()
            app.number_input(key="fin04a_high_" + scope).set_value(3000.).run()
            def check_range():
                self.assert_clean(app)
                self.assertEqual(app.session_state["fin04a_scope"], scope)
                self.assertTrue(app.checkbox(key="fin04a_range_" + scope).value)
                self.assertEqual(app.number_input(key="fin04a_low_" + scope).value, 1000.)
                self.assertEqual(app.number_input(key="fin04a_high_" + scope).value, 3000.)
                self.assertTrue(any(money_brl(expected_route["partial_total_brl"] + 1000) in x.value
                                    and money_brl(expected_route["partial_total_brl"] + 3000) in x.value
                                    for x in app.markdown))
            check_range()
            app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
            self.assertTrue(app.slider(key="unified_stay").disabled)
            self.assertFalse(app.checkbox(key="ux127_custom_simulation").value)
            check_range()
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            check_range()
            app.button(key="ux64_sidebar_nav_1").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Visão geral").run()
            self.assert_clean(app)
            app.button(key="ux64_sidebar_nav_2").click().run()
            app.segmented_control(key="ux64_public_task").set_value("Visão financeira").run()
            check_range()
            app.segmented_control(key="ux64_public_task").set_value("Simulações").run()
            check_range()
            self.assert_cards(app, "Referência histórica de orçamento", total)
            self.assert_cards(app, "Total pela referência histórica", total)
            self.assert_cards(app, "Diferença aritmética para a meta", margin)
            self.assertEqual(next(x.value for x in app.metric
                                  if x.label == "Subtotal das despesas consideradas"),
                             money_brl(expected_route["partial_total_brl"]))
            self.assertTrue(any("R$ 0,00 vs. referência da planilha" in x.value for x in app.caption))
            app.checkbox(key="ux127_custom_simulation").check().run()
            self.assert_clean(app)
            self.assert_cards(app, "Total pela referência histórica", total)
            self.assertTrue(any("R$ 0,00 vs. referência da planilha" in x.value for x in app.caption))
            self.assertFalse(any("Diferença aritmética para a meta" in x.value for x in app.markdown))
            history = next(x for x in app.expander if x.label == "Ajustes de passeios da referência histórica")
            self.assertIn("budget_use_attraction_cost", {x.key for x in history.get("checkbox")})
            subtotal = next(x.value for x in app.metric if x.label == "Subtotal das despesas consideradas")
            app.checkbox(key="budget_use_attraction_cost").uncheck().run()
            self.assert_clean(app)
            self.assertEqual(next(x.value for x in app.metric if x.label == "Subtotal das despesas consideradas"), subtotal)
            self.assert_cards(app, "Total pela referência histórica", money_brl(official["total"] - official["known_excursions_overage_brl"]))
            app.checkbox(key="budget_use_attraction_cost").check().run()
            self.assert_clean(app)
            self.assert_cards(app, "Total pela referência histórica", total)
            app.checkbox(key="fin01_compare_target").check().run()
            self.assert_clean(app)
            self.assertIsNone(app.number_input(key="fin01_target").value)
            self.assertFalse(any("Meta de comparação:" in x.value for x in app.caption))
            before_target = next(x.value for x in app.metric if x.label == "Subtotal das despesas consideradas")
            app.number_input(key="fin01_target").set_value(120000).run()
            self.assert_clean(app)
            self.assertEqual(next(x.value for x in app.metric if x.label == "Subtotal das despesas consideradas"), before_target)
            self.assertTrue(any("Meta de comparação:" in x.value and "R$ 120.000,00" in x.value for x in app.caption))
            self.assert_cards(app, "Total pela referência histórica", total)
            app.checkbox(key="fin01_fx_override").check().run()
            self.assert_clean(app)
            app.number_input(key="fin01_chf_fx").set_value(8.5).run()
            self.assert_clean(app)
            app.checkbox(key="ux127_custom_simulation").uncheck().run()
            self.assert_clean(app)
            self.assertEqual(app.number_input(key="fin01_chf_fx").value,7.1)
            self.assert_cards(app, "Total pela referência histórica", total)
            self.assertEqual(app.session_state["advisor_plan"], plan)
