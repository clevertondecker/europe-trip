"""DATA41A live admissions must preserve historical DATA40C and exact projection delta."""
import unittest
from rec06_base_research_model import load_rec06, validate_research
from tools.audit_rec11_evidence import read
from test_data37_reconciliation import projection_context
from composed_admission_assertions import data46a_historical_pairs, rec12a_historical_pairs, data50b1_historical_pairs, data50b1a_historical_pairs, data50b2_arlon_historical_pairs
from test_data39_documentary_recovery import pair_sets
from trip01_supplemental_discovery import build_exploration_discovery

class Data41aAdmissionsTest(unittest.TestCase):
    def test_exact_delta_and_preservation(self):
        audit=read("data41a_candidates_2026_12.json")
        old=validate_research(read("data40c_rec06_snapshot_2026_12.json"))
        live=load_rec06()
        live["by_pair"] = rec12a_historical_pairs(self, data46a_historical_pairs(self, data50b1_historical_pairs(self, data50b1a_historical_pairs(self, live["by_pair"]))))
        live["by_pair"] = data50b2_arlon_historical_pairs(self, live["by_pair"])
        additions={(a["row"]["base_id"],a["row"]["destination_id"]):a for a in audit["admissions"]}
        self.assertEqual(len(additions),len(audit["admissions"]))
        # Freeze this historical round, not all future live admissions.
        # Every original DATA40C and DATA41A row must still be preserved.
        self.assertFalse(set(old["by_pair"]) & set(additions))
        expected_keys=set(old["by_pair"]) | set(additions)
        self.assertTrue(expected_keys <= set(live["by_pair"]))
        self.assertEqual({k:live["by_pair"][k] for k in old["by_pair"]},old["by_pair"])
        # Later housing research is additive and must not rewrite old evidence.
        def housing_by_key(rows):
            return {(r["base_id"], r["source_url"]): r for r in rows}
        historic_housing = housing_by_key(old["housing"])
        live_housing = housing_by_key(live["housing"])
        self.assertEqual({k: live_housing[k] for k in historic_housing}, historic_housing)
        historic_urban = {(r["base_id"], r["source_url"]): r for r in old["urban"]}
        live_urban = {(r["base_id"], r["source_url"]): r for r in live["urban"]}
        self.assertEqual({k: live_urban[k] for k in historic_urban}, historic_urban)
        round_overlay={**live,"housing":old["housing"],"urban":old["urban"],
                       "by_pair":{k:live["by_pair"][k] for k in expected_keys}}
        for key,a in additions.items():
            row=a["row"]
            self.assertEqual(live["by_pair"][key],row)
            if row["kind"] == "official_dated_rail_service":
                self.assertEqual(a["replay"]["status"],"reproduced")
                self.assertEqual(a["replay"]["table_date"],row["service_date"])
                self.assertEqual(a["candidate"]["duration_seconds"],row["duration_min"]*60)
                self.assertEqual(row["source_crosscheck"]["agreement_kind"],"exact_dated_service")
            elif row["kind"] == "official_bus_timetable":
                self.assertEqual(a["review_type"],"official_bus_published_timetable")
                table=a["official_timetable"]
                self.assertEqual(row["mode"],"multimodal")
                self.assertEqual(row["duration_kind"],"service_duration")
                self.assertIsNone(row["service_date"])
                self.assertIsNone(row["service_sample"]["date"])
                self.assertIsNone(row["average_min"])
                self.assertEqual(table["source_url"],row["source_url"])
                self.assertEqual(table["calendar"],"monday_to_friday_working_days")
                self.assertTrue(table["visual_review"])
                for field in ("origin_station","destination_station"):
                    self.assertEqual(table[field],row[field])
                for field in ("departure_local","arrival_local","duration_min","transfers"):
                    self.assertEqual(table[field],row["service_sample"][field])
                self.assertEqual(table["duration_min"],row["duration_min"])
                self.assertEqual(table["transfers"],0)
                self.assertEqual(a["line_support"]["scope"],"line_identity_only")
                self.assertNotIn("source_crosscheck",row)
            else:
                self.assertEqual(row["kind"],"secondary_rail_summary")
                self.assertEqual(a["review_type"],"historical_published_route_minima")
                self.assertEqual(row["duration_kind"],"published_route_minimum")
                self.assertIsNone(row["service_date"])
                secondary, official = a["secondary_observation"], a["official_support"]
                self.assertEqual(secondary["sample"],row["service_sample"])
                self.assertEqual(secondary["source_url"],row["source_url"])
                self.assertNotEqual(secondary["source_url"],official["source_url"])
                self.assertEqual(secondary["published_route_minimum"],row["duration_min"])
                self.assertEqual(official["published_route_minimum"],row["duration_min"])
                self.assertEqual(official["duration_min"],row["duration_min"])
                self.assertEqual(secondary["average_min"],row["average_min"])
                self.assertEqual(secondary["capture"],"historical_page")
                self.assertEqual(official["capture"],"historical_page")
                self.assertNotEqual(secondary["table_date"],official["service_date"])
                self.assertNotIn("source_crosscheck",row)
                self.assertIn("histórica",row["notes"])
            self.assertFalse(row["return_verified"] or row["valid_for_2027"])
        ids=[d["id"] for d in build_exploration_discovery()["destinations"]]
        calculate,*_=projection_context(ids)
        before,after=pair_sets(calculate(old),ids),pair_sets(calculate(round_overlay),ids)
        for metric,target in (("documented","documented"),("assessed","usable")):
            self.assertEqual(after[metric]-before[metric],set(additions))
            self.assertFalse(before[metric]-after[metric])
            self.assertEqual(len(after[metric]),audit["expected"][target])
        print("DATA41A_ADMISSIONS",audit["expected"])
