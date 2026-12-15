"""FIN11C public integrated audit; no private state or additional pricing rules."""
from copy import deepcopy
from unittest.mock import patch
from decimal import Decimal as D
import json
import unittest

from attractions_model import load_attractions
from data_model import load_data
from financial_dashboard_model import dashboard_projection, planning_reserve_summary
from italy_housing_model import current_duration_rows
from rec08_economic_comparison_model import housing_window
from route_budget_model import grounded_itinerary_projection
from tests.test_fin08_reserve_replay import BASES, DESTS, fixture
from destination_identity import outing_destination_id
from ux45_outing_contract import apply_outing
from ux48_weekend_groups_model import create_group, empty_groups

FX = {"eur_fx": 6.3, "chf_fx": 7.1}
ZERO = D(0)


class Fin11cIntegratedAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data()
        cls.catalog = load_attractions()

    def project(self, plan, groups=None):
        return grounded_itinerary_projection(self.data, False, plan, groups=groups, **FX)

    def alpine_fixture(self):
        plan = {**fixture(), "base_city": "colmar", "vacation_days": 30}
        for dest in ("lauterbrunnen", "wengen"):
            ids = [a["id"] for a in self.catalog["attractions"] if a["destination_id"] == dest][:1]
            plan, _ = apply_outing(plan, self.catalog, dest, ids, confirmed=True)
        groups = create_group(empty_groups(plan), plan, self.catalog, name="Alpes",
            destinations=["interlaken", "lauterbrunnen", "wengen"],
            start_date="2027-10-09", strategy="temporary_base",
            nights=2, overnight_location_id="interlaken")
        return plan, groups

    def bridge(self, plan, report):
        self.assertTrue(report["available"], report.get("pending"))
        before = deepcopy((plan, report))
        rows = {r["key"]: r for r in report["rows"]}
        self.assertEqual(len(rows), len(report["rows"]))
        self.assertEqual(sum((r["amount_brl"] for r in rows.values()
                              if r["amount_brl"] is not None), ZERO), report["partial_total_brl"])
        dash = dashboard_projection(report)
        e = planning_reserve_summary(report, plan)
        self.assertEqual(dash["total_brl"], e["ledger_total_brl"])
        self.assertEqual(sum((g["amount_brl"] for g in dash["groups"]), ZERO),
                         report["partial_total_brl"])
        self.assertEqual(e["expenses_before_margins_brl"] + e["general_reserve_brl"]
                         + e["italy_margin_in_ledger_brl"], e["ledger_total_brl"])
        self.assertEqual(e["likely_brl"], e["expenses_before_margins_brl"]
                         + e["pending_outings_provision_brl"])
        self.assertLessEqual(e["economy_brl"], e["likely_brl"])
        self.assertLessEqual(e["likely_brl"], e["conservative_brl"])
        self.assertEqual(e["recommended_brl"], e["conservative_brl"]
                         + e["general_reserve_brl"] + e["italy_margin_remaining_brl"])
        self.assertEqual(e["cash_with_known_deposit_brl"], None if e["deposit_brl"] is None
                         else e["recommended_brl"] + e["deposit_brl"])
        total = sum((D(str(r["amount_brl"])) for r in report["breakdown"]), ZERO)
        details = list(report["destination_details"].values()) + list(report["group_details"].values())
        self.assertEqual(sum((d["known_brl"] or ZERO for d in details), ZERO), total)
        self.assertEqual(total, report["known_outings_brl"] or ZERO)
        self.assertEqual((plan, report), before)
        return e, rows

    def common_coverage(self, plan, report):
        """Audit only the defined occurrences; unresolved extras stay separate."""
        result = {}
        index = {a['id']: a for a in self.catalog['attractions']}
        base = outing_destination_id(plan['base_city'])
        for dest, selected in report['basket']:
            detail = report['destination_details'][dest]
            rows = detail['breakdown']
            occurrences = {}
            for direction in ('outbound', 'inbound'):
                matches = [r for r in rows if r['kind'] == 'rail_direction' and r.get('direction') == direction]
                self.assertLessEqual(len(matches), 1)
                if base == dest:
                    self.assertFalse(matches)
                    status = 'not_applicable'
                else:
                    status = 'priced' if matches else 'pending'
                occurrences[direction] = {'status': status, 'brl': matches[0]['amount_brl'] if matches else None}
            for aid in selected:
                matches = [r for r in rows if r['kind'] == 'admission' and r.get('attraction_id') == aid]
                self.assertLessEqual(len(matches), 1)
                item = index[aid]
                if matches:
                    row = matches[0]
                    status = 'documented_free' if row.get('documented_free') else 'priced'
                    value = row['amount_brl']
                elif item['ticket']['status'] == 'not_applicable':
                    status, value = 'not_applicable', None
                else:
                    status, value = 'pending', None
                occurrences['ticket:' + aid] = {'status': status, 'brl': value}
            local = [r for r in rows if r['kind'] == 'local_transport']
            self.assertLessEqual(len(local), 1)
            if local:
                self.assertTrue(local[0].get('documented_free'))
                self.assertEqual(local[0]['amount_brl'], 0)
            # A scoped free local service is not proof of complete last-mile coverage.
            result[dest] = {'occurrences': occurrences, 'local_service': local,
                            'activities_unselected': not bool(selected),
                            'conditional': detail['conditional'],
                            'complementary_pending': detail['complementary_pending']}
        return result

    def record(self, cohort, plan, report):
        e, rows = self.bridge(plan, report)
        def detail(d):
            return {"known_brl": d["known_brl"], "pending": d.get("pending", []),
                    "items": [dict(r) for r in d.get("breakdown", [])],
                    "free_visits": d.get("free_visits", ()),
                    "conditional": d.get("conditional", ()),
                    "complementary_pending": d.get("complementary_pending", ()),
                    "scope": d.get("scope") }
        record = {
            "cohort": cohort, "base": plan["base_city"], "days": plan["total_days"],
            "vacation": plan["vacation_days"], "window": housing_window(plan),
            "destinations": sorted(report["destination_ids"]),
            "envelope": {k: e[k] for k in ("ledger_total_brl", "expenses_before_margins_brl",
                "economy_brl", "likely_brl", "conservative_brl", "recommended_brl",
                "deposit_brl", "cash_with_known_deposit_brl", "general_reserve_brl",
                "italy_margin_in_ledger_brl", "italy_margin_remaining_brl",
                "pending_outings_provision_brl", "housing_upside_brl", "italy_upside_brl",
                "outing_hotel_upside_brl", "tax_allocation_risk_brl")},
            "rows": rows,
            "basket": report["basket"],
            "common_coverage": self.common_coverage(plan, report) if cohort == "five_bases_common_basket" else None,
            "unquantified": [k for k,r in rows.items() if r["amount_brl"] is None
                             and r.get("coverage") != "not_applicable"],
            "pending_outings": report["pending"], "other_pending": report.get("other_pending", []),
            "group_details": [detail(d) for d in report["group_details"].values()],
            "destination_details": {k: detail(d) for k,d in report["destination_details"].items()},
            "fx": e["currency_sensitivity"], "issues": e["issues"],
            "cap_headroom_arithmetic_only": {str(cap): {
                "subtotal": D(cap)-report["partial_total_brl"],
                "recommendation": D(cap)-e["recommended_brl"],
                "cash": None if e["cash_with_known_deposit_brl"] is None
                        else D(cap)-e["cash_with_known_deposit_brl"]} for cap in (80000,90000,100000)},
            "complete": e["complete"],
        }
        print("FIN11C_REPLAY", json.dumps(record, default=str, ensure_ascii=False, sort_keys=True))

    def test_duration_consumer(self):
        plan, groups = self.alpine_fixture()
        before = deepcopy((plan, groups))
        for vacation in (20, 30):
            p = {**plan, "vacation_days": vacation}
            durations = current_duration_rows(self.data, False, p, 6.3, 7.1, groups=groups)
            for total in (45,50,55,60,65):
                with self.subTest(vacation=vacation, days=total):
                    candidate = {**p, "total_days": total}
                    row = next(r for r in durations if r["total_days"] == total)
                    self.assertEqual(row["nights"], total - 16)
                    self.assertIsNotNone(row["report"], row["conflicts"])
                    direct = self.project(candidate, groups)
                    self.assertEqual(row["report"]["partial_total_brl"], direct["partial_total_brl"])
                    self.assertEqual(row["report"]["group_details"], direct["group_details"])
                    for key in ("rows", "basket", "pending", "other_pending", "conditional",
                                "destination_details", "breakdown", "deposit_brl"):
                        self.assertEqual(row["report"][key], direct[key], key)
                    self.assertEqual(planning_reserve_summary(row["report"], candidate),
                                     planning_reserve_summary(direct, candidate))
                    self.record("duration_colmar_alpine", candidate, direct)
        self.assertEqual((plan, groups), before)

    def test_common_basket_five_bases(self):
        p = {**fixture(), "vacation_days": 30, "total_days": 65}
        before = deepcopy(p)
        self.assertEqual(set(BASES), {"colmar", "selestat", "metz", "strasbourg", "mulhouse"})
        self.assertEqual(len(BASES), 5)
        selected = None
        for base in BASES:
            with self.subTest(base=base):
                candidate = {**p, "base_city": base}
                report = self.project(candidate)
                if selected is None:
                    selected = report["basket"]
                self.assertEqual(report["basket"], selected)
                self.assertEqual(set(report["destination_ids"]), set(DESTS))
                coverage = self.common_coverage(candidate, report)
                self.assertEqual(set(coverage), set(DESTS))
                for dest, ids in selected:
                    self.assertEqual(set(coverage[dest]["occurrences"]),
                                     {"outbound", "inbound"} | {"ticket:" + aid for aid in ids})
                self.record("five_bases_common_basket", candidate, report)
        self.assertEqual(p, before)

    def test_preliminary_housing_criteria(self):
        from data26a_housing_evidence_model import project_housing_evidence, load_housing_observations, validate_housing_observations
        from stay_financial_projection import _preliminary_housing, researched_stay_estimate
        evidence = project_housing_evidence()
        plan = {**fixture(), "base_city": "colmar", "total_days": 45, "vacation_days": 30}
        window = housing_window(plan)
        self.assertEqual(window["nights"], 29)
        self.assertEqual((window["checkin"], window["checkout"]), ("2027-09-23", "2027-10-22"))
        # FIN15B: same-platform, exact-window partial displays can be
        # compared at scenario FX, without promoting them to full expense.
        mixed_rent, mixed_fees, mixed_utilities, mixed_deposit = _preliminary_housing("selestat", window, evidence, **FX)
        self.assertEqual(D(str(mixed_rent["amount_brl"]))+D(str(mixed_fees["amount_brl"])), D("10271.23"))  # Each monetary provenance row rounds separately.
        self.assertEqual({x["currency"] for x in mixed_rent["provenance"]},{"BRL","EUR"})
        self.assertEqual(mixed_rent["coverage"],"partial")
        self.assertIsNone(mixed_utilities["amount_brl"])
        self.assertIsNone(mixed_deposit)
        eur_only = deepcopy(evidence)
        eur_only["candidates"]["by_base"]["selestat"] = [
            c for c in eur_only["candidates"]["by_base"]["selestat"]
            if c["id"] == "selestat:airbnb-1657968089986699402"]
        rent, fees, utilities, deposit = _preliminary_housing("selestat", window, eur_only, **FX)
        self.assertEqual(D(str(rent["amount_brl"])), D("8956.52"))
        self.assertEqual(D(str(fees["amount_brl"])), D("491.09"))
        self.assertEqual(rent["coverage"], "partial")
        self.assertIsNone(utilities["amount_brl"])
        self.assertIsNone(deposit)
        # Retain the original BRL regression on its own evidence scope.
        evidence = deepcopy(evidence)
        evidence["candidates"]["by_base"]["selestat"] = [
            c for c in evidence["candidates"]["by_base"]["selestat"]
            if c["id"] not in {"selestat:airbnb-1657968089986699402",
                               "selestat:airbnb-1268667569650106372",
                               "selestat:airbnb-12443825"}]
        for base, expected, tax in (("colmar", "9882.35", "519.17"), ("selestat", "9810.26", "316.45"), ("strasbourg", "13072.17", "702.12")):
            with self.subTest(base=base):
                rent, fees, utilities, deposit = _preliminary_housing(base, window, evidence, 6.3, 7.1)
                self.assertEqual(D(str(rent["amount_brl"])), D(expected) - D(tax))
                self.assertEqual(rent["coverage"], "partial")
                self.assertEqual(rent["provenance"][0]["fx"], 1)
                self.assertEqual(D(str(fees["amount_brl"])), D(tax))
                self.assertEqual(fees["coverage"], "partial")
                self.assertEqual(fees["provenance"][0]["unit"], "mandatory_taxes")
                self.assertEqual(D(str(rent["amount_brl"])) + D(str(fees["amount_brl"])), D(expected))
                self.assertIsNone(utilities["amount_brl"])
                self.assertIsNone(deposit)
        for base in ("metz", "mulhouse"):
            self.assertIsNone(_preliminary_housing(base, window, evidence, 6.3, 7.1))
        for total in (50, 55, 60, 65):
            self.assertIsNone(_preliminary_housing("colmar",
                housing_window({**plan, "total_days": total}), evidence, 6.3, 7.1))
        self.assertIsNone(_preliminary_housing("colmar", housing_window(
            {**plan, "departure_date": "2027-09-09"}), evidence, 6.3, 7.1))
        for workspace in ("unknown", "shared_adequate", "separate", "inadequate"):
            modified = deepcopy(evidence)
            obs = next(c for c in modified["candidates"]["by_base"]["colmar"]
                       if c.get("planning_observations"))["planning_observations"][0]
            obs["workspace"] = workspace
            result = _preliminary_housing("colmar", window, modified, 6.3, 7.1)
            self.assertEqual(result is None, workspace == "inadequate")
        modified = deepcopy(evidence)
        obs = next(c for c in modified["candidates"]["by_base"]["colmar"]
                   if c.get("planning_observations"))["planning_observations"][0]
        obs["internet_advertised"] = None
        self.assertIsNotNone(_preliminary_housing("colmar", window, modified, **FX))
        for key in ("private_unit", "separate_bedroom", "private_bathroom", "kitchen", "internet_advertised"):
            modified = deepcopy(evidence)
            obs = next(c for c in modified["candidates"]["by_base"]["colmar"]
                       if c.get("planning_observations"))["planning_observations"][0]
            obs[key] = False
            self.assertIsNone(_preliminary_housing("colmar", window, modified, 6.3, 7.1))
        for field, value in (("amount", 1), ("checkout", "2027-10-23"), ("travelers", 1)):
            invalid = load_housing_observations()
            obs = next(c for c in invalid["candidates"] if c.get("planning_observations"))["planning_observations"][0]
            obs[field] = value
            with self.assertRaises(ValueError):
                validate_housing_observations(invalid)
        stay = researched_stay_estimate(plan, **FX)
        self.assertEqual(D(str(stay["components"]["rent"]["amount_brl"])), D("9363.18"))
        self.assertEqual(D(str(stay["components"]["housing_fees"]["amount_brl"])), D("519.17"))
        self.assertNotIn("rent", stay["historical_fallback"])
        report = self.project(plan)
        envelope, rows = self.bridge(plan, report)
        self.assertEqual(rows["rent"]["amount_brl"], D("9363.18"))
        self.assertEqual(rows["housing_fees"]["amount_brl"], D("519.17"))
        self.assertEqual(rows["covered_fees"]["amount_brl"], D("-519.17"))
        self.assertEqual(envelope["tax_allocation_risk_brl"], D("519.17"))
        self.assertIsNone(envelope["cash_with_known_deposit_brl"])
        self.assertTrue(any("referência parcial de planejamento" in x for x in envelope["issues"]))

    def test_preliminary_comparable_samples_and_billing_boundary(self):
        from data26a_housing_evidence_model import project_housing_evidence
        from stay_financial_projection import _preliminary_housing, _housing
        from housing_finance_model import _row
        evidence = project_housing_evidence()
        p = {**fixture(), "base_city": "colmar", "total_days": 45}
        w = housing_window(p)
        original = next(c for c in evidence["candidates"]["by_base"]["colmar"] if c.get("planning_observations"))
        def sample(ident, total, tax, currency="BRL", checkout=w["checkout"]):
            c = deepcopy(original)
            c["id"] = "colmar:airbnb-" + ident
            c["source_url"] = "https://www.airbnb.com.br/rooms/" + ident
            o = deepcopy(c["planning_observations"][0])
            o.update(amount=total, currency=currency, checkout=checkout,
                     source_url=c["source_url"]+"?adults=2&check_in="+w["checkin"]+"&check_out="+checkout,
                     components={"base":total-tax,"long_discount":0,"platform_discount":0,"tax":tax})
            c["planning_observations"] = [o]
            return c
        def projected(samples, window=w):
            return _preliminary_housing("colmar", window,
                {"candidates":{"by_base":{"colmar":samples}}}, **FX)
        a,b,c = sample("100001",9800,300),sample("100002",10500,500),sample("100003",12000,600)
        for samples in ([a,b,c],[c,a,b,deepcopy(a)]):
            rent,fees,utilities,deposit = projected(samples)
            self.assertEqual(D(str(rent["amount_brl"])), D("10000"))
            self.assertEqual(D(str(fees["amount_brl"])), D("500"))
            self.assertIn("3 imóveis distintos",rent["reason"])
            self.assertIn("9800.00–12000.00",rent["reason"])
            self.assertIsNone(utilities["amount_brl"])
            self.assertIsNone(deposit)
        rent,fees,_,_ = projected([a,b])
        self.assertEqual(D(str(rent["amount_brl"]))+D(str(fees["amount_brl"])),D("10150"))
        self.assertEqual(len(rent["provenance"]),2)
        self.assertTrue(all(x["quantity"]==0.5 for x in rent["provenance"]))
        rent,fees,utilities,deposit=projected([a,sample("100002",1000,50,"EUR")])
        self.assertEqual(D(str(rent["amount_brl"]))+D(str(fees["amount_brl"])),D("8050"))
        self.assertEqual({x["currency"] for x in rent["provenance"]},{"EUR","BRL"})
        self.assertEqual(rent["coverage"],"partial")
        self.assertIsNone(utilities["amount_brl"])
        self.assertIsNone(deposit)
        # Distinct providers are still incompatible without documented
        # equivalence of their commercial/mandatory fee scope.
        other=sample("100003",1000,50,"EUR")
        other["source_url"]="https://www.morningcroissant.fr/appartement/test-100003"
        self.assertIsNone(projected([a,other]))
        conflict=sample("100001",9900,300)
        self.assertIsNone(projected([a,conflict]))
        for currency,rate in (("BRL",D("1")),("EUR",D("6.3")),("CHF",D("7.1"))):
            rent,fees,_,_ = projected([sample("100002",1000,50,currency)])
            self.assertEqual(D(str(rent["amount_brl"])),D(950)*rate)
            self.assertEqual(D(str(fees["amount_brl"])),D(50)*rate)
            self.assertEqual(D(str(rent["provenance"][0]["fx"])),rate)
            self.assertNotIn("faixa observada",rent["reason"])
        w30 = housing_window({**p,"total_days":46})
        self.assertEqual(w30["nights"],30)
        self.assertIsNotNone(projected([sample("100004",10000,500,checkout=w30["checkout"])],w30))
        w34 = housing_window({**p,"total_days":50})
        self.assertIsNone(projected([sample("100004",10000,500,checkout=w34["checkout"])],w34))
        # Exact full-window documented expense has precedence over preliminaries.
        for deposit in (None,0):
            row=_row("structured","synthetic","colmar","Synthetic","EUR",
                     "https://example.org/room","2026-12-13",amount=1000,unit="stay",
                     components={"rent_total":1000,"cleaning_fee":0,"service_fee":0,
                                 "mandatory_taxes":0,"utilities_total":0},
                     deposit=deposit,complete_expense=True,applicable=True,
                     checkin=w["checkin"],checkout=w["checkout"],
                     planning_window=[w["checkin"],w["checkout"]])
            with patch("stay_financial_projection._preliminary_housing", side_effect=AssertionError("stronger evidence lost")):
                rent,fees,utilities,caution = _housing(p,w,**FX,rows=[row],evidence=evidence)
            self.assertEqual(D(str(rent["amount_brl"])),D(6300))
            self.assertEqual(fees["coverage"],"not_applicable")
            self.assertEqual(utilities["coverage"],"not_applicable")
            self.assertEqual(None if caution is None else caution["amount_brl"],deposit)

    def test_preliminary_housing_canonical_replay_and_simulation(self):
        from base_research_expanded_model import load_research
        from data26a_housing_evidence_model import project_housing_evidence
        from rec06_base_research_model import load_rec06
        from housing_finance_model import housing_finance_options, housing_finance_hypothesis
        from data_model import get_scenario
        from unified_budget import resolve_french_budget, scenario_total
        from budget_composition_model import compose_budget, simulation_origins
        from route_budget_model import route_budget_projection, simulation_evidence_inputs
        from stay_financial_projection import researched_stay_estimate
        from financial_quote_handoff import PUBLIC_KINDS, PRIVATE_KINDS

        research = load_research(include_candidates=True)
        evidence = project_housing_evidence(research=research)
        plan = {**fixture(), "total_days": 45, "vacation_days": 30}
        window = housing_window(plan)
        refs = housing_finance_options(window, research, evidence, load_rec06())
        preliminary = [r for r in refs if r["kind"] == "preliminary_monthly"]
        self.assertEqual(len(preliminary), 10)
        self.assertEqual({r["base_id"] for r in preliminary}, {"colmar", "selestat", "strasbourg", "metz", "mulhouse"})
        long_stay = [r for r in preliminary if r["base_id"] in ("metz", "mulhouse")]
        self.assertEqual(len(long_stay), 3)
        self.assertEqual({r["source_url"].split("?")[0].rsplit("/", 1)[-1] for r in long_stay},
                         {"1394881597897993509", "1106402255981840577", "525006636075432558"})
        for r in preliminary:
            self.assertIsNotNone(r["amount"])
            self.assertFalse(r["applicable"])
            self.assertFalse(r["complete_expense"])
            self.assertNotIn(r["kind"], (*PUBLIC_KINDS, *PRIVATE_KINDS))
            with self.assertRaises(ValueError):
                housing_finance_hypothesis(r, window, **FX)

        for base in BASES:
            with self.subTest(base=base):
                p = {**plan, "base_city": base}
                before = deepcopy(p)
                with patch("stay_financial_projection._preliminary_housing", return_value=None):
                    baseline = self.project(p)
                    old_env, old = self.bridge(p, baseline)
                current = self.project(p)
                env, rows = self.bridge(p, current)
                scoped = {"rent", "housing_fees", "utilities", "covered_fees"}
                def values(report):
                    return {r["key"]: r["amount_brl"] for r in report["rows"]}
                self.assertEqual({k:v for k,v in values(baseline).items() if k not in scoped},
                                 {k:v for k,v in values(current).items() if k not in scoped})
                delta = {k:(rows.get(k, {}).get("amount_brl") or ZERO) -
                           (old.get(k, {}).get("amount_brl") or ZERO) for k in sorted(scoped)}
                self.assertEqual(sum(delta.values(), ZERO), current["partial_total_brl"] - baseline["partial_total_brl"])
                used = any(r.get("unit") == "displayed_monthly" for r in rows["rent"].get("provenance", ()))
                if base == "colmar":
                    self.assertTrue(used)
                if base in ("metz", "mulhouse"):
                    self.assertFalse(used)
                if used:
                    self.assertIsNone(env["deposit_brl"])
                    self.assertIsNone(env["cash_with_known_deposit_brl"])
                    self.assertEqual(rows["housing_fees"]["coverage"], "partial")
                print("FIN11C_HOUSING_DELTA", json.dumps({
                    "base": base, "days": 45, "used_preliminary": used,
                    "before_rent": old["rent"], "after_rent": rows["rent"],
                    "delta_rows": delta, "before_subtotal": old_env["ledger_total_brl"],
                    "after_subtotal": env["ledger_total_brl"],
                    "before_recommendation": old_env["recommended_brl"],
                    "after_recommendation": env["recommended_brl"],
                    "deposit": env["deposit_brl"], "cash": env["cash_with_known_deposit_brl"],
                }, default=str, ensure_ascii=False, sort_keys=True))

                scenario = get_scenario(self.data, p["budget_scenario"])
                budget = resolve_french_budget(scenario, False)
                inputs = dict(french_days=30, lodging_nights=window["nights"], outings_weekly=0,
                    outing_couple_eur=0, fx_brl_per_eur=6.3, use_budget_dining=True, compare_historical_cap=False)
                auto = simulation_evidence_inputs(p, inputs, **FX)
                result = scenario_total(scenario, budget, **inputs, **auto)
                origins = simulation_origins(budget, result, fx=6.3, chf_fx=7.1, window=window)
                composition = compose_budget(scenario, budget, result, custom=True, origins=origins,
                    country="França", italy_days=15, window=window)
                simulated = route_budget_projection(p, result, composition=composition, use_researched_outings=True, **FX)
                self.assertEqual(values(current), values(simulated))
                self.assertEqual(planning_reserve_summary(simulated, p), env)
                self.assertEqual(p, before)

        p = {**plan, "base_city": "colmar"}
        for kwargs in ({"manual_components": ("housing",)}, {"active": {"housing": {}}}):
            # An active housing decision is keyed by presence, even when the
            # remaining stay categories are still automatically calculated.
            stay = researched_stay_estimate(p, **FX, **kwargs)
            self.assertFalse({"rent", "housing_fees", "utilities"} & set(stay["components"]))

    def test_fin12a_housing_memory_uses_canonical_rows(self):
        from financial_quote_handoff import housing_snapshot,remember_simulation,simulation_draft
        plan,groups=self.alpine_fixture()
        plan={**plan,"total_days":50}
        report=self.project(plan,groups)
        before=deepcopy(report)
        snapshot=housing_snapshot(report)
        self.assertEqual(snapshot["window"],housing_window(plan))
        self.assertEqual(snapshot["base_id"],"colmar")
        for key,expected in {"rent":"14868.00","fees":"6799.59","utilities":"628.68",
                             "gross_brl":"22296.27","covered":"792.54","net_brl":"21503.73",
                             "deposit_brl":"11970.00"}.items():
            self.assertEqual(snapshot[key],D(expected),key)
        self.assertEqual(snapshot["coverage"]["rent"],"partial")
        self.assertTrue(snapshot["rows"]["rent"]["provenance"])
        state={"rec03a_identity":"fixture","ux_mode_value":"Simulação",
               "fin05c_italy_days":15,"rec04_deposit_colmar":1}
        remember_simulation(state,plan,"colmar",35,True,housing=snapshot)
        self.assertEqual(simulation_draft(state,plan)["housing"],snapshot)
        self.assertEqual(report,before)
        unknown=deepcopy(report)
        next(r for r in unknown["rows"] if r["key"]=="rent")["amount_brl"]=None
        self.assertIsNone(housing_snapshot(unknown))
        self.assertIsNone(housing_snapshot({**report,"available":False}))
        print("FIN12A_A2_HOUSING_REPLAY",{k:str(snapshot[k]) for k in ("rent","fees","utilities",
              "gross_brl","covered","net_brl","deposit_brl")})

    def test_zero_residual_does_not_cover_pending_routes(self):
        plan, groups = self.alpine_fixture()
        report = self.project(plan, groups)
        self.assertTrue(report["pending"])
        known = report["known_outings_brl"]
        self.assertGreater(known, ZERO)
        # Controlled sensitivity: reduce the inherited allowance below real
        # priced outings, without inventing a fare or changing the ledger.
        stress = deepcopy(report)
        stress["inherited_outing_provision_brl"] = known / 2
        before = deepcopy(stress)
        e,_ = self.bridge(plan, stress)
        self.assertEqual(e["pending_outings_provision_brl"], ZERO)
        self.assertEqual(e["outing_provision_kind"],"unpriced_selected")
        self.assertTrue(stress["pending"])
        self.assertTrue(any("Mesmo quando o complemento é zero" in x for x in e["issues"]))
        self.assertFalse(e["complete"])
        self.assertEqual(stress, before)
        print("FIN11C_ZERO_RESIDUAL", json.dumps({"known_outings": known,
             "synthetic_allowance": stress["inherited_outing_provision_brl"],
             "residual": e["pending_outings_provision_brl"], "pending": stress["pending"],
             "complete": e["complete"], "issues": e["issues"]}, default=str, ensure_ascii=False))
