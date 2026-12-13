"""UX144: compact presentation never infers missing meal costs."""
from copy import deepcopy
from decimal import Decimal
import unittest
from italy_expense_distribution_ui import food_parts, food_parts_markup, italy_distribution
from tests.test_ux141_italy_expense_distribution import row, view


def entry(key, quantity, daily, total, **extra):
    return {"reference_id":"food:balanced:"+key,"quantity":quantity,
            "unit":"couple_day","currency":"EUR","fx":6,
            "unit_amount":daily,"amount_brl":total,**extra}


def item(entries,total="600",coverage="complete"):
    return italy_distribution(view([row("italy_food",total,coverage,provenance=entries)]))["expenses"][0]


class CompactFoodTests(unittest.TestCase):
    def test_missing_breakfast_not_inferred(self):
        i=item([entry("lunch_per_couple",5,20,600)])
        before=deepcopy(i)
        self.assertEqual(food_parts(i),([("Almoço",5,Decimal("600"))],Decimal("600")))
        markup=food_parts_markup(i)
        self.assertIn("Almoço",markup)
        self.assertNotIn("Café da manhã",markup)
        self.assertNotIn("incluídos",markup)
        self.assertEqual(i,before)

    def test_partial_does_not_invent_residue(self):
        i=item([entry("breakfast_per_couple",1,20,120)],"600","partial")
        markup=food_parts_markup(i)
        self.assertIn("Composição parcial",markup)
        self.assertIn("R$ 120,00",markup)
        self.assertNotIn("R$ 480,00",markup)
        self.assertNotIn("Jantar",markup)

    def test_reject_duplicate_unknown_or_inconsistent_parcels(self):
        lunch=entry("lunch_per_couple",5,20,600)
        for entries in ([lunch,lunch],[entry("unknown",5,20,600)],
                        [entry("lunch_per_couple",5,20,599)],
                        [entry("lunch_per_couple",5,20,600,currency="BRL")]):
            with self.subTest(entries=entries):
                self.assertIsNone(food_parts(item(entries,"1200")))

    def test_manual_and_adopted_are_not_reconstructed(self):
        i=item([entry("lunch_per_couple",5,20,600)])
        for origin in ("manual","adopted","historical"):
            i["row"]["decision_origin"]=origin
            self.assertIsNone(food_parts(i))

    def test_real_ledger_explains_positive_food_parcels(self):
        from data_model import load_data
        from route_budget_model import grounded_itinerary_projection
        from financial_dashboard_model import dashboard_projection
        from tests.test_fin08_reserve_replay import fixture
        report=grounded_itinerary_projection(load_data(),False,fixture(),eur_fx=6.3,chf_fx=7.1)
        before=deepcopy(report)
        i=next(x for x in italy_distribution(dashboard_projection(report))["expenses"] if x["key"]=="italy_food")
        parts,total=food_parts(i)
        self.assertEqual(total,i["value"])
        self.assertGreater(len(parts),0)
        self.assertEqual(report,before)


class SummaryContextTests(unittest.TestCase):
    def test_same_amount_different_base_and_duration_keeps_both_contexts(self):
        from contextlib import nullcontext
        from unittest.mock import patch
        from financial_comparison_ui import render_stage_summaries
        from tests.test_ux142_stage_expense_distribution import group, row as stage_row
        rent=group("housing",[stage_row("rent","12000.00")])
        projected={"by_key":{"housing":rent}}
        saved={"base_id":"colmar","base_days":35}
        alternative={"base_id":"metz","base_days":30}
        with patch("financial_comparison_ui.dashboard_projection",return_value=projected), \
             patch("financial_comparison_ui.render_stage_distribution"), \
             patch("italy_expense_distribution_ui.render_italy_distribution"), \
             patch("financial_comparison_ui.st") as ui:
            render_stage_summaries([nullcontext() for _ in range(3)],saved,alternative,custom=True)
            calls=[call.args[0] for call in ui.markdown.call_args_list]
            self.assertTrue(any(x.startswith("**Roteiro salvo:** R$ 12.000,00") for x in calls))
            self.assertTrue(any(x.startswith("**Nesta alternativa:** R$ 12.000,00") for x in calls))
            captions=[call.args[0] for call in ui.caption.call_args_list]
            self.assertIn("Roteiro salvo · colmar · 35 dias na base",captions)
            self.assertIn("Nesta alternativa · metz · 30 dias na base",captions)
