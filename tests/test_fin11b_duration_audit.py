"""FIN11B: reproducible diagnostic, before any housing evidence changes.

Use the FIN10B public fixture and canonical ledger. Print only public
observations and synthetic dates, no private state; do not freeze prices.
Run: python -m unittest tests.test_fin11b_duration_audit -v
"""
from copy import deepcopy
from decimal import Decimal
import json
import unittest

from attractions_model import load_attractions
from base_research_expanded_model import load_research
from data26a_housing_evidence_model import project_housing_evidence
from data_model import load_data
from financial_dashboard_model import planning_reserve_summary
from housing_finance_model import (
    housing_finance_options, monthly_reference_terms, planning_housing_groups,
    planning_housing_reference, seasonal_housing_context,
)
from rec06_base_research_model import load_rec06
from rec08_economic_comparison_model import housing_window
from route_budget_model import grounded_itinerary_projection
from stay_financial_projection import _billing_months, researched_stay_estimate
from tests.test_fin08_reserve_replay import fixture
from ux45_outing_contract import apply_outing
from ux48_weekend_groups_model import create_group, empty_groups

D = Decimal
FX = {"eur_fx": 6.3, "chf_fx": 7.1}


def emit(label, record):
    print(label, json.dumps(record, default=str, ensure_ascii=False, sort_keys=True))


def group_record(group):
    return {key: group[key] for key in (
        "platform", "bedrooms", "unit", "utilities_included", "count",
        "billing_months", "central_eur", "min_eur", "max_eur"
    )} | {"ids": [s["id"] for s in group["samples"]]}


class Fin11bDurationAuditTests(unittest.TestCase):
    def test_public_duration_bridge(self):
        catalog = load_attractions()
        data = load_data()
        research = load_research(include_candidates=True)
        evidence = project_housing_evidence(research=research)
        rec06 = load_rec06()
        plan = {**fixture(), "base_city": "colmar", "vacation_days": 20}
        for dest in ("lauterbrunnen", "wengen"):
            ids = [a["id"] for a in catalog["attractions"] if a["destination_id"] == dest][:1]
            plan, _ = apply_outing(plan, catalog, dest, ids, confirmed=True)
        groups = create_group(
            empty_groups(plan), plan, catalog, name="Alpes",
            destinations=["interlaken", "lauterbrunnen", "wengen"],
            start_date="2027-10-09", strategy="temporary_base",
            nights=2, overnight_location_id="interlaken",
        )
        before = deepcopy((plan, groups))
        for vacation in (20, 30):
            previous = None
            for total in (45, 50, 55, 60, 65):
                with self.subTest(vacation=vacation, total=total):
                    candidate = {**plan, "total_days": total, "vacation_days": vacation}
                    w = housing_window(candidate)
                    self.assertEqual(w["nights"], total - 16)
                    report = grounded_itinerary_projection(data, False, candidate, groups=groups, **FX)
                    self.assertTrue(report["available"], report["pending"])
                    stay = researched_stay_estimate(candidate, **FX)
                    reserve = planning_reserve_summary(report, candidate)
                    ledger = {r["key"]: r["amount_brl"] for r in report["rows"]}
                    self.assertEqual(len(ledger), len(report["rows"]))
                    self.assertEqual(sum((v for v in ledger.values() if v is not None), D(0)),
                                     report["partial_total_brl"])
                    self.assertEqual(report["deposit_brl"], reserve["deposit_brl"])
                    if report["rows"] and next(r for r in report["rows"] if r["key"]=="rent").get("decision_origin")=="historical":
                        self.assertTrue(any("não interpretar a diferença" in issue
                                            for issue in reserve["issues"]))
                    emit("FIN11B_LEDGER", {
                        "days": total, "vacation": vacation, "window": w,
                        "food_periods": stay["scope"]["food_periods"],
                        "subtotal": report["partial_total_brl"],
                        "recommendation_before_deposit": reserve["recommended_brl"],
                        "deposit": report["deposit_brl"],
                        "cash_with_known_deposit": reserve.get("cash_with_known_deposit_brl"),
                        "rows": {r["key"]: {"brl": r["amount_brl"], "origin": r.get("decision_origin", r["origin"]),
                                            "coverage": r.get("coverage")} for r in report["rows"]},
                    })
                    if previous is not None:
                        prior_days, prior_ledger, prior_total = previous
                        delta = {k: (ledger.get(k) or D(0)) - (prior_ledger.get(k) or D(0))
                                 for k in sorted(set(ledger) | set(prior_ledger))}
                        self.assertEqual(sum(delta.values(), D(0)), report["partial_total_brl"] - prior_total)
                        emit("FIN11B_DELTA", {"vacation": vacation, "from": prior_days, "to": total,
                             "subtotal_delta": report["partial_total_brl"] - prior_total,
                             "rows": {k: v for k, v in delta.items() if v},
                             "unknown_before": [k for k,v in prior_ledger.items() if v is None],
                             "unknown_after": [k for k,v in ledger.items() if v is None]})
                    previous = total, ledger, report["partial_total_brl"]
                    # Housing depends on the window, not the number of vacation days.
                    if vacation != 20:
                        continue
                    rows = housing_finance_options(w, research, evidence, rec06)
                    # Airbnb contextual candidates never become prices or eligible offers.
                    candidate_rows = [r for r in rows if r["id"] ==
                                      "candidate:colmar:airbnb-969487796081367564"]
                    self.assertEqual(len(candidate_rows), 1)
                    self.assertIsNone(candidate_rows[0]["amount"])
                    self.assertFalse(candidate_rows[0]["applicable"])
                    choices = planning_housing_groups(["colmar"], w, rows, evidence)
                    selected = planning_housing_reference("colmar", w, rows, evidence, **FX)
                    records = evidence["monthly_offers"]["records_by_base"].get("colmar", [])
                    rent = stay["components"]["rent"]
                    emit("FIN11B_HOUSING", {
                        "days": total, "window": w, "exact_billing_months": _billing_months(w),
                        "fallback": stay["historical_fallback"], "rent": rent["amount_brl"],
                        "rent_reason": rent["reason"],
                        "provenance": [p["reference_id"] for p in rent.get("provenance", [])],
                        "housing_fees": stay["components"]["housing_fees"]["amount_brl"],
                        "utilities": stay["components"]["utilities"]["amount_brl"],
                        "monthly_terms": [{"id": x["listing_id"], "terms": monthly_reference_terms(x, w)}
                                          for x in records],
                        "eligible_rows": [{"id": r["id"], "kind": r["kind"], "amount": r["amount"],
                                           "unit": r["unit"], "applicable": r["applicable"]}
                                          for r in rows if r["base_id"] == "colmar"],
                        "groups": [group_record(g) for g in choices],
                        "selected": (None if selected is None else
                                     {"kind": selected["kind"], "id": selected["row"]["id"]}
                                     if selected["kind"] == "seasonal" else
                                     {"kind": selected["kind"], "group": group_record(selected["group"])}),
                        "seasonal": [{"id": r["id"], "rent_eur": r["rent_eur"], "reason": r["reason"]}
                                     for r in seasonal_housing_context(["colmar"], w, **FX)],
                    })
        self.assertEqual((plan, groups), before)
