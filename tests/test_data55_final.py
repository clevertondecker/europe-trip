import copy
import unittest
from rec06_base_research_model import load_rec06, validate_research, DATA
import json

class Data55FinalTests(unittest.TestCase):
    def test_exact_rows_and_no_promotion(self):
        rows = load_rec06()["by_pair"]
        expected = {
            ("selestat", "oeschinen"): 268,
            ("saverne", "oeschinen"): 382,
            ("riquewihr", "selestat"): 64,
            ("riquewihr", "saverne"): 150,
            ("vianden", "selestat"): 355,
            ("vianden", "saverne"): 276,
            ("haut_koenigsbourg", "saverne"): 278,
            ("selestat", "vianden"): 420,
            ("saverne", "vianden"): 304,
        }
        for key, duration in expected.items():
            self.assertEqual(rows[key]["duration_min"], duration)
            self.assertFalse(rows[key]["valid_for_2027"])
            self.assertFalse(rows[key]["return_verified"])
        raw = json.loads(DATA.read_text(encoding="utf-8"))
        for key in expected:
            altered = copy.deepcopy(raw)
            item = next(r for r in altered["routes"] if (r["base_id"], r["destination_id"]) == key)
            item["duration_min"] += 1
            with self.assertRaises(ValueError):
                validate_research(altered)

    def test_vianden_directions_are_integral_and_not_a_confirmed_round_trip(self):
        rows = load_rec06()["by_pair"]
        for base in ("selestat", "saverne"):
            outbound = rows[base, "vianden"]
            inbound = rows["vianden", base]
            self.assertEqual(outbound["mode"], "multimodal")
            self.assertEqual(inbound["mode"], "multimodal")
            self.assertEqual(outbound["direction_scope"], "base_to_destination")
            self.assertEqual(inbound["direction_scope"], "destination_to_base")
            self.assertGreater(outbound["service_sample"]["arrival_local"],
                               inbound["service_sample"]["departure_local"])
            self.assertFalse(outbound["return_verified"])
            self.assertFalse(inbound["return_verified"])
