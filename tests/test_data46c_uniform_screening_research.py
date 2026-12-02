"""DATA46C: source-backed housing increment, not a confirmed quote."""
import unittest
from copy import deepcopy
from rec06_base_research_model import load_rec06
from tools.audit_rec11_evidence import read
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import (housing_window, load_economic_sources,
    project_economics, planning_references)
from housing_finance_model import rec06_monthly_terms

class Data46cUniformResearchTest(unittest.TestCase):
    def test_reviewed_housing_observation(self):
        audit = read("data46c_uniform_screening_research_2026_12.json")
        live = {(r["base_id"], r["source_url"]): r for r in load_rec06()["housing"]}
        expected = {"lille": (1800, 800, 3), "angers": (900, 500, 12), "dijon": (1300, 1250, 6)}
        self.assertEqual({a["record"]["base_id"] for a in audit["housing_admissions"]}, set(expected))
        for item in audit["housing_admissions"]:
            row = item["record"]
            self.assertEqual(live[row["base_id"], row["source_url"]], row)
            self.assertTrue(item["private_entire_unit_advertised"])
            self.assertTrue(item["furnished_advertised"])
            self.assertFalse(item["independent_verification"])
            self.assertFalse(item["workspaces_verified"])
            self.assertFalse(row["availability_2027_confirmed"])
            self.assertFalse(row["internet_verified"])
            self.assertFalse(row["all_fees_verified"])
            self.assertIsNone(row["quote_total_eur"])
            self.assertGreaterEqual(row["advertised_capacity"], 2)
            terms = rec06_monthly_terms(row, housing_window())
            self.assertTrue(terms["applicable"])
            monthly, deposit, maximum = expected[row["base_id"]]
            self.assertEqual(terms["monthly"], monthly)
            self.assertEqual(row["deposit_eur"], deposit)
            self.assertEqual(item["maximum_months"], maximum)
            self.assertEqual(row["advertised_internet"], "included")
            self.assertIsNone(row["internet_speed_mbps"])

    def test_price_reconciliation_is_not_a_duplicate_active_offer(self):
        audit = read("data46c_uniform_screening_research_2026_12.json")
        reconciliation = audit["price_reconciliations"][0]
        old = reconciliation["previous_observation"]
        selected = reconciliation["selected_observation"]
        self.assertEqual(old["status"], "superseded_not_reproduced")
        self.assertEqual(old["record"]["monthly_eur_incl_charges"], 1350)
        self.assertEqual(old["record"]["deposit_eur"], 500)
        self.assertEqual(selected["base_rent_eur"] + selected["monthly_charges_eur"], 1800)
        rows = [r for r in load_rec06()["housing"] if r["source_url"] == reconciliation["source_url"]]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["monthly_eur_incl_charges"], selected["monthly_eur_incl_charges"])
        self.assertEqual(rows[0]["deposit_eur"], selected["deposit_eur"])

    def test_rec08_projection_changes_only_reviewed_housing(self):
        audit = read("data46c_uniform_screening_research_2026_12.json")
        new_rows = {a["record"]["source_url"]: a["record"] for a in audit["housing_admissions"]}
        by_base = {r["base_id"]: r for r in new_rows.values()}
        research = load_research(include_candidates=True)
        live = load_economic_sources(research)
        before = {**live, "rec06": {**live["rec06"], "housing": [
            r for r in live["rec06"]["housing"] if r["source_url"] not in new_rows]}}
        preserved = deepcopy(live)
        ids = read("data39a_documentary_recovery_2026_11.json")["scope"]
        bases = sorted(c["id"] for c in research["cities"])
        changed = set()
        for start in range(0, len(bases), 5):
            batch = bases[start:start+5]
            old = project_economics(batch, ids, research=research, sources=before)
            new = project_economics(batch, ids, research=research, sources=live)
            self.assertEqual(old["basket"], new["basket"])
            self.assertEqual(old["pairs"], new["pairs"])
            for base in batch:
                a, b = old["cities"][base], new["cities"][base]
                if base not in by_base:
                    self.assertEqual(a, b, base)
                    continue
                changed.add(base)
                self.assertEqual({k:v for k,v in a.items() if k != "housing"},
                                 {k:v for k,v in b.items() if k != "housing"})
                reference = by_base[base]
                self.assertFalse(any(x["source_url"] == reference["source_url"]
                                     for x in planning_references(a, old["basket"])))
                matched = [x for x in planning_references(b, new["basket"])
                           if x["source_url"] == reference["source_url"]]
                self.assertEqual(len(matched), 1)
                self.assertEqual(matched[0]["monthly_eur"], reference["monthly_eur_incl_charges"])
                self.assertEqual(matched[0]["basis"], "planning_estimate")
                self.assertFalse(b["housing"]["booking_confirmed"])
                self.assertIsNone(b["housing"]["documented_expense_range_brl"])
                self.assertIsNone(b["housing"]["work_ready_expense_range_brl"])
        self.assertEqual(changed, set(by_base))
        self.assertEqual(live, preserved)
        print("DATA46C_REC08_IMPACT", sorted(changed), "historical leads only; no documented totals")
