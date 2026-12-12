"""DATA62 compositions remain exact documentary samples under DATA61A."""
import copy
import unittest
from rec06_base_research_model import composed_rail_detail
from rec06_data62_gtfs import CHAINS, build_row


class Data62ReviewedGTFS(unittest.TestCase):
    def test_compositions(self):
        expected = {("freiburg","kehl"): (125,45), ("stuttgart","baden_baden"): (105,21)}
        self.assertEqual(set(CHAINS), set(expected))
        for key,(duration,wait) in expected.items():
            row = build_row(key)
            detail = composed_rail_detail(row)
            self.assertEqual(row["duration_min"],duration)
            self.assertEqual(detail["connections"][0]["wait_min"],wait)
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertFalse(row["valid_for_2027"])
            self.assertFalse(row["return_verified"])
            for field,val in (("duration_min",duration+1),("origin_station","wrong"),("valid_for_2027",True)):
                bad = {**row,field:val}
                with self.assertRaises(ValueError):
                    composed_rail_detail(bad)
        self.assertIn("não comprova circulação nessa data",build_row(("freiburg","kehl"))["notes"])

    def test_live_compositions(self):
        from rec06_base_research_model import load_rec06
        from tools.research_opportunities import _blocks
        from rec06_composed_rail import COMPOSED_KIND
        rows = load_rec06()["by_pair"]
        for key in CHAINS:
            self.assertEqual(rows[key],build_row(key))
        self.assertTrue(_blocks([composed_rail_detail(r) for r in rows.values() if r["kind"] == COMPOSED_KIND]))
