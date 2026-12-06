"""ITA05D: nights and official dates remain separate from editorial suggestions."""
from copy import deepcopy
from datetime import date, timedelta
import unittest

from attractions_model import load_attractions
from italy_honeymoon_model import load_honeymoon, proposal_snapshot, flexible_proposal_snapshot
from itinerary_flow_model import adopt_italy_starter, schedule_italy_day
from italy_timeline_ui import project_italy_timeline
from trip_plan_model import new_plan


class ItalianTimelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_attractions()
        cls.data = load_honeymoon()

    def test_existing_models_and_extended_stay_have_one_row_per_day(self):
        cases = [proposal_snapshot(self.data, style)
                 for style in ("balanced", "economy", "experience")]
        cases.append(flexible_proposal_snapshot(self.data, "balanced", rome_nights=5,
                     coast_nights=8, naples_nights=1, coast_base="maiori"))
        for snapshot in cases:
            with self.subTest(snapshot=snapshot["variant"], days=snapshot["days"]):
                plan = new_plan()
                before = deepcopy((snapshot, plan))
                view = project_italy_timeline(snapshot, plan, self.catalog)
                rows = [d for g in view["groups"] for d in g["days"]] + [view["departure"]]
                self.assertEqual([d["number"] for d in rows], list(range(1,snapshot["days"]+1)))
                self.assertEqual(sum(g["nights"] for g in view["groups"]), snapshot["days"]-1)
                self.assertEqual(sum(d["kind"]=="transfer" for d in rows), len(view["groups"])-1)
                self.assertEqual(rows[0]["kind"], "arrival")
                self.assertEqual(rows[-1]["kind"], "departure")
                self.assertIsNone(rows[-1]["overnight"])
                self.assertFalse(view["adopted"])
                self.assertEqual((snapshot,plan),before)

    def test_manual_move_is_visible_once_in_adopted_timeline(self):
        plan = adopt_italy_starter(new_plan(), self.catalog, "balanced", confirmed=True)
        snap = deepcopy(plan["italy_proposal"])
        start = date.fromisoformat(plan["departure_date"])
        for offset in (7, 9):
            chosen = (start+timedelta(days=offset)).isoformat()
            plan = schedule_italy_day(plan,self.catalog,"italy_ravello",chosen)
            before = deepcopy(plan)
            result = project_italy_timeline(snap,plan,self.catalog)
            self.assertTrue(result["adopted"])
            rows = [d for g in result["groups"] for d in g["days"]]+[result["departure"]]
            hits = [(d["number"],v["exact_dates"]) for d in rows for v in d["official_visits"]
                    if v["id"]=="italy_ravello"]
            self.assertEqual(hits,[(offset+1,[chosen])])
            self.assertNotIn("italy_ravello",{v["id"] for v in result["other_visits"]})
            self.assertEqual(plan,before)
        draft = flexible_proposal_snapshot(self.data,"balanced",rome_nights=5,
                         coast_nights=8,naples_nights=1,coast_base="maiori")
        result = project_italy_timeline(draft,plan,self.catalog)
        self.assertFalse(result["adopted"])
        self.assertEqual([v["exact_dates"] for v in result["other_visits"]
                          if v["id"]=="italy_ravello"],[[chosen]])
        self.assertFalse(any(d["official_visits"] for g in result["groups"] for d in g["days"]))
