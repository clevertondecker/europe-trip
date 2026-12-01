"""DATA41A: exact live delta, frozen DATA40C baseline and admission provenance."""
import unittest
from datetime import time
from tools.audit_rec11_evidence import read
from rec06_base_research_model import load_rec06, validate_research
from test_data37_reconciliation import projection_context
from test_data39_documentary_recovery import pair_sets
from trip01_supplemental_discovery import build_exploration_discovery

class Data41aAdmissionsTest(unittest.TestCase):
    def test_exact_live_delta(self):
        audit = read("data41a_candidates_2026_12.json")
        baseline = validate_research(read("data40c_rec06_snapshot_2026_12.json"))
        live = load_rec06()
        additions = {(a["row"]["base_id"],a["row"]["destination_id"]):a for a in audit["admissions"]}
        self.assertEqual(len(additions),len(audit["admissions"]))
        self.assertEqual(set(live["by_pair"])-set(baseline["by_pair"]),set(additions))
        self.assertEqual({k:v for k,v in live["by_pair"].items() if k not in additions},baseline["by_pair"])
        for field in ("housing","urban"):
            self.assertEqual(live[field],baseline[field])
        ids = [d["id"] for d in build_exploration_discovery()["destinations"]]
        calculate, *_ = projection_context(ids)
        before,after = calculate(baseline),calculate(live)
        a,b = pair_sets(before,ids),pair_sets(after,ids)
        for metric in ("documented","assessed"):
            self.assertEqual(b[metric]-a[metric],set(additions))
            self.assertFalse(a[metric]-b[metric])
            self.assertEqual(len(b[metric]),audit["expected"][metric])
        for key,entry in additions.items():
            row,review = entry["row"],entry["source_review"]
            self.assertEqual(live["by_pair"][key],row)
            self.assertEqual(row["kind"],"official_bus_timetable")
            self.assertEqual(row["mode"],"multimodal")
            self.assertEqual(row["source_url"],review["source_url"])
            self.assertFalse(review["independent_clock_confirmation"])
            self.assertIsNone(row["service_date"])
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
            sample=row["service_sample"]
            self.assertEqual(sample["transfers"],0)
            start,end = (time.fromisoformat(sample[k]) for k in ("departure_local","arrival_local"))
            self.assertEqual((end.hour-start.hour)*60+end.minute-start.minute,row["duration_min"])
            city=after[key[0]]
            self.assertEqual(city["qualification"]["integral_other_minutes"][key[1]],row["duration_min"])
            self.assertNotIn(key[1],city["qualification"]["rail_ids"])
        print("DATA41A_IMPACT", {k:(len(a[k]),len(b[k])) for k in ("documented","assessed")})
