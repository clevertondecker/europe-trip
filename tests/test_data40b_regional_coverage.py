"""DATA40B: new dated references outside the priority basket."""
import json
import unittest
from copy import deepcopy

from rec06_base_research_model import load_rec06
from tools.audit_rec11_evidence import read, frozen_overlay
from test_data37_reconciliation import projection_context, totals
from test_data39_documentary_recovery import pair_sets
from test_rec11d_pilots import KEYS as REC11D_KEYS
from trip01_supplemental_discovery import build_exploration_discovery


class Data40bTest(unittest.TestCase):
    def test_catalog_delta(self):
        audit = read("data40b_regional_research_2026_11.json")
        ids = [r["id"] for r in build_exploration_discovery()["destinations"]]
        calculate, *_ = projection_context(ids)
        live = load_rec06()
        old = frozen_overlay()
        rec11e = read("rec11e_blocked_recovery_2026_11.json")
        historical_changes = set(REC11D_KEYS) | {
            (r["base_id"], r["destination_id"]) for r in rec11e["decisions"]
            if r["status"].startswith("promoted_")}
        old["by_pair"].update({k: live["by_pair"][k] for k in historical_changes})
        new = deepcopy(old)
        additions = {(r["base_id"], r["destination_id"]): r for r in audit["additions"]}
        self.assertEqual(set(additions), {("colmar", "selestat"), ("colmar", "stuttgart")})
        self.assertFalse(set(additions) & set(old["by_pair"]))
        for k, item in additions.items():
            row = live["by_pair"][k]
            new["by_pair"][k] = row
            for field in ("source_url", "duration_min", "average_min", "service_date"):
                self.assertEqual(row[field], item[field])
            self.assertEqual(row["kind"], "official_dated_rail")
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            self.assertEqual(row["service_sample"]["transfers"], len(item["legs"])-1)
            self.assertEqual(row["service_sample"]["departure_local"], item["legs"][0][2])
            self.assertEqual(row["service_sample"]["arrival_local"], item["legs"][-1][4])
        before, after = calculate(old), calculate(new)
        self.assertEqual(len(ids)*len(before), 2006)
        self.assertEqual(totals(before), {"documented":779,"assessed":748})
        self.assertEqual(totals(after), {"documented":781,"assessed":750})
        a,b = pair_sets(before,ids),pair_sets(after,ids)
        for metric in ("documented","assessed"):
            self.assertEqual(b[metric]-a[metric],set(additions))
            self.assertFalse(a[metric]-b[metric])
        for base,city in after.items():
            for d,cell in city["evidence"].items():
                if (base,d) not in additions:
                    self.assertEqual(cell,before[base]["evidence"][d])
                else:
                    self.assertEqual(cell["display_min"],additions[base,d]["duration_min"])
                    self.assertIn(d,city["qualification"]["rail_ids"])
        self.assertEqual(before["colmar"]["qualification"]["assessed"]["numerator"],31)
        self.assertEqual(after["colmar"]["qualification"]["assessed"]["numerator"],33)
        print("DATA40B_IMPACT",json.dumps({"before":totals(before),"after":totals(after),
            "pairs":sorted(additions),"colmar":[31,33]}))
