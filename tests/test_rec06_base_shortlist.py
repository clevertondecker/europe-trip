import unittest
from copy import deepcopy
from base_recommendation_model import research_shortlists
from rec06_base_research_model import load_rec06
from ux97_comparison_visual_ui import _cell_html

class Rec06Tests(unittest.TestCase):
    def test_data_separates_rail_and_other_modes(self):
        data = load_rec06()
        self.assertEqual(len(data["by_pair"]), 15)
        self.assertEqual(sum(x["mode"] == "rail" for x in data["by_pair"].values()), 5)
        self.assertEqual(len(data["housing"]), 4)
        self.assertEqual(len(data["urban"]), 3)
        self.assertTrue(all(not x["valid_for_2027"] and not x["return_verified"] for x in data["by_pair"].values()))
        self.assertTrue(all(x["quote_total_eur"] is None for x in data["housing"]))
        data["by_pair"].clear()
        self.assertEqual(len(load_rec06()["by_pair"]), 15)

    def test_shortlist_keeps_official_candidates_separate_and_does_not_count_local(self):
        def candidate(base, timed, local, must_missing, multi=()):
            cells = {d: {"category": "historical"} for d in timed}
            cells.update({d: {"category": "local"} for d in local})
            cells.update({d: {"category": "no_time", "rec06_reference": {"mode": "multimodal"}} for d in multi})
            return {"base_id": base, "known_destination_ids": timed, "historical_count": len(timed),
                    "must_visit": {"missing": must_missing}, "evidence": cells}
        rows = [candidate("a", ["x","y"], [], ["z"]),
                candidate("b", ["x"], [], ["z"], ["z"]),
                candidate("c", ["x"], ["y"], ["z"]),
                candidate("d", [], ["x"], ["z"])]
        result = {"candidates": rows}
        before = deepcopy(result)
        self.assertEqual(research_shortlists(result, {"a","b"}),
                         {"official":["b","a"],"exploratory":["c"]})
        self.assertEqual(result, before)

    def test_multimodal_does_not_appear_as_rail_time(self):
        ref = load_rec06()["by_pair"][("colmar","riquewihr")]
        html = _cell_html({"category":"no_time", "display_min":None, "rec06_reference":ref})
        self.assertIn("Não comparável",html)
        self.assertIn("Conexão integral publicada",html)
        self.assertNotIn("ux97-cell-time",html)
