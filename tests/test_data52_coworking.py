from copy import deepcopy
from unittest import TestCase
from city_research_round2 import load_round2, validate_round2, coworking_alternatives


class Data52CoworkingTest(TestCase):
    def test_alternatives_do_not_promise_booking(self):
        data = load_round2()
        self.assertEqual(len(coworking_alternatives(data, "strasbourg")), 3)
        self.assertTrue(all(r["late_work_compatible"] for r in coworking_alternatives(data, "strasbourg")))
        self.assertFalse(any(r["late_work_compatible"] for r in coworking_alternatives(data, "mulhouse")))
        self.assertEqual(len(coworking_alternatives(data, "selestat")), 1)
        self.assertFalse(coworking_alternatives(data, "selestat")[0]["late_work_compatible"])
        self.assertEqual(coworking_alternatives(data, "selestat")[0]["price_eur"], 140)
        for row in data["coworking_alternatives"]:
            self.assertFalse(row["verified_2027"] or row["two_person_remote_work_verified"])
        bad = deepcopy(data)
        bad["coworking_alternatives"][-1]["late_work_compatible"] = True
        with self.assertRaises(ValueError):
            validate_round2(bad)
        bad = deepcopy(data)
        bad["coworking_alternatives"].append(bad["coworking_alternatives"][0])
        with self.assertRaises(ValueError):
            validate_round2(bad)
