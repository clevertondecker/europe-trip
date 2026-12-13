"""FIN09A: aggregate calendar, no new plan schema or per-day ledger."""
import unittest
from datetime import date,timedelta
from stay_financial_projection import food_period_counts

class FoodPeriodTests(unittest.TestCase):
    def test_calendar_and_setup_in_vacation(self):
        p={"departure_date":"2027-09-08","italy_days":15,"total_days":65,
           "vacation_days":30,"setup_days":4}
        self.assertEqual(food_period_counts(p),{"vacation":15,"remote_weekdays":25,"remote_weekends":10})
        for setup in (1,5):
            self.assertEqual(food_period_counts({**p,"setup_days":setup}),food_period_counts(p))

    def test_shorter_isolated_windows_keep_vacation(self):
        for french_days in (30,35,40,50):
            for shift in range(7):
                start=date(2027,9,8)+timedelta(days=shift)
                p={"departure_date":start.isoformat(),"italy_days":15,"total_days":15+french_days,
                   "vacation_days":30,"setup_days":4}
                counts=food_period_counts(p)
                days=[start+timedelta(days=i) for i in range(30,15+french_days)]
                self.assertEqual(counts["vacation"],15)
                self.assertEqual(counts["remote_weekends"],sum(d.weekday()>=5 for d in days))
                self.assertEqual(sum(counts.values()),french_days)

    def test_vacation_boundary_and_last_consumption_day(self):
        p={"departure_date":"2027-09-08","italy_days":15,"total_days":65,
           "vacation_days":25,"setup_days":4}
        self.assertEqual(food_period_counts(p),{"vacation":10,"remote_weekdays":29,"remote_weekends":11})

    def test_substitution_preserves_recurring_items(self):
        from decimal import Decimal
        from city_market import routine_cost_examples
        from stay_financial_projection import french_grocery_breakdown,french_food_quantities
        routine=routine_cost_examples()
        a=french_grocery_breakdown(routine,30,0)
        b=french_grocery_breakdown(routine,30,30)
        c=french_grocery_breakdown(routine,30,60)
        self.assertEqual(a["recurring_eur"],b["recurring_eur"])
        self.assertEqual(a["household_eur"],c["household_eur"])
        self.assertEqual(b["meal_replaced_eur"],a["meal_full_eur"]/2)
        self.assertEqual(c["meal_remaining_eur"],Decimal(0))
        self.assertGreater(c["recurring_eur"]+c["household_eur"],0)
        with self.assertRaises(ValueError):
            french_grocery_breakdown(routine,30,61)
        p={"departure_date":"2027-09-08","italy_days":15,"total_days":65,
           "vacation_days":25,"setup_days":4}
        _,before=french_food_quantities(p)
        _,after=french_food_quantities({**p,"vacation_days":30})
        self.assertGreater(after["lunch"],before["lunch"])
        self.assertGreater(after["special"],before["special"])

    def test_shorter_windows_value_and_manual_substitution(self):
        from decimal import Decimal
        from stay_financial_projection import _food, food_period_counts
        previous=None
        for days in (30,35,40,50):
            p={"departure_date":"2027-09-08","italy_days":15,"total_days":15+days,
               "vacation_days":30,"setup_days":4,"base_city":"selestat"}
            scope={"days":days,"window":{"checkin":"2027-09-23","checkout":(date(2027,9,23)+timedelta(days=days-1)).isoformat()}}
            grocery,dining=_food(p,scope,6.3)
            self.assertEqual(food_period_counts(p)["vacation"],15)
            total=Decimal(str(grocery["amount_brl"]))+Decimal(str(dining["amount_brl"]))
            if previous is not None:
                self.assertGreater(total,previous)
            previous=total
            full,_=_food(p,scope,6.3,external_meals=0)
            reduced,_=_food(p,scope,6.3,external_meals=Decimal(days)/7*3)
            self.assertGreater(full["amount_brl"],reduced["amount_brl"])
            self.assertGreater(reduced["amount_brl"],0)
            for component in (grocery,dining,full,reduced):
                self.assertEqual(Decimal(str(component["amount_brl"])),
                    sum(Decimal(str(row["amount_brl"])) for row in component["provenance"]))

    def test_missing_partial_evidence_keeps_other_costs(self):
        from copy import deepcopy
        from unittest.mock import patch
        from city_market import routine_cost_examples
        from stay_financial_projection import _food
        routine=routine_cost_examples()
        p={"departure_date":"2027-09-08","italy_days":15,"total_days":45,
           "vacation_days":30,"setup_days":4,"base_city":"selestat"}
        scope={"days":30,"window":{"checkin":"2027-09-23","checkout":"2027-10-22"}}
        a,b=_food(p,scope,6.3)
        partial=deepcopy(routine)
        partial["recurring"]=[r for r in partial["recurring"]
            if r["category"]!="Sobremesa" and r["unit"]!="papel higiênico 12 rolos"]
        with patch("stay_financial_projection.routine_cost_examples",return_value=partial):
            c,d=_food(p,scope,6.3)
        self.assertEqual(c["coverage"],"partial")
        self.assertEqual(d["coverage"],"partial")
        self.assertGreater(c["amount_brl"],0)
        self.assertGreater(d["amount_brl"],0)
        self.assertLess(c["amount_brl"],a["amount_brl"])
        self.assertLess(d["amount_brl"],b["amount_brl"])
        self.assertIn("papel higiênico",c["reason"])
        self.assertIn("dessert",d["reason"])
