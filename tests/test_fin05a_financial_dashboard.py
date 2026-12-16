"""FIN05A: presentation-only grouping and real consumer contracts."""
from copy import deepcopy
from decimal import Decimal
import unittest
from unittest.mock import patch

from data_model import load_data, get_scenario, money_brl
from unified_budget import resolve_french_budget, LIVE_MATCH
from financial_dashboard_model import dashboard_projection
from route_budget_model import current_itinerary_projection
from trip_plan_model import new_plan
from streamlit.testing.v1 import AppTest


class FinancialDashboardModelTests(unittest.TestCase):
    def test_real_plans_reconcile_and_preserve_sources(self):
        data = load_data()
        for base in ("strasbourg", "metz", "mulhouse", "colmar", "freiburg"):
            for scenario in ("60k", "70k"):
                with self.subTest(base=base, scenario=scenario):
                    plan = new_plan(base=base)
                    plan.update(total_days=75, italy_days=15, budget_scenario=scenario,
                                packages={"interlaken": []})
                    before = deepcopy((data, plan))
                    report = current_itinerary_projection(data, False, plan)
                    report_before = deepcopy(report)
                    view = dashboard_projection(report)
                    self.assertEqual(view["total_brl"], report["partial_total_brl"])
                    self.assertEqual(sum(g["amount_brl"] for g in view["groups"]), view["total_brl"])
                    self.assertEqual(view["expenses_brl"] + view["reserve_brl"], view["total_brl"])
                    self.assertEqual(view["reserve_brl"], report["reserve_brl"])
                    grouped = [r["key"] for g in view["groups"] for r in g["rows"]]
                    self.assertCountEqual(grouped, [r["key"] for r in report["rows"]])
                    self.assertEqual(view["by_key"]["italy"]["states"], ("Provisão",))
                    self.assertTrue(any("15 dias" in fact and "10 dias" in fact
                                        for _, fact, _ in view["insights"]))
                    self.assertEqual(view["insights"][0][0], "Revisar custos da Itália")
                    self.assertEqual(report, report_before)
                    self.assertEqual((data, plan), before)

    def test_empty_unknown_and_partial_outings(self):
        data = load_data()
        plan = new_plan()
        report = current_itinerary_projection(data, False, plan)
        view = dashboard_projection(report)
        self.assertTrue(view["by_key"]["outings"]["no_selection"])
        self.assertFalse(any(title == "Completar custos dos passeios" for title, _, _ in view["insights"]))
        # Explicitly exercise each state independent of catalogue changes.
        report = deepcopy(report)
        report["destination_ids"] = ("interlaken",)
        report["price_state"] = "unknown"
        view = dashboard_projection(report)
        self.assertTrue(view["by_key"]["outings"]["missing"])
        self.assertFalse(view["proportional"])
        self.assertGreater(view["bar_scale_brl"], 0)
        self.assertEqual(view["by_key"]["outings"]["states"], ("A pesquisar",))
        self.assertTrue(any(title == "Completar custos dos passeios" for title, _, _ in view["insights"]))
        report["price_state"] = "partial"
        view = dashboard_projection(report)
        self.assertFalse(view["by_key"]["outings"]["missing"])
        self.assertEqual(view["by_key"]["outings"]["states"], ("Pesquisado parcialmente",))

    def test_signed_reconciliation_and_mixed_sources(self):
        report = current_itinerary_projection(load_data(), False, new_plan())
        report = deepcopy(report)
        report["rows"].append({"key":"covered_fees", "label":"Dedução de taxas já provisionadas",
                               "amount_brl":Decimal("-100.00"), "origin":"Conciliação explícita"})
        report["partial_total_brl"] -= Decimal("100.00")
        report["deposit_brl"] = Decimal("2000.00")
        next(r for r in report["rows"] if r["key"]=="dining")["origin"] = "Hipótese manual"
        view = dashboard_projection(report)
        self.assertFalse(view["proportional"])
        self.assertGreater(view["bar_scale_brl"], 0)
        self.assertTrue(view["signed_bars"])
        self.assertEqual(view["by_key"]["reconciliation"]["negative_brl"], Decimal("-100.00") + sum((r["amount_brl"] for r in report["rows"] if r["key"] in ("source_gap","split_gap","projection_gap") and r["amount_brl"] < 0), Decimal(0)))
        self.assertIn("Provisão", view["by_key"]["food"]["states"])
        self.assertIn("Hipótese utilizada", view["by_key"]["food"]["states"])
        self.assertTrue(any(r["amount_brl"] == Decimal("-100.00")
                            for r in view["by_key"]["reconciliation"]["rows"]))
        self.assertEqual(sum(g["amount_brl"] for g in view["groups"]), report["partial_total_brl"])
        self.assertEqual(view["expenses_brl"], report["partial_total_brl"] - report["reserve_brl"])

    def test_synchronized_source_and_one_cent_adjustment(self):
        data = load_data()
        snapshot = get_scenario(data, "70k")
        budget = resolve_french_budget(snapshot, False)
        snapshot["components"] = [r for r in snapshot["components"]
                                  if not r["name"].startswith("França (") and r["name"] != "Seguro e taxas"]
        snapshot["components"] += [{"name": LIVE_MATCH[k], "amount": v}
                                   for k, v in budget["amounts"].items()]
        snapshot["components"] += [{"name": "Seguro viagem do casal", "amount": 1200},
                                   {"name": "Taxas e despesas diversas", "amount": 1000}]
        snapshot["effective_eur_brl"] = 6.4
        plan = new_plan(base="strasbourg")
        plan.update(total_days=75, italy_days=15)
        report = current_itinerary_projection(data, True, plan)
        self.assertEqual(report["reference_source"], "Planilha sincronizada")
        view = dashboard_projection(report)
        self.assertEqual(view["total_brl"], report["partial_total_brl"])
        self.assertEqual(sum(g["amount_brl"] for g in view["groups"]), view["total_brl"])
        report = deepcopy(report)
        report["rows"].append({"key":"projection_gap", "label":"Arredondamento da projeção",
                               "amount_brl":Decimal("-0.01"), "origin":"Conciliação da projeção"})
        report["partial_total_brl"] -= Decimal(".01")
        view = dashboard_projection(report)
        self.assertFalse(view["proportional"])
        self.assertGreater(view["bar_scale_brl"], 0)
        self.assertLess(view["by_key"]["reconciliation"]["negative_brl"], 0)

    def test_invalid_and_missing_composition(self):
        report = current_itinerary_projection(load_data(), False, new_plan())
        self.assertIsNone(dashboard_projection({**report, "available":False}))
        self.assertIsNone(dashboard_projection({**report, "rows":None}))
        with self.assertRaisesRegex(ValueError, "não reconciliada"):
            dashboard_projection({**report, "partial_total_brl":report["partial_total_brl"]+Decimal(".01")})


class FinancialDashboardUITests(unittest.TestCase):
    def test_real_summary_and_range(self):
        source = """
import streamlit as st
from data_model import load_data
from trip_plan_model import new_plan
from budget_sections_ui import render_budget_summary
if "test_plan" not in st.session_state:
    plan = new_plan(base="strasbourg")
    plan.update(total_days=75, italy_days=15, packages={"interlaken":[]})
    st.session_state["test_plan"] = plan
render_budget_summary(load_data(), st.session_state["test_plan"], False)
"""
        # Keep private quotes opt-in; no external store in this test.
        with patch("quote_research_ui._store", return_value=None):
            app = AppTest.from_string(source, default_timeout=120).run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            plan = deepcopy(app.session_state["test_plan"])
            from route_budget_model import grounded_itinerary_projection
            expected = grounded_itinerary_projection(load_data(), False, plan)
            self.assertEqual(next(m.value for m in app.metric
                                  if m.label=="Subtotal das despesas consideradas"),
                             money_brl(expected["partial_total_brl"]))
            markup = "\n".join(m.value for m in app.markdown).replace("\u00a0"," ")
            self.assertIn("Para onde vai o dinheiro?", markup)
            self.assertIn("O que merece nossa atenção?", markup)
            self.assertIn("Subtotal sem reserva geral", markup)
            from financial_dashboard_model import planning_reserve_summary
            envelope=planning_reserve_summary(expected,plan)
            self.assertEqual(next(m.value for m in app.metric if m.label=="Quanto reservar (indicativo, sem caução)"), money_brl(envelope["recommended_brl"]))
            self.assertIn("**Caução reembolsável para planejamento:** "+("A pesquisar" if envelope["deposit_brl"] is None else money_brl(envelope["deposit_brl"])),markup)
            self.assertIn("**Caixa com caução conhecida:** "+("A pesquisar" if envelope["cash_with_known_deposit_brl"] is None else money_brl(envelope["cash_with_known_deposit_brl"])),markup)
            self.assertIn(money_brl(expected["partial_total_brl"] - expected["reserve_brl"]), markup)
            self.assertIn("Caução reembolsável", markup)
            self.assertTrue(any("Estimativa parcial" in x.value and "Snapshot" in x.value for x in app.caption))
            self.assertEqual(app.button(key="fin05d_open_quotes").label, "Consultar cotações")
            self.assertFalse(any(b.key=="ux38_load" for b in app.button))
            self.assertIn("59 noites", markup)
            # FIN06B2: the KPI block precedes the single actionable distribution.
            rows = [m.value for m in app.markdown if 'class="fin06b2-expense"' in m.value]
            expected_groups = dashboard_projection(expected)["groups"]
            self.assertEqual(len(rows), len(expected_groups))
            self.assertEqual(len(set(rows)), len(rows))
            self.assertLess(markup.index("Subtotal sem reserva geral"), markup.index('class="fin06b2-expense"'))
            priorities=dashboard_projection(expected)["priorities"]
            self.assertEqual(sum('class="fin06b2-priority"' in m.value for m in app.markdown),
                             max(0,min(3,len(priorities))-1))
            self.assertEqual(markup.count('class="fin06b2-primary-note"'),int(bool(priorities)))
            if priorities:
                self.assertLess(markup.index('class="fin06b2-primary-note"'),markup.index('class="fin06b2-expense"'))
                self.assertIn(priorities[0]["title"],markup)
            self.assertFalse(any(c.value=="Detalhes na composição abaixo" for c in app.caption))
            for key in ("flight","italy","food","housing","outings"):
                self.assertEqual(sum(b.key=="fin06b1_card_"+key for b in app.button),1)
            self.assertTrue(any(x.label=="Todas as prioridades e orientações" for x in app.expander))
            for title in ("Custos e hipóteses","Evidências e condições","Histórico e conciliação"):
                self.assertEqual(sum(m.value=="#### "+title for m in app.markdown),1)
            for label in ("As duas etapas da viagem","Custos dos passeios",
                          "Faixa com hipóteses adicionais dos passeios","Composição detalhada das despesas",
                          "Memória das demais despesas","Custos pendentes e condições",
                          "Conciliação e referências consideradas","Consultar histórico e conciliação"):
                self.assertEqual(sum(e.label==label for e in app.expander),1,label)
            self.assertIn("Cálculo italiano bloqueado",markup)
            self.assertTrue(any("Ainda não há proposta italiana adotada" in w.value
                                and "A margem de segurança de 20% ainda não foi aplicada" in w.value
                                for w in app.warning))
            self.assertEqual(app.button(key="fin06b1_card_italy").label,"Definir roteiro italiano")
            self.assertFalse(expected["italy_historical_fallback"])
            self.assertIsNone(next(r["amount_brl"] for r in expected["rows"] if r["key"]=="italy_lodging"))
            scope = app.session_state["fin04a_scope"]
            self.assertEqual(sum(c.key=="fin04a_range_"+scope for c in app.checkbox),1)
            app.checkbox(key="fin04a_range_"+scope).check().run()
            app.number_input(key="fin04a_low_"+scope).set_value(1000.).run()
            with patch("financial_dashboard_model.planning_reserve_summary", wraps=planning_reserve_summary) as producer:
                app.number_input(key="fin04a_high_"+scope).set_value(2000.).run()
                self.assertEqual(producer.call_count,1)
                final_report=producer.call_args.args[0]
                self.assertIsNotNone(final_report["conditional_range_brl"])
                final_envelope=planning_reserve_summary(final_report,plan)
            self.assertEqual(next(m.value for m in app.metric if m.label=="Quanto reservar (indicativo, sem caução)"),money_brl(final_envelope["recommended_brl"]))
            self.assertTrue(any("Alternativa com faixa FIN04A" in m.value for m in app.markdown))
            self.assertFalse(app.exception, [e.message for e in app.exception])
            ranges = [m.value for m in app.markdown if "Com adicionais hipotéticos:" in m.value]
            self.assertEqual(len(ranges),1)
            self.assertIn(money_brl(expected["partial_total_brl"]+1000), ranges[0])
            app.number_input(key="fin04a_high_"+scope).set_value(500.).run()
            self.assertFalse(any("Com adicionais hipotéticos:" in m.value for m in app.markdown))
            self.assertFalse(any("Alternativa com faixa FIN04A" in m.value for m in app.markdown))
            self.assertEqual(next(m.value for m in app.metric if m.label=="Quanto reservar (indicativo, sem caução)"),money_brl(envelope["recommended_brl"]))
            self.assertEqual(app.session_state["test_plan"], plan)
            app.button(key="ux84_go_simulations").click().run()
            self.assertFalse(app.exception, [e.message for e in app.exception])
            self.assertEqual((app.session_state["ux_area"],app.session_state["ux_section"]),
                             ("Orçamento","Simulações"))
            self.assertEqual(app.session_state["test_plan"], plan)

    def test_signed_distribution_and_unavailable_summary(self):
        source = """
import streamlit as st
from decimal import Decimal
from data_model import load_data
from trip_plan_model import new_plan
from route_budget_model import current_itinerary_projection
from financial_dashboard_model import dashboard_projection
from financial_dashboard_ui import render_financial_dashboard
plan = new_plan()
report = current_itinerary_projection(load_data(), False, plan)
report["rows"].append({"key":"covered_fees", "label":"Dedução",
                       "amount_brl":Decimal("-100.00"), "origin":"Conciliação explícita"})
report["partial_total_brl"] -= Decimal("100.00")
render_financial_dashboard(report, plan, dashboard_projection(report))
"""
        app = AppTest.from_string(source, default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        markup = "\n".join(m.value for m in app.markdown).replace("\u00a0"," ")
        self.assertIn("aria-label=\"Distribuição financeira\"", markup)
        self.assertIn("width:", markup)
        self.assertIn(money_brl(-100), markup)
        self.assertIn("Inclui deduções/ajustes", markup)
        rows = [m.value for m in app.markdown if 'class="fin06b2-expense"' in m.value]
        self.assertTrue(any(money_brl(-100) in row for row in rows))
        # Signed charts must not show a misleading proportion of the subtotal.
        self.assertFalse(any('font-weight:400">· ' in row for row in rows))
        self.assertTrue(any("não receitas" in x.value for x in app.caption))
        with patch("route_budget_ui.route_budget_projection", side_effect=ValueError("teste de composição")), \
             patch("quote_research_ui._store", return_value=None):
            unavailable = AppTest.from_string("""
from budget_sections_ui import render_budget_summary
from trip_plan_model import new_plan
from data_model import load_data
render_budget_summary(load_data(), new_plan(), False)
""", default_timeout=120).run()
        self.assertFalse(unavailable.exception, [e.message for e in unavailable.exception])
        self.assertFalse(any(m.label == "Subtotal das despesas consideradas" for m in unavailable.metric))
        self.assertTrue(any("Estimativa do roteiro indisponível" in x.value for x in unavailable.warning))
        self.assertTrue(any(x.label == "Consultar histórico e conciliação" for x in unavailable.expander))
        self.assertEqual(sum(b.key == "ux84_go_simulations" for b in unavailable.button), 1)


if __name__ == "__main__":
    unittest.main()
