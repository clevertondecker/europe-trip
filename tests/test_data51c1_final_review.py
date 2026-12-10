"""DATA51C1: CLI closure and global admission reconciliation."""
import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

from rec06_base_research_model import load_rec06
from tools.audit_data51a_decision_readiness import run_audit, load_economic_sources
from tools.audit_data51c1_directed_logistics import (
    audit, admission_catalog, admission_path, cli_ledger, main, pair, parse_args,
    DEFAULT_LEDGER,
)


# Keep the completed DATA51C1 cohort fixed while DATA52 separately measures
# the later admissions. Do not remove any historical admission.
def data51c1_sources(research):
    sources = deepcopy(load_economic_sources(research))
    for key in (("obernai", "strasbourg"), ("strasbourg", "mulhouse"),
                ("riquewihr", "mulhouse"), ("riquewihr", "strasbourg"),
                ("lauterbrunnen", "mulhouse"), ("lauterbrunnen", "strasbourg"),
                ("amsterdam", "mulhouse"), ("amsterdam", "strasbourg"),
                ("haut_koenigsbourg", "mulhouse"), ("haut_koenigsbourg", "strasbourg"),
                ("vianden", "mulhouse"), ("vianden", "strasbourg")):
        row = sources["rec06"]["by_pair"].get(key)
        if row and row.get("notes", "").startswith("DATA52:"):
            del sources["rec06"]["by_pair"][key]
    return sources


class Data51c1FinalReviewTest(TestCase):
    def test_cli_uses_closed_ledger_and_explicit_override(self):
        official=cli_ledger(parse_args([]))
        self.assertEqual(official["closed_rounds"], [1, 2, 3])
        self.assertEqual(cli_ledger(parse_args(["--without-ledger"])), ())
        with TemporaryDirectory() as directory:
            path=Path(directory)/"ledger.json"
            path.write_text('{"attempts": [], "closed_rounds": []}', encoding="utf-8")
            self.assertEqual(cli_ledger(parse_args(["--ledger", str(path)])),
                             {"attempts": [], "closed_rounds": []})
            with patch("tools.audit_data51c1_directed_logistics.DEFAULT_LEDGER", path.with_name("missing.json")):
                with self.assertRaises(FileNotFoundError):
                    cli_ledger(parse_args([]))
            path.write_text('{"attempts": [], "closed_rounds": [1]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                cli_ledger(parse_args(["--ledger", str(path)]))
        with redirect_stdout(StringIO()) as output:
            main([])
        plan=json.loads(output.getvalue())["next_round"]
        self.assertEqual(plan["stop_reason"], "round_limit")
        self.assertEqual(plan["planned_pairs"], [])
        self.assertEqual(plan["remaining_round_slots"], 0)
        self.assertEqual(plan["attempted_unique_pairs"], 108)

    def test_multimodal_limitation_is_explicit(self):
        path=admission_path(("riquewihr", "colmar"), admission_catalog())
        self.assertIn("bus-first", path["multimodal_limitation"])

    def test_global_admissions_match_manifest_live_records_and_effective_delta(self):
        ledger=cli_ledger(parse_args([]))
        latest={pair(a["origin_id"], a["destination_id"]): a
                for a in ledger["attempts"]}
        admitted={key for key, attempt in latest.items() if attempt["outcome"]=="admitted"}
        self.assertEqual(len(admitted), 55)
        manifests={}
        for path in sorted(DEFAULT_LEDGER.parent.glob("data51c1_round*_admissions_2026_12.json")):
            payload=json.loads(path.read_text(encoding="utf-8"))
            for entry in payload["admissions"]:
                row=entry["record"]
                key=pair(row["base_id"], row["destination_id"])
                self.assertNotIn(key, manifests)
                self.assertIsNone(entry.get("original"))
                manifests[key]=row
        self.assertEqual(set(manifests), admitted)
        live=load_rec06()["by_pair"]
        for key, row in manifests.items():
            raw=(row["base_id"], row["destination_id"])
            self.assertEqual(live[raw], row)
            self.assertIn(row["source_url"], latest[key]["sources"])
            self.assertFalse(row["valid_for_2027"] or row["return_verified"])

        def prior_sources(research):
            sources=data51c1_sources(research)
            for row in manifests.values():
                del sources["rec06"]["by_pair"][row["base_id"], row["destination_id"]]
            return sources

        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data51c1_sources):
            current=run_audit(revision="final", paris_mandatory=True)
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources",
                   side_effect=prior_sources):
            previous=run_audit(revision="without-admissions", paris_mandatory=True)
        before, after=audit(previous), audit(current, ledger)
        def covered(report):
            return {pair(r["base_id"], d["destination_id"]) for r in report["rows"]
                    for d in r["destinations"] if d["bilateral"]}
        self.assertEqual(covered(after)-covered(before), {(b,a) for a,b in admitted})
        self.assertFalse(covered(before)-covered(after))
        self.assertEqual(current["baseline"], previous["baseline"])
        self.assertEqual(len(covered(after)), 127)
        self.assertEqual(len(covered(before)), 72)
