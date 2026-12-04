"""DATA37: exact dated services reconcile only explicitly reviewed historical variations."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from rec06_base_research_model import validate_research, _validate_source_crosscheck, _validate_legacy_reconciliation
from base_recommendation_model import recommend_bases
from base_research_expanded_model import load_research
from recommendation_scope_model import confirm_scope
from trip01_supplemental_discovery import build_exploration_discovery
from ux502_destination_interests_model import empty_interests, set_interest
from ux87_inline_base_comparison_ui import project_inline_comparison

AUDITS = Path(__file__).resolve().parents[1] / "docs/audits"

def projection_context(destination_ids):
    discovery=build_exploration_discovery()
    research=load_research(include_candidates=True)
    wishes=empty_interests()
    for d in destination_ids:
        wishes=set_interest(wishes,d,"interested",discovery)
    scope=confirm_scope(wishes,destination_ids,discovery)
    def calculate(overlay, *, include_selected_duration=True):
        result=recommend_bases(wishes,scope,discovery=discovery,research=research,
                               projection_options={"rec06_overlay":overlay,
                                                   "include_selected_duration":include_selected_duration})
        return {c["base_id"]:c for c in result["candidates"]}
    return calculate, wishes, scope, discovery, research

def totals(candidates):
    return {k:sum(c["qualification"][k]["numerator"] for c in candidates.values())
            for k in ("documented","assessed")}


class Data37ReconciliationTests(unittest.TestCase):
    def test_historical_delta_and_history(self):
        audit=json.loads((AUDITS/"data37_batch_research_2026_11.json").read_text())
        old=validate_research(json.loads((AUDITS/"data36_rec06_snapshot_2026_11.json").read_text()))
        live=validate_research(json.loads((AUDITS/"data37_rec06_snapshot_2026_11.json").read_text()))
        changes={(r["base_id"],r["destination_id"]):r for r in audit["reconciliations"]}
        self.assertEqual(set(live["by_pair"])-set(old["by_pair"]),set(changes)-set(old["by_pair"]))
        self.assertEqual({k:v for k,v in live["by_pair"].items() if k not in changes},
                         {k:v for k,v in old["by_pair"].items() if k not in changes})
        for key in set(changes)&set(old["by_pair"]):
            self.assertEqual(changes[key]["original_record"],old["by_pair"][key])
        self.assertEqual(live["housing"],old["housing"])
        self.assertEqual(live["urban"],old["urban"])
        calculate,wishes,scope,discovery,research=projection_context(audit["scope"])
        before,after=calculate(old),calculate(live)
        self.assertEqual(totals(before),{"documented":247,"assessed":228})
        self.assertEqual(totals(after),{"documented":247,"assessed":236})
        for b,c in after.items():
            for d,cell in c["evidence"].items():
                prior=before[b]["evidence"][d]
                if (b,d) not in changes:
                    self.assertEqual(cell,prior,(b,d))
                    continue
                row=changes[b,d]["record"]
                self.assertEqual(live["by_pair"][b,d],row)
                self.assertIn(d,before[b]["qualification"]["disputed_ids"])
                self.assertIn(d,c["qualification"]["rail_ids"])
                self.assertEqual(cell["display_min"],row["duration_min"])
                if row["kind"] == "official_dated_rail_service":
                    self.assertIsNone(cell["fastest_min"])
                else:
                    self.assertEqual(cell["fastest_min"],row["duration_min"])
                    self.assertEqual(row["source_crosscheck"]["agreement_kind"],"published_minima")
                    self.assertEqual(row["capture_origin"],"live")
                    if row["weekday_sample"] not in ("saturday","sunday"):
                        self.assertIn("dia útil",cell["label"])
                    else:
                        self.assertIn("mínimo publicado no dia da amostra",cell["label"])
                if row.get("legacy_reconciliation"):
                    self.assertEqual(cell["legacy_min"],prior["display_min"])
                    self.assertEqual(cell["historical_reference"]["display_min"],prior["display_min"])
                    self.assertEqual(c["raw_rail_evidence"][d],before[b]["raw_rail_evidence"][d])
                    self.assertTrue(cell["legacy_divergent_sources"])
                    self.assertTrue(cell["legacy_variation_reconciled"])
                else:
                    self.assertEqual(prior["status"],"unreproduced_snapshot")
                    self.assertIsNone(cell["legacy_min"])
                    self.assertFalse(cell.get("legacy_variation_reconciled",False))
                if row["kind"] == "official_dated_rail_service":
                    self.assertIn("não é mínimo geral",cell["label"])
                self.assertFalse(cell["valid_for_2027"])
                self.assertFalse(cell["weekend_return_known"])
        for group in (["offenburg","strasbourg","mulhouse","angers"],["le_mans","rennes"]):
            projection=project_inline_comparison(wishes,scope,group,
                                                 discovery=discovery,research=research,rec06_overlay=live)
            for b,d in changes:
                if b in group:
                    self.assertEqual(projection["cells"][b,d],after[b]["evidence"][d])
        # A changed historic source or value must not silently be overridden.
        altered=deepcopy(live)
        altered["by_pair"]["offenburg","strasbourg"]["legacy_reconciliation"]["historical_min"]=999
        stale=calculate(altered)["offenburg"]
        self.assertIn("strasbourg",stale["qualification"]["disputed_ids"])
        self.assertEqual(stale["evidence"]["strasbourg"]["display_min"],25)
        print("DATA37_RESULT",json.dumps({"denominator":374,**totals(after)}))

    def test_reject_other_service_date_station_and_sample(self):
        row=validate_research(json.loads((AUDITS/"data37_rec06_snapshot_2026_11.json").read_text()))["by_pair"]["offenburg","strasbourg"]
        for updates in ({"service_id":"9530"},{"service_date":"2026-12-12"},
                        {"destination_station":"Krimmeri-Meinau"},{"feed_relation":"unknown"}):
            bad=deepcopy(row)
            bad["source_crosscheck"]["observations"][1].update(updates)
            with self.assertRaises(ValueError):
                _validate_source_crosscheck(bad)
        bad=deepcopy(row)
        bad["service_sample"]["departure_local"]="07:51"
        with self.assertRaises(ValueError):
            _validate_legacy_reconciliation(bad)
