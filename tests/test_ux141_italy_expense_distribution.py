"""UX141: presentation partitions canonical Italian rows without changing them."""
from copy import deepcopy
from decimal import Decimal
import unittest

from data_model import load_data
from financial_dashboard_model import dashboard_projection
from italy_expense_distribution_ui import italy_distribution, _row_markup, _source_link, _value_label
from route_budget_model import grounded_itinerary_projection, current_itinerary_projection
from tests.test_fin07a_consumer_projection import fixture


def row(key, value, coverage="complete", **extra):
    return {"key": key, "label": key, "amount_brl": Decimal(value) if value is not None else None,
            "origin": "Estimativa automática", "decision_origin": "automatic",
            "coverage": coverage, "evidence_kind": "estimate", **extra}


def view(rows):
    return {"by_key": {"italy": {"rows": rows,
            "amount_brl": sum((r["amount_brl"] for r in rows if r["amount_brl"] is not None),Decimal(0)),
            "missing": any(r.get("coverage") in ("unknown","partial") for r in rows)}}}


class ItalyExpenseDistributionTests(unittest.TestCase):
    def test_real_canonical_reports_reconcile_without_mutation(self):
        data, plan = load_data(), fixture()
        for report in (current_itinerary_projection(data,False,plan),
                       grounded_itinerary_projection(data,False,plan)):
            before=deepcopy(report)
            projection=dashboard_projection(report)
            d=italy_distribution(projection)
            group=projection["by_key"]["italy"]
            self.assertEqual(d["subtotal"],group["amount_brl"])
            self.assertEqual((d["expense_total"] or Decimal(0))+(d["margin"] or Decimal(0)),d["subtotal"])
            self.assertCountEqual([x["row"] for x in d["expenses"]+d["margins"]],group["rows"])
            self.assertEqual(report,before)

    def test_partial_free_not_applicable_unknown_future_and_margin(self):
        rows=[row("italy_lodging","120.37","partial"),
              row("italy_food","40.01"),
              row("italy_attractions","0.00",documented_free=True),
              row("italy_taxes",None,"unknown"),
              row("italy_airport_transfer",None,"not_applicable"),
              row("italy_future","0.01"),row("italy_contingency","32.08")]
        d=italy_distribution(view(rows))
        items={i["key"]:i for i in d["expenses"]}
        self.assertEqual(d["expense_total"],Decimal("160.39"))
        self.assertEqual(d["margin"],Decimal("32.08"))
        self.assertEqual(d["subtotal"],Decimal("192.47"))
        self.assertEqual(d["scale"],Decimal("120.37"))
        self.assertEqual(d["expenses"][0]["key"],"italy_lodging")
        self.assertEqual({i["key"] for i in d["pending"]},{"italy_lodging","italy_taxes"})
        self.assertIn("cobertura parcial",items["italy_lodging"]["status"])
        self.assertEqual(items["italy_attractions"]["status"],"Gratuidade documentada")
        self.assertEqual(_value_label(items["italy_attractions"]),"R$ 0,00")
        self.assertEqual(_value_label(items["italy_taxes"]),"A pesquisar")
        self.assertEqual(_value_label(items["italy_airport_transfer"]),"Não aplicável")
        self.assertIsNone(items["italy_taxes"]["value"])
        self.assertNotIn("width:",_row_markup(items["italy_taxes"],d).split("</summary>")[0].split('class="ux137f-money"')[1])
        self.assertEqual(items["italy_future"]["value"],Decimal("0.01"))

    def test_aggregate_never_splits_or_invents_margin(self):
        for origin in ("manual","adopted","historical"):
            r=row("reference_3","123.45")
            r.update(decision_origin=origin,origin="Hipótese ou referência")
            d=italy_distribution(view([r]))
            self.assertEqual(len(d["expenses"]),1)
            self.assertTrue(d["expenses"][0]["aggregate"])
            self.assertIsNone(d["margin"])
            self.assertEqual(d["subtotal"],Decimal("123.45"))
            self.assertIn("valor agregado",d["expenses"][0]["status"])
            self.assertIn("não há decomposição",_row_markup(d["expenses"][0],d))

    def test_unavailable_and_all_unknown_and_inconsistent(self):
        self.assertIsNone(italy_distribution(None))
        self.assertIsNone(italy_distribution({"by_key":{}}))
        d=italy_distribution(view([row("italy_food",None,"unknown")]))
        self.assertIsNone(d["subtotal"])
        self.assertIsNone(d["expense_total"])
        invalid=view([row("italy_food","1.00")])
        invalid["by_key"]["italy"]["amount_brl"]=Decimal("1.01")
        with self.assertRaises(ValueError):
            italy_distribution(invalid)

    def test_not_applicable_is_distinct_from_unknown_and_documented_zero(self):
        from financial_comparison_ui import _stage_amount
        from italy_expense_distribution_ui import render_italy_distribution
        from unittest.mock import patch
        cases = [
            (row("italy_food",None,"not_applicable"),"Não aplicável",True),
            (row("italy_food",None,"unknown"),"A pesquisar",False),
            (row("italy_food","0.00",documented_free=True),"R$ 0,00",False),
        ]
        for r, label, na in cases:
            with self.subTest(label=label):
                projection=view([r])
                d=italy_distribution(projection)
                self.assertEqual(d["expense_not_applicable"],na)
                self.assertEqual(d["not_applicable"],na)
                self.assertEqual(_stage_amount(projection,("italy",)),label)
                self.assertEqual(d["subtotal"],None if label=="A pesquisar" else Decimal("0.00"))
                with patch("italy_expense_distribution_ui.st") as st:
                    render_italy_distribution(projection,{},custom=False)
                    st.markdown.assert_any_call("**Despesas consideradas antes da margem:** "+label)
                    if na:
                        self.assertFalse(d["pending"])
        mixed=view([row("italy_food",None,"not_applicable"),
                    row("italy_lodging",None,"unknown")])
        self.assertEqual(_stage_amount(mixed,("italy",)),"A pesquisar")
        self.assertFalse(italy_distribution(mixed)["not_applicable"])

    def test_internal_source_and_readable_units(self):
        r=row("italy_lodging","20.00",provenance=[
            {"reference_id":"hotel:offer","quantity":2,"unit":"couple_night",
             "unit_amount":10,"currency":"EUR","amount_brl":20,
             "source_url":"data/italy_housing_references_2027.json"}])
        d=italy_distribution(view([r]))
        html=_row_markup(d["expenses"][0],d)
        self.assertIn("Fonte interna: data/italy_housing_references_2027.json",html)
        self.assertIn("Unidade: noite para o casal",html)
        self.assertIn("hotel:offer",html)
        self.assertNotIn('href="data/',html)
        self.assertEqual(d["subtotal"],Decimal("20.00"))

    def test_provenance_is_escaped_and_explains_not_added(self):
        r=row("italy_lodging","20.00",detail="<script>bad</script>",
              provenance=[{"reference_id":"hotel","quantity":2,"unit":"night",
                           "unit_amount":10,"currency":"EUR","amount_brl":20,
                           "source_url":"https://example.com/hotel"}])
        d=italy_distribution(view([r]))
        html=_row_markup(d["expenses"][0],d)
        self.assertIn("&lt;script&gt;",html)
        self.assertIn("Consultar fonte",html)
        self.assertIn("https://example.com/hotel",html)
        self.assertIn("não são despesas adicionais",html)
        self.assertEqual(d["subtotal"],Decimal("20.00"))
        self.assertEqual(_source_link("javascript:alert(1)"),"")
