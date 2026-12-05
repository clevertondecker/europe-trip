"""DATA37 cross-feed audit is advisory: inventory, not automatic promotion."""
import json
import unittest
from collections import Counter
from pathlib import Path
from rec06_base_research_model import validate_research

AUDITS=Path(__file__).resolve().parents[1]/"docs/audits"

class Data37CrossfeedReviewTest(unittest.TestCase):
    def test_inventory_and_advisory_boundary(self):
        a=json.loads((AUDITS/"data37_crossfeed_review_2026_11.json").read_text())
        rows=a["pairs"]
        counts=Counter(o["feed"] for r in rows for o in r["options"])
        self.assertEqual(len(rows),50)
        self.assertEqual(len({(r["base_id"],r["destination_id"]) for r in rows}),50)
        self.assertEqual(sum(counts.values()),77)
        self.assertEqual(counts["swiss"],26)
        for f in a["source_artifacts"]:
            self.assertEqual(counts[f["feed"]],f["candidate_count"])
            self.assertEqual(len(f["sha256"]),64)
        self.assertEqual(Counter(r["raw_match"] for r in rows),{
            "single_feed":30,"different_options":10,"same_duration_different_signature":5,"exact":5})
        self.assertEqual(sum(r["after_station_review"] in (
            "matching_leg_times_station_alias_reconciled","matching_leg_times_and_labels") for r in rows),9)
        self.assertEqual(sum(r["live_status"]=="already_reconciled" for r in rows),5)
        overlay=validate_research(json.loads((AUDITS/"data37_rec06_snapshot_2026_11.json").read_text()))["by_pair"]
        for r in rows:
            if r["live_status"]=="already_reconciled":
                self.assertEqual(overlay[r["base_id"],r["destination_id"]]["source_crosscheck"]["agreement_kind"],"exact_dated_service")
        for r in a["connection_reviews"]:
            self.assertTrue(any(p["base_id"]==r["base_id"] and p["destination_id"]==r["destination_id"]
                                and p["live_status"]=="not_promoted" for p in rows))
        self.assertEqual(a["summary"]["new_promotions"],0)

    def test_village_followup_never_promotes_partial_or_uncorroborated_options(self):
        a=json.loads((AUDITS/"data37_crossfeed_review_2026_11.json").read_text())
        scope=json.loads((AUDITS/"data37_batch_research_2026_11.json").read_text())
        pending={(r["base_id"],r["destination_id"]) for r in scope["pending"]}
        review=a["village_followup"]
        rows=review["rows"]
        self.assertEqual(len(rows),9)
        self.assertEqual(len({(r["base_id"],r["destination_id"]) for r in rows}),9)
        self.assertEqual(sum(r["status"]=="full_option_second_source_pending" for r in rows),5)
        for r in rows:
            self.assertIn((r["base_id"],r["destination_id"]),pending)
            self.assertFalse(r["promoted"])
            self.assertFalse(r["valid_for_2027"])
            self.assertFalse(r["return_verified"])
            self.assertIsNone(r["service_date"])
            self.assertTrue(r["source_url"].startswith("https://"))
            self.assertTrue(r["additional_sources"])
        shuttle=next(r for r in review["local_evidence"] if r["line"]=="500")
        self.assertEqual(shuttle["service_date"],"2026-12-05")
        self.assertEqual(len(shuttle["departures"]),6)
        from datetime import time
        for dep,arr in zip(shuttle["departures"],shuttle["arrivals"]):
            d,t=time.fromisoformat(dep),time.fromisoformat(arr)
            self.assertEqual(t.hour*60+t.minute-d.hour*60-d.minute,30)
        self.assertEqual(review["new_promotions"],0)

    def test_dated_castle_composites_are_advisory_and_include_waits(self):
        from datetime import time
        a=json.loads((AUDITS/"data37_crossfeed_review_2026_11.json").read_text())
        scope=json.loads((AUDITS/"data37_batch_research_2026_11.json").read_text())
        pending={(r["base_id"],r["destination_id"]) for r in scope["pending"]}
        review=a["castle_dated_followup"]
        self.assertEqual(review["new_promotions"],0)
        self.assertEqual(review["service_date"],"2026-12-05")
        self.assertEqual({r["base_id"]:r["duration_min"] for r in review["rows"]},
                         {"saverne":156,"offenburg":170})
        def minutes(value):
            t=time.fromisoformat(value)
            return t.hour*60+t.minute
        for row in review["rows"]:
            self.assertIn((row["base_id"],row["destination_id"]),pending)
            for flag in ("promoted","return_verified","valid_for_2027"):
                self.assertFalse(row[flag])
            legs=row["legs"]
            self.assertEqual(legs[-1]["destination"],"Haut-Koenigsbourg Château")
            self.assertEqual(legs[-1]["service_id"],"500")
            waits=[minutes(b["departure_local"])-minutes(a["arrival_local"])
                   for a,b in zip(legs,legs[1:])]
            self.assertEqual(waits,row["transfer_wait_min"])
            self.assertTrue(all(w>=20 for w in waits))
            self.assertEqual(sum(minutes(l["arrival_local"])-minutes(l["departure_local"])
                                 for l in legs)+sum(waits),row["duration_min"])
            self.assertTrue(all(l["service_date"]==review["service_date"] for l in legs))
            self.assertTrue(all(l["source_url"].startswith("https://") for l in legs))
        offenburg=next(r for r in review["rows"] if r["base_id"]=="offenburg")
        self.assertIn("not_verified",offenburg["legs"][1]["departure_status"])

    def test_village_dated_followup_preserves_advisory_boundary(self):
        from datetime import time
        audit=json.loads((AUDITS/"data37_crossfeed_review_2026_11.json").read_text())
        scope=json.loads((AUDITS/"data37_batch_research_2026_11.json").read_text())
        pending={(r["base_id"],r["destination_id"]) for r in scope["pending"]}
        review=audit["village_dated_followup"]
        self.assertEqual(review["sample_date"],"2026-12-05")
        self.assertEqual(review["new_promotions"],0)
        self.assertEqual(len(review["rows"]),4)
        self.assertEqual({(r["base_id"],r["destination_id"]):r["duration_min"]
                          for r in review["rows"]},
                         {("dijon","riquewihr"):271,("thionville","vianden"):149,
                          ("mulhouse","vianden"):296,("dijon","vianden"):373})
        def minute(s):
            t=time.fromisoformat(s)
            return t.hour*60+t.minute
        for row in review["rows"]:
            self.assertIn((row["base_id"],row["destination_id"]),pending)
            self.assertTrue(all(not row[k] for k in ("promoted","return_verified","valid_for_2027")))
            legs=row["legs"]
            waits=[minute(b["departure_local"])-minute(a["arrival_local"]) for a,b in zip(legs,legs[1:])]
            self.assertEqual(waits,row["transfer_wait_min"])
            self.assertTrue(all(w>=20 for w in waits))
            self.assertEqual(row["duration_min"],sum(waits)+sum(
                minute(l["arrival_local"])-minute(l["departure_local"]) for l in legs))
            self.assertTrue(all(l["evidence_scope"] and l["source_url"].startswith("https://") for l in legs))
            if row["destination_id"]=="vianden":
                self.assertEqual(legs[-1]["destination"],"Vianden, Aale Moart")
                self.assertIn("alternate_endpoint",row["status"])
            else:
                self.assertEqual(legs[-1]["departure_local"],"14:10")
                self.assertIn("pending",row["status"])

    def test_rail_followup_does_not_promote_stale_or_non_equivalent_evidence(self):
        audit=json.loads((AUDITS/"data37_crossfeed_review_2026_11.json").read_text())
        scope=json.loads((AUDITS/"data37_batch_research_2026_11.json").read_text())
        pending={(r["base_id"],r["destination_id"]) for r in scope["pending"]}
        review=audit["rail_followup"]
        self.assertEqual(review["new_promotions"],0)
        rows=review["rows"]
        keys={(r["base_id"],r["destination_id"]) for r in rows}
        self.assertEqual(len(keys),len(rows))
        self.assertEqual(len(rows),13)
        self.assertTrue(keys <= pending)
        for row in rows:
            self.assertTrue(all(not row[k] for k in ("promoted","return_verified","valid_for_2027")))
            self.assertTrue(row["observations"])
            for obs in row["observations"]:
                self.assertGreater(obs["minutes"],0)
                self.assertTrue(obs["source_url"].startswith("https://"))
                self.assertTrue(obs["scope"])
        historical=[r for r in rows if r["status"]=="historical_agreement_current_table_pending"]
        self.assertEqual(len(historical),2)
        for row in historical:
            self.assertEqual(len({o["minutes"] for o in row["observations"]}),1)
            self.assertTrue(any(o["table_date"] and o["table_date"] < review["checked_at"]
                                for o in row["observations"]))
        self.assertEqual(sum(r["status"]=="peripheral_or_intermediate_endpoint" for r in rows),6)
