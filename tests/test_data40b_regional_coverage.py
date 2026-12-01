"""DATA40B: new dated references outside the priority basket."""
import json
import unittest
from copy import deepcopy
from datetime import time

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
        self.assertEqual(set(additions), {("colmar", "selestat"), ("colmar", "stuttgart"),
            ("colmar", "dijon"), ("colmar", "annecy"), ("saverne", "selestat"),
            ("selestat", "saverne"), ("selestat", "saint_louis"),
            ("freiburg", "karlsruhe"), ("freiburg", "baden_baden"),
            ("offenburg", "kehl"), ("selestat", "besancon"),
            ("colmar", "beaune"), ("saverne", "dijon")})
        self.assertFalse(set(additions) & set(old["by_pair"]))
        self.assertEqual(len(additions),len(audit["additions"]))
        before = calculate(old)
        baseline = pair_sets(before,ids)
        self.assertFalse(set(additions) & baseline["documented"], "Addition already documented in canonical projection")
        self.assertFalse(set(additions) & baseline["assessed"], "Addition already usable in canonical projection")
        for item in audit["excluded_already_covered"]:
            key = item["base_id"], item["destination_id"]
            self.assertIn(key,baseline["assessed"])
            self.assertNotIn(key,additions)
            self.assertNotIn(key,live["by_pair"])
        for k, item in additions.items():
            row = live["by_pair"][k]
            new["by_pair"][k] = row
            for field in ("source_url", "duration_min", "average_min", "service_date"):
                self.assertEqual(row[field], item[field])
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            if item.get("kind") == "secondary_rail_summary":
                self.assertEqual(row["kind"], item["kind"])
                self.assertEqual(row["duration_kind"], "published_route_minimum")
                self.assertIsNone(row["service_date"])
                self.assertEqual(row["service_sample"], item["service_sample"])
                self.assertEqual(row["origin_station"], item["origin_station"])
                self.assertEqual(row["destination_station"], item["destination_station"])
                support = item["official_support"]
                self.assertNotEqual(support["source_url"], row["source_url"])
                if "published_route_minimum" in support:
                    self.assertEqual(support["published_route_minimum"], row["duration_min"])
                else:
                    self.assertEqual(support["duration_min"], row["duration_min"])
                    self.assertIsNone(row["service_sample"]["date"])
                    self.assertLessEqual(support["valid_from"], row["checked_at"])
                    self.assertLessEqual(row["checked_at"], support["valid_to"])
                    self.assertTrue(support["service_id"] and support["pdf_page"])
                for sample in (row["service_sample"], support):
                    dep = time.fromisoformat(sample["departure_local"])
                    arr = time.fromisoformat(sample["arrival_local"])
                    self.assertEqual((arr.hour*60+arr.minute)-(dep.hour*60+dep.minute), row["duration_min"])
                    self.assertEqual(sample["transfers"], 0)
                continue
            self.assertEqual(row["kind"], "official_dated_rail")
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            self.assertEqual(row["service_sample"]["transfers"], len(item["legs"])-1)
            self.assertEqual(row["service_sample"]["departure_local"], item["legs"][0][2])
            self.assertEqual(row["service_sample"]["arrival_local"], item["legs"][-1][4])
            self.assertEqual(row["origin_station"], item["legs"][0][1])
            self.assertEqual(row["destination_station"], item["legs"][-1][3])
            def minutes(clock):
                value = time.fromisoformat(clock)
                return value.hour*60+value.minute
            legs = item["legs"]
            self.assertTrue(all(leg[0] and minutes(leg[4]) > minutes(leg[2]) for leg in legs))
            self.assertEqual(minutes(legs[-1][4])-minutes(legs[0][2]), row["duration_min"])
            self.assertTrue(all(a[3]==b[1] for a,b in zip(legs,legs[1:])))
            self.assertEqual([minutes(b[2])-minutes(a[4]) for a,b in zip(legs,legs[1:])],item["transfer_wait_min"])
            self.assertTrue(all(wait>0 for wait in item["transfer_wait_min"]))
        after = calculate(new)
        self.assertEqual(len(ids)*len(before), 2006)
        self.assertEqual(totals(before), {"documented":779,"assessed":748})
        self.assertEqual(totals(after), {"documented":792,"assessed":761})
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
        self.assertEqual(after["colmar"]["qualification"]["assessed"]["numerator"],36)
        self.assertEqual(after["saverne"]["qualification"]["assessed"]["numerator"],19)
        self.assertEqual(after["selestat"]["qualification"]["assessed"]["numerator"],22)
        self.assertEqual(after["freiburg"]["qualification"]["assessed"]["numerator"],25)
        self.assertEqual(after["offenburg"]["qualification"]["assessed"]["numerator"],27)
        self.assertEqual(after["kehl"]["qualification"]["assessed"]["numerator"],23)
        print("DATA40B_IMPACT",json.dumps({"before":totals(before),"after":totals(after),
            "pairs":sorted(additions),"colmar":[31,36],"saverne":[17,19],"selestat":[19,22],"freiburg":[23,25],"offenburg":[26,27],"kehl":[23,23]}))
