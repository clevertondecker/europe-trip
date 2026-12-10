from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
from data52_research_manifest import (load_manifest, validate_manifest, count_status, admitted_pairs)
from rec06_base_research_model import (load_rec06, _validate_source_crosscheck,
    _multimodal_evidence, validate_official_multimodal)
from tools.data52_test_cohort import data51c1_sources, without_data52, data52_sources
from tools.audit_data51a_decision_readiness import run_audit
from tools.audit_data51c1_directed_logistics import bilateral_report, qualified
from tools.audit_data52_finalists import run

class Data52ReviewFixes(TestCase):
    def test_well_formed_wrong_capture_rejected(self):
        rows = load_rec06()["by_pair"]
        for key in (("obernai", "strasbourg"), ("strasbourg", "mulhouse")):
            for index in (0, 1):
                for field, value in (("archive_sha256", "0"*64), ("artifact_id", 1),
                                     ("run_id", 1), ("calendar_service_id", "unreviewed")):
                    row = deepcopy(rows[key])
                    row["source_crosscheck"]["observations"][index]["gtfs_capture"][field] = value
                    with self.subTest(key=key, index=index, field=field), self.assertRaises(ValueError):
                        _validate_source_crosscheck(row)
        for field, value in (("raw_gtfs_sha256", "0"*64), ("artifact_zip_sha256", "0"*64),
                             ("artifact_id", 1), ("run_id", 1)):
            proof = deepcopy(_multimodal_evidence())
            proof["reviewed_return_captures"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_official_multimodal(rows["riquewihr", "mulhouse"], proof)

    def test_ledger_counts_and_deduplication(self):
        manifest = load_manifest()
        self.assertEqual(len(admitted_pairs()), 12)
        self.assertFalse(manifest["complete_attempt_inventory"])
        bad = deepcopy(manifest)
        bad["logistics_attempts"].append(bad["logistics_attempts"][0])
        with self.assertRaises(ValueError):
            validate_manifest(bad)
        status = count_status()
        self.assertTrue(status["housing_screenings"]["limit_exceeded"])
        self.assertTrue(status["coworking_providers"]["limit_exceeded"])
        self.assertIsNone(status["additional_references"]["observed"])

    def test_live_delta_and_other_pairs(self):
        def refs(report):
            return {(r["origin_id"], r["destination_id"]): qualified(r)
                    for b in bilateral_report(report) for c in b["destinations"]
                    for r in (c["outbound"], c["inbound"])}
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data51c1_sources):
            old = run_audit(revision="data51-checkpoint")
        with patch("tools.audit_data51a_decision_readiness.load_economic_sources", side_effect=data52_sources):
            live = run_audit(revision="data52-live")
        old_refs, new_refs = refs(old), refs(live)
        self.assertEqual(old_refs.keys(), new_refs.keys())
        self.assertEqual({k for k in old_refs if old_refs[k] != new_refs[k]}, admitted_pairs())
        self.assertTrue(all(new_refs[k] for k in admitted_pairs()))
        before = {r["base_id"]:r for r in bilateral_report(old)}
        after = {r["base_id"]:r for r in bilateral_report(live)}
        for base, low, high in (("strasbourg",6,12), ("mulhouse",7,13)):
            self.assertEqual((before[base]["inbound_qualified"],after[base]["inbound_qualified"]),(low,high))

    def test_multimodal_consumer_and_render(self):
        from practical_trip_comparison_ui import _render_multimodal_composition
        report = run(revision="data52-review")
        for base in ("strasbourg", "mulhouse"):
            for dest in ("haut_koenigsbourg", "vianden"):
                cell = next(c for c in report["cities"][base]["logistics_details"] if c["destination_id"] == dest)
                detail = cell["inbound"]["details"]["multimodal_composition"]
                self.assertFalse(detail["operation_verified"])
                self.assertGreaterEqual(len(detail["legs"]), 2)
                with patch("practical_trip_comparison_ui.st") as st:
                    seen = set()
                    _render_multimodal_composition(detail, base, seen)
                    self.assertEqual(seen, {l["source_url"] for l in detail["legs"]})
                    captions = " ".join(str(c) for c in st.caption.call_args_list)
                    self.assertIn("conexão não garantida", captions)
                    self.assertIn("margem editorial", captions)
                    self.assertIn("sem confirmação para 2027", captions)
