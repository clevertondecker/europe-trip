"""Regional pilot: preserve historical catalog and unknown evidence semantics."""
import unittest

from attractions_model import load_attractions
from catalog_plan_validation import allowed_attractions
from trip01_supplemental_discovery import build_exploration_discovery
from ux62_supplemental_outings import supplemental_attractions, supplemental_choices
from ux502_destination_interests_model import empty_interests, set_interest, validate_interests, export_interests, import_interests, remove_interest
from ux501_destination_discovery_model import build_destination_discovery

PILOT = {
    "eguisheim": {"eguisheim_medieval_circuit"},
    "gengenbach": {"gengenbach_altstadt"},
    "titisee": {"titisee_lake"},
    "kaysersberg": {"kaysersberg_historic_circuit"},
    "triberg": {"triberg_waterfalls"},
    "heidelberg": {"heidelberg_castle", "heidelberg_oldtown"},
    "thun": {"thun_castle", "thun_oldtown"},
    "rhine_falls": {"rhine_falls_north", "rhine_falls_laufen"},
    "grindelwald": {"grindelwald_first_cliff"},
}


class RegionalDestinationPilotTest(unittest.TestCase):
    def test_pilot_is_additive_and_not_claimed_feasible(self):
        core = {d["id"]: d for d in build_destination_discovery()["destinations"]}
        expanded = {d["id"]: d for d in build_exploration_discovery()["destinations"]}
        from destination_identity import canonical_destination_id
        self.assertTrue({canonical_destination_id(d) for d in core}.issubset(expanded))
        self.assertTrue({"obernai", "lucerne"}.issubset(expanded))
        all_attractions = [a["id"] for d in expanded.values() for a in d["attractions"]]
        self.assertEqual(len(all_attractions), len(set(all_attractions)))
        for dest, attractions in PILOT.items():
            self.assertNotIn(dest, core)
            row = expanded[dest]
            self.assertIsNone(row["feasible_from_base"])
            self.assertFalse(row["verified_weekend_return"])
            self.assertFalse(row["officially_selected"])
            self.assertEqual(attractions, {a["id"] for a in row["attractions"]})
            photo = row["photo"]
            self.assertTrue(photo["source_page"].startswith("https://commons.wikimedia.org/wiki/File:"))
            self.assertTrue(photo["url"].startswith("https://thumb.wikimedia.org/"))
            self.assertTrue(photo["author"])
            self.assertIn(photo["license"], ("CC BY 4.0", "CC BY-SA 4.0", "CC BY-SA 2.0"))
            self.assertTrue(photo["license_url"].startswith("https://creativecommons.org/licenses/"))

    def test_wishlist_and_package_identity(self):
        discovery = build_exploration_discovery()
        choices = {d["id"]: d for d in supplemental_choices()}
        catalog = load_attractions()
        document = empty_interests()
        for dest, attractions in PILOT.items():
            document = set_interest(document, dest, "interested", discovery=discovery)
            self.assertIn(dest, choices)
            self.assertEqual(attractions, allowed_attractions(catalog, dest))
        validate_interests(document, discovery=discovery)

    def test_backup_and_remove_preserve_existing_wishlist(self):
        discovery = build_exploration_discovery()
        original = set_interest(empty_interests(), "colmar", "must_visit", discovery)
        updated = original
        for dest in PILOT:
            updated = set_interest(updated, dest, "interested", discovery)
        restored = import_interests(export_interests(updated, discovery), discovery)
        self.assertEqual(updated, restored)
        for dest in PILOT:
            restored = remove_interest(restored, dest, discovery)
        self.assertEqual(original["items"], restored["items"])

    def test_comparison_does_not_fabricate_confirmed_routes_or_modify_existing_rows(self):
        from ux503_destination_base_comparison_model import build_destination_matrix
        bases = ["colmar", "strasbourg"]
        core = build_destination_discovery()
        expanded = build_exploration_discovery()
        old = build_destination_matrix(bases, ["freiburg"], discovery=core)
        new = build_destination_matrix(bases, ["freiburg", *PILOT], discovery=expanded)
        existing = [r for r in new["rows"] if r["destination_id"] == "freiburg"]
        self.assertEqual(old["rows"], existing)
        for row in new["rows"]:
            if row["destination_id"] in PILOT:
                self.assertFalse(row["return_weekend_verified"])
                self.assertFalse(row["local_access_verified"])
        self.assertFalse(new["official_plan_modified"])
        self.assertFalse(new["quality_ranking_available"])

    def test_supplemental_unknowns_are_not_zero(self):
        records = {a["id"]: a for a in supplemental_attractions()}
        for dest, attractions in PILOT.items():
            for attraction in attractions:
                row = records[attraction]
                self.assertEqual(dest, row["destination_id"])
                expected = {"heidelberg_castle": ("EUR", 12), "thun_castle": ("CHF", 10),
                            "rhine_falls_north": ("CHF", 0), "rhine_falls_laufen": ("CHF", 5)}
                if attraction in expected:
                    self.assertEqual("operator_published", row["ticket"]["status"])
                    self.assertEqual(expected[attraction], (row["ticket"]["currency"], row["ticket"]["amount"]))
                    self.assertEqual("2026-12-14", row["checked_at"])
                else:
                    self.assertEqual("unknown", row["ticket"]["status"])
                    self.assertIsNone(row["ticket"]["amount"])
                self.assertGreater(row["visit_minutes"], 0)
                self.assertEqual("editorial_assumption", row["visit_minutes_status"])
                self.assertTrue(row["visit_minutes_reason"])
                self.assertTrue(row["seasonality"])

    def test_map_preserves_existing_points_and_adds_curated_geometry(self):
        from ux93_map_projection import build_planning_map_catalog, unmapped_wishes
        discovery = build_exploration_discovery()
        places = build_planning_map_catalog([], discovery)
        by_id = {p["id"]: p for p in places}
        self.assertEqual(len(places), len(by_id))
        wishes = empty_interests()
        for dest in PILOT:
            self.assertIn(dest, by_id)
            self.assertEqual("france", by_id[dest]["phase"])
            wishes = set_interest(wishes, dest, "interested", discovery)
        self.assertFalse(unmapped_wishes(places, wishes))

    def test_published_admission_is_scoped_and_not_full_trip_cost(self):
        from attractions_model import attraction_cost
        from trip01_supplemental_discovery import validate_supplemental_ticket
        records = {a["id"]: a for a in supplemental_attractions()}
        for ident, expected in {"heidelberg_castle": 24, "thun_castle": 20,
                                "rhine_falls_north": 0, "rhine_falls_laufen": 10}.items():
            self.assertEqual(expected, attraction_cost(records[ident]["ticket"], 2))
        self.assertIsNone(attraction_cost(records["triberg_waterfalls"]["ticket"], 2))
        self.assertIsNone(attraction_cost(records["grindelwald_first_cliff"]["ticket"], 2))
        with self.assertRaises(ValueError):
            validate_supplemental_ticket({"ticket": {"status": "operator_published", "amount": 0}})

    def test_package_cost_preserves_existing_outing_and_only_charges_selected_admission(self):
        from attractions_model import load_base_routes, package_cost
        catalog, routes = load_attractions(), load_base_routes()
        existing = package_cost(catalog, routes, "colmar", ["mulhouse_train"])
        candidate = package_cost(catalog, routes, "colmar", [
            "mulhouse_train", "heidelberg_castle", "thun_castle", "rhine_falls_north",
            "rhine_falls_laufen", "triberg_waterfalls",
        ])
        self.assertEqual(existing["destination_details"]["mulhouse"],
                         candidate["destination_details"]["mulhouse"])
        admissions = {r["attraction_id"]: (r["currency"], r["known_eur"])
                      for r in candidate["breakdown"] if r["kind"] == "admission"}
        self.assertEqual(("EUR", 24), admissions["heidelberg_castle"])
        self.assertEqual(("CHF", 20), admissions["thun_castle"])
        self.assertEqual(("CHF", 0), admissions["rhine_falls_north"])
        self.assertEqual(("CHF", 10), admissions["rhine_falls_laufen"])
        self.assertNotIn("triberg_waterfalls", admissions)
        self.assertFalse(candidate["complete"])
        self.assertTrue(candidate["destination_details"]["triberg"]["pending"])
        self.assertEqual(2, len(candidate["by_destination"]["rhine_falls"]))

    def test_real_plan_choice_and_backup_preserve_existing_packages(self):
        from trip_plan_model import new_plan
        from itinerary_flow_model import upsert_choice, remove_choice, validate_flow_backup
        from copy import deepcopy
        catalog = load_attractions()
        initial = upsert_choice(new_plan(base="colmar"), catalog, "mulhouse", ["mulhouse_train"])
        baseline = deepcopy(initial)
        current = initial
        for dest, attractions in PILOT.items():
            current = upsert_choice(current, catalog, dest, sorted(attractions))
        validate_flow_backup(current, catalog)
        self.assertEqual(baseline, initial)
        self.assertEqual(["mulhouse_train"], current["packages"]["mulhouse"])
        for dest in PILOT:
            current = remove_choice(current, catalog, dest)
        self.assertEqual(baseline["packages"], current["packages"])
        validate_flow_backup(current, catalog)

    def test_attraction_coverage_reconciles_discovery_with_planning(self):
        from ux132c1_attraction_coverage_model import build_attraction_view
        view = build_attraction_view(discovery=build_exploration_discovery())
        destinations = {d["id"]: d for d in view["destinations"]}
        projected = {a["id"]: a for a in supplemental_attractions()}
        for dest, ids in PILOT.items():
            group = destinations[dest]
            self.assertEqual(len(ids), group["counts"]["attractions"])
            self.assertEqual(1, group["counts"]["destinations_with_attributed_photo"])
            self.assertEqual(len(ids), group["counts"]["described"])
            self.assertEqual(ids, {r["id"] for r in group["rows"]})
            for row in group["rows"]:
                source = projected[row["id"]]
                self.assertEqual(source["summary"], row["description"])
                self.assertEqual(source["ticket"]["status"], row["ticket_status"])
                self.assertEqual(source["ticket"]["amount"], row["ticket"].get("amount"))
                self.assertEqual(source["visit_minutes"], row["editorial_duration_min"])
                self.assertFalse(row["photo_attributed"])
        self.assertEqual(1, destinations["heidelberg"]["counts"]["ticket_published"])
        self.assertEqual(2, destinations["rhine_falls"]["counts"]["ticket_published"])

    def test_paired_observations_are_documentary_not_rankable(self):
        from copy import deepcopy
        from trip01_supplemental_discovery import validate_journey_observations, journey_observation_metrics
        from ux62_supplemental_outings import supplemental_destination
        discovery = build_exploration_discovery()
        rows = {d["id"]: d for d in discovery["destinations"]}
        total = 0
        for dest in PILOT:
            raw = supplemental_destination(dest)
            observed = rows[dest]["journey_observations"]
            self.assertEqual(raw["journey_observations"], observed)
            expected_counts = {"eguisheim":5,"gengenbach":6,"titisee":6,"kaysersberg":5,"triberg":6,"heidelberg":6,"thun":6,"rhine_falls":6,"grindelwald":6}
            self.assertEqual(expected_counts.get(dest, 3), len(observed))
            total += len(observed)
            for row in observed:
                self.assertFalse(row["qualified"])
                self.assertFalse(row["valid_for_2027"])
                self.assertGreater(row["outbound"]["duration_min"], 0)
                self.assertGreater(row["inbound"]["duration_min"], 0)
                self.assertGreater(journey_observation_metrics(row)["visit_window_minutes"], 0)
            invalid = deepcopy(raw)
            invalid["journey_observations"][0]["qualified"] = True
            with self.assertRaises(ValueError):
                validate_journey_observations(invalid)
            invalid = deepcopy(raw)
            invalid["journey_observations"][0]["inbound"]["duration_min"] += 1
            with self.assertRaises(ValueError):
                validate_journey_observations(invalid)
        self.assertEqual(52, total)
        sample = next(o for o in rows['gengenbach']['journey_observations']
                      if o['service_date'] == '2027-01-17' and o['base_id'] == 'strasbourg')
        self.assertEqual({'travel_minutes': 134, 'visit_window_minutes': 531, 'transfers': 5},
                         journey_observation_metrics(sample))
        invalid = deepcopy(supplemental_destination('gengenbach'))
        row = next(o for o in invalid['journey_observations']
                   if o['service_date'] == '2027-01-17' and o['base_id'] == 'strasbourg')
        row['inbound'].update(start_utc='10:00', end_utc='11:00', duration_min=60)
        row['inbound']['source_url'] = row['inbound']['source_url'].replace('16%3A00', '09%3A00')
        with self.assertRaisesRegex(ValueError, 'return must follow arrival'):
            validate_journey_observations(invalid)
        matrix = build_exploration_discovery()
        from ux503_destination_base_comparison_model import build_destination_matrix
        comparison = build_destination_matrix(["colmar"], list(PILOT), discovery=matrix)
        self.assertFalse(comparison["quality_ranking_available"])
        self.assertTrue(all(not row["return_weekend_verified"] for row in comparison["rows"]))

    def test_first_seasonal_reference_respects_assigned_dates_and_package_scope(self):
        from outing_financial_projection import _regional_seasonal_ticket, _supplements
        from attractions_model import load_attractions, load_base_routes, package_cost
        records = {a["id"]: a for a in supplemental_attractions()}
        aid = "grindelwald_first_cliff"
        item = records[aid]
        visit = {"kind": "dated_day", "dates": ["2027-10-24"]}
        ref = _regional_seasonal_ticket(item, visit)
        self.assertEqual((80, "CHF", "person"), (ref["amount"], ref["currency"], ref["unit"]))
        for dates in ([], ["2027-10-25"], ["2027-10-24", "2027-10-25"], ["2026-10-10"]):
            self.assertIsNone(_regional_seasonal_ticket(item, {"kind": "dated_day", "dates": dates}))
        self.assertIsNone(_regional_seasonal_ticket(item, visit, dates_compatible=False))
        self.assertIsNone(_regional_seasonal_ticket(item, {**visit, "kind": "grouping_unresolved"}))
        self.assertIsNone(_regional_seasonal_ticket(records["triberg_waterfalls"], visit))
        catalog = load_attractions()
        evidence = {"schema_version": 1, "items": []}
        supplement = _supplements("grindelwald", [aid], catalog, evidence, False, visit, None, "colmar")
        self.assertEqual(ref, supplement["tickets"][aid])
        cost = package_cost(catalog, load_base_routes(), "colmar", [aid],
                            researched_supplements={"grindelwald": supplement})
        admissions = [row for row in cost["breakdown"] if row["kind"] == "admission"]
        self.assertEqual(1, len(admissions))
        self.assertEqual(("CHF", 160), (admissions[0]["currency"], admissions[0]["known_eur"]))
        self.assertFalse(cost["complete"])
        incompatible = _supplements("grindelwald", [aid], catalog, evidence, False, visit, None,
                                    "colmar", dates_compatible=False)
        self.assertFalse(incompatible["tickets"])

    def test_grounded_ledger_replay_add_move_remove_preserves_existing_plan(self):
        from copy import deepcopy
        from decimal import Decimal
        from data_model import load_data
        from trip_plan_model import new_plan
        from itinerary_flow_model import upsert_choice, remove_choice
        from route_budget_model import grounded_itinerary_projection
        from financial_dashboard_model import dashboard_projection
        catalog = load_attractions()
        data = load_data()
        original = upsert_choice(new_plan(base="colmar"), catalog, "mulhouse", ["mulhouse_train"])
        snapshot = deepcopy(original)
        aid = "grindelwald_first_cliff"
        selected = upsert_choice(original, catalog, "grindelwald", [aid])
        dated = {**selected, "assignments": {"2027-10-24": "grindelwald"}}
        late = {**selected, "assignments": {"2027-10-25": "grindelwald"}}
        def project(plan):
            report = grounded_itinerary_projection(data, False, plan, eur_fx=6.3, chf_fx=7.1)
            self.assertTrue(report["available"], report.get("pending"))
            self.assertEqual(sum((r["amount_brl"] for r in report["rows"] if r["amount_brl"] is not None),
                                 Decimal(0)), report["partial_total_brl"])
            self.assertEqual(report["partial_total_brl"], dashboard_projection(report)["total_brl"])
            return report
        baseline, active, outside, undated = map(project, (original, dated, late, selected))
        admissions = [r for r in active["breakdown"] if r.get("attraction_id") == aid]
        self.assertEqual(1, len(admissions))
        self.assertEqual(("CHF", 160, Decimal("1136.00")),
                         (admissions[0]["currency"], admissions[0]["known_eur"],
                          Decimal(str(admissions[0]["amount_brl"]))))
        for report in (outside, undated):
            self.assertFalse(any(r.get("attraction_id") == aid for r in report["breakdown"]))
        for report in (active, outside, undated):
            self.assertEqual(baseline["destination_details"]["mulhouse"],
                             report["destination_details"]["mulhouse"])
        restored = remove_choice(dated, catalog, "grindelwald")
        replay = project(restored)
        for field in ("rows", "breakdown", "partial_total_brl", "destination_details"):
            self.assertEqual(baseline[field], replay[field], field)
        self.assertEqual(snapshot, original)

    def test_regional_preview_exposes_duration_price_and_seasonality(self):
        from streamlit.testing.v1 import AppTest
        script = """
from data8_tourism_ui import render_data8_destination_preview
render_data8_destination_preview("grindelwald", attraction_names={"grindelwald_first_cliff": "Grindelwald-First e Cliff Walk"})
render_data8_destination_preview("heidelberg", attraction_names={"heidelberg_castle": "Castelo de Heidelberg"})
"""
        app = AppTest.from_string(script, default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        captions = "\n".join(c.value for c in app.caption)
        for expected in ("Duração editorial: 150 min", "CHF 80/adulto", "Sazonalidade:",
                         "Ingresso: EUR 12/adulto", "Última milha e disponibilidade em 2027 a confirmar"):
            self.assertIn(expected, captions)

    def test_comparison_projects_exact_base_samples_without_qualification(self):
        from copy import deepcopy
        from ux503_destination_base_comparison_model import build_destination_matrix
        discovery = build_exploration_discovery()
        bases = ["strasbourg", "selestat", "mulhouse", "colmar"]
        destination = next(d for d in discovery["destinations"] if d["id"] == "gengenbach")
        result = build_destination_matrix(bases, ["gengenbach"], discovery=discovery)
        rows = {r["base_id"]: r for r in result["rows"]}
        for base in bases:
            expected = [o for o in destination["journey_observations"] if o["base_id"] == base]
            self.assertEqual(expected, rows[base]["journey_observations"])
            self.assertFalse(rows[base]["return_weekend_verified"])
        self.assertTrue(any(o["service_date"] == "2027-01-17" for o in rows["strasbourg"]["journey_observations"]))
        self.assertFalse(result["quality_ranking_available"])
        # Exercise missing evidence with a controlled fixture rather than
        # relying on a research gap that a future collection may fill.
        fixture = deepcopy(discovery)
        target = next(d for d in fixture["destinations"] if d["id"] == "gengenbach")
        target["journey_observations"] = [o for o in target["journey_observations"]
                                          if o["base_id"] != "mulhouse"]
        missing = build_destination_matrix(bases, ["gengenbach"], discovery=fixture)
        missing_rows = {r["base_id"]: r for r in missing["rows"]}
        self.assertEqual([], missing_rows["mulhouse"]["journey_observations"])
        for base in bases:
            if base != "mulhouse":
                self.assertEqual(rows[base], missing_rows[base])
        self.assertFalse(missing["quality_ranking_available"])


    def test_full_regional_matrix_coverage(self):
        from ux503_destination_base_comparison_model import build_destination_matrix
        discovery = build_exploration_discovery()
        bases = ["colmar", "selestat", "strasbourg", "mulhouse"]
        result = build_destination_matrix(bases, list(PILOT), discovery=discovery)
        rows = {(r["base_id"], r["destination_id"]): r for r in result["rows"]}
        catalog = {d["id"]: d for d in discovery["destinations"]}
        self.assertEqual({(b, d) for b in bases for d in PILOT}, set(rows))
        self.assertEqual(36, len(result["rows"]))
        total = 0
        for (base, dest), row in rows.items():
            expected = [o for o in catalog[dest]["journey_observations"] if o["base_id"] == base]
            self.assertTrue(expected, (base, dest))
            self.assertEqual(expected, row["journey_observations"])
            total += len(expected)
            self.assertFalse(row["return_weekend_verified"])
            self.assertFalse(row["local_access_verified"])
            self.assertTrue(all(not o["qualified"] and not o["valid_for_2027"] for o in expected))
        self.assertEqual(52, total)
        self.assertFalse(result["quality_ranking_available"])
        self.assertFalse(result["official_plan_modified"])

    def test_seasonal_evidence_is_data_driven_and_rejects_bad_windows(self):
        from copy import deepcopy
        from ux62_supplemental_outings import supplemental_destination
        from trip01_supplemental_discovery import validate_seasonal_tickets
        from outing_financial_projection import _regional_seasonal_ticket
        raw = supplemental_destination("grindelwald")["attractions"][0]
        validate_seasonal_tickets(raw)
        bad = deepcopy(raw)
        bad["seasonal_tickets"][0]["operation_until"] = "2026-11-01"
        with self.assertRaises(ValueError):
            validate_seasonal_tickets(bad)
        record = next(a for a in supplemental_attractions() if a["id"] == raw["id"])
        visit = {"kind": "dated_day", "dates": ["2027-10-24"]}
        self.assertEqual(raw["seasonal_tickets"][0]["amount"], _regional_seasonal_ticket(record, visit)["amount"])
        record["seasonal_tickets"] = []
        self.assertIsNone(_regional_seasonal_ticket(record, visit))


    def test_regional_main_comparison_renders_paired_samples_and_scoped_fares(self):
        from streamlit.testing.v1 import AppTest
        script = """
from trip01_supplemental_discovery import build_exploration_discovery
from ux503_destination_base_comparison_model import build_destination_matrix
from ux87_inline_base_comparison_ui import _render_multimodal_comparison
bases = ["strasbourg", "selestat", "mulhouse"]
raw = build_destination_matrix(bases, ["gengenbach"], discovery=build_exploration_discovery())
projection = {"base_ids": bases,
              "names": {s["base_id"]: s["base_name"] for s in raw["summaries"]},
              "destinations": raw["destinations"],
              "raw_rows": {(r["base_id"], r["destination_id"]): r for r in raw["rows"]}}
_render_multimodal_comparison(projection)
"""
        app = AppTest.from_string(script, default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        captions = "\n".join(c.value for c in app.caption)
        markdown = "\n".join(m.value for m in app.markdown)
        self.assertIn("17/01/2027", captions)
        self.assertIn("janela bruta", captions)
        self.assertIn("fora do ranking", captions)
        self.assertIn("€16,60/casal desde Strasbourg", markdown)
        self.assertIn("não são cotação integral", captions)
        self.assertIn("Barras na mesma escala", captions)
        self.assertIn("Gengenbach", markdown)
        self.assertIn("Strasbourg", markdown)

    def test_regional_fares_are_scoped_and_not_a_total(self):
        from ux87_inline_base_comparison_ui import _regional_fare_references
        self.assertEqual([], _regional_fare_references("gengenbach", ["mulhouse"]))
        rows = _regional_fare_references("gengenbach", ["strasbourg", "mulhouse"])
        self.assertEqual(1, len(rows))
        self.assertIn("desde Strasbourg", rows[0][0])
        self.assertIn("Não inclui ICE", rows[0][1])
        for destination in ("eguisheim", "kaysersberg"):
            rows = _regional_fare_references(destination, ["colmar"])
            self.assertEqual(2, len(rows))
            self.assertIn("Não cobrar por vila", rows[1][1])
            self.assertIn("Não duplicar", rows[0][1])
        self.assertIn("desde CHF104", _regional_fare_references("thun", ["mulhouse"])[0][0])
        self.assertEqual([], _regional_fare_references("paris", ["colmar"]))


    def test_wine_route_group_keeps_transport_pending_without_duplicate_passes(self):
        from decimal import Decimal
        from data_model import load_data
        from trip_plan_model import new_plan
        from itinerary_flow_model import upsert_choice
        from route_budget_model import grounded_itinerary_projection
        from ux48_weekend_groups_model import empty_groups, create_group, eligible_weekends
        from destination_identity import outing_destination_id
        catalog = load_attractions()
        data = load_data()
        ids = ["eguisheim", "kaysersberg", "riquewihr"]
        plan = new_plan(base="colmar")
        historic = next(a["id"] for a in catalog["attractions"]
                        if outing_destination_id(a["destination_id"]) == "riquewihr")
        for dest, aid in zip(ids, ["eguisheim_medieval_circuit",
                                  "kaysersberg_historic_circuit", historic]):
            plan = upsert_choice(plan, catalog, dest, [aid])
        state = empty_groups(plan)
        dates = eligible_weekends(state, plan, catalog, destinations=ids, strategy="continuous")
        start = next(row["start"] for row in dates if row["eligible"])
        state = create_group(state, plan, catalog, name="Rota dos vinhos",
                             destinations=ids, start_date=start, strategy="continuous")
        gid = state["groups"][0]["id"]
        report = grounded_itinerary_projection(data, False, plan, groups=state,
                                               eur_fx=6.3, chf_fx=7.1)
        self.assertTrue(report["available"], report.get("pending"))
        group = report["group_details"][gid]
        self.assertEqual(tuple(ids), group["scope"]["destinations"])
        self.assertEqual([("colmar", "eguisheim"), ("eguisheim", "kaysersberg"),
                          ("kaysersberg", "riquewihr"), ("riquewihr", "colmar")],
                         [(leg["origin_id"], leg["destination_id"]) for leg in group["legs"]])
        self.assertTrue(group["pending"])
        self.assertTrue(any(leg["reference"] is None for leg in group["legs"]))
        for dest in ids:
            detail = report["destination_details"][dest]
            self.assertEqual(gid, detail["group_id"])
            self.assertFalse(any(r["kind"] == "rail_direction" for r in detail["breakdown"]))
        self.assertFalse(any("kut" in str(r).lower() for r in group["breakdown"]))
        self.assertEqual(sum((r["amount_brl"] for r in report["rows"]
                              if r["amount_brl"] is not None), Decimal(0)),
                         report["partial_total_brl"])


    def test_multimodal_selection_retains_colmar_and_distinguishes_missing_evidence(self):
        from ux87_inline_base_comparison_ui import _select_multimodal_samples
        discovery = build_exploration_discovery()
        bases = ["colmar", "selestat", "strasbourg", "mulhouse"]
        for destination in discovery["destinations"]:
            if destination["id"] not in PILOT:
                continue
            by_base = {base: [o for o in destination["journey_observations"]
                              if o["base_id"] == base] for base in bases}
            selected, day = _select_multimodal_samples(by_base)
            self.assertEqual(set(bases), set(selected), destination["id"])
            self.assertTrue(all(o in by_base[base] for base, o in selected.items()))
            coverage = {d: sum(any(o["service_date"] == d for o in samples)
                               for samples in by_base.values())
                        for d in {o["service_date"] for samples in by_base.values()
                                  for o in samples}}
            self.assertEqual(max(coverage, key=lambda d: (coverage[d], d)), day)
        by_base["mulhouse"] = []
        selected, day = _select_multimodal_samples(by_base)
        self.assertNotIn("mulhouse", selected)
        self.assertIn("colmar", selected)
        self.assertEqual(({}, None), _select_multimodal_samples({"colmar": []}))

    def test_multimodal_view_disjoint_dates_show_alternative_instead_of_missing(self):
        from streamlit.testing.v1 import AppTest
        script = """
from trip01_supplemental_discovery import build_exploration_discovery
from ux503_destination_base_comparison_model import build_destination_matrix
from ux87_inline_base_comparison_ui import _render_multimodal_comparison
bases = ["colmar", "strasbourg", "selestat", "mulhouse"]
raw = build_destination_matrix(bases, ["gengenbach"], discovery=build_exploration_discovery())
projection = {"base_ids": bases,
              "names": {s["base_id"]: s["base_name"] for s in raw["summaries"]},
              "destinations": raw["destinations"],
              "raw_rows": {(r["base_id"], r["destination_id"]): r for r in raw["rows"]}}
_render_multimodal_comparison(projection)
"""
        app = AppTest.from_string(script, default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        captions = "\n".join(c.value for c in app.caption)
        self.assertIn("20/12/2026 · data alternativa", captions)
        self.assertIn("17/01/2027", captions)
        self.assertIn("Datas diferentes", captions)
        self.assertNotIn("Sem amostra pareada pesquisada", captions)
        self.assertEqual(4, sum(c.value.startswith("Ida:") for c in app.caption))


if __name__ == "__main__":
    unittest.main()
