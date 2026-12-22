"""FIN18 audit must count qualified references, not empty producer entries."""
import unittest
from unittest.mock import patch

from tools import fin18_fare_audit as audit


class Fin18FareAuditTest(unittest.TestCase):
    def test_summary_distinguishes_empty_and_rejected_directions(self):
        priced = {"references": [{"couple_amount": 20}], "rejected": []}
        empty = {"references": [], "rejected": ["missing_fare_provenance"]}
        rows = [
            {"outbound": priced, "inbound": priced},
            {"outbound": priced, "inbound": empty},
            {"outbound": empty, "inbound": None},
            {"outbound": None, "inbound": priced},
        ]
        assert audit.summarize(rows) == {
            "bilateral": 1, "unilateral": 2, "missing": 1,
            "priced_slots": 4, "relationships": 4,
        }


    def test_regional_candidate_coverage_never_counts_as_directional_price(self):
        rows = [
            {"base": "a", "destination": "b", "outbound": None, "inbound": None},
            {"base": "a", "destination": "c",
             "outbound": {"published_normal_ranges": [1]}, "inbound": None},
            {"base": "a", "destination": "d",
             "outbound": {"references": [1]}, "inbound": None},
            {"base": "b", "destination": "a", "outbound": None, "inbound": None},
        ]
        corridors = [{"base_id": "a", "destination_id": dest,
                      "product_ids": ["pass"]} for dest in ("b", "c", "d")]
        before = audit.summarize(rows)
        self.assertEqual(audit.regional_candidate_presence(rows, corridors), {
            "relationships_with_candidates": 3,
            "without_scalar_prices": 2,
            "without_scalar_or_published_range": 1,
        })
        self.assertEqual(audit.summarize(rows), before)
        self.assertEqual(rows[0]["fin18_regional_candidate_ids"], ["pass"])
        self.assertEqual(rows[-1]["fin18_regional_candidate_ids"], [])

    def test_documentary_coverage_does_not_pair_unlike_categories(self):
        def row(base, destination, outbound=None, inbound=None, candidates=()):
            return {"base": base, "destination": destination, "outbound": outbound,
                    "inbound": inbound, "fin18_regional_candidate_ids": list(candidates)}
        scalar = {"references": [1]}
        ranges = {"published_normal_ranges": [2]}
        surface = {"published_surface_fares": [3]}
        rows = [
            row("a", "b", {**scalar, **ranges}, {**scalar, **ranges}),
            row("a", "c", surface, surface),
            row("a", "d", scalar, surface),
            row("a", "e", candidates=["pass"]),
            row("a", "paris"),
        ]
        audit.classify_documentary(rows)
        self.assertEqual(audit.summarize_documentary(rows), {
            "rail_bilateral": 1, "alternative_bilateral": 1,
            "partial_documentary": 1, "pass_only": 1, "no_evidence": 1,
            "relationships": 5, "any_bilateral_documentary": 2,
        })
        self.assertEqual(rows[0]["bilateral_evidence_types"], ["rail_scalar", "rail_range"])
        self.assertEqual(rows[2]["bilateral_evidence_types"], [])
        self.assertEqual(rows[2]["missing_rail_scalar_directions"], ["inbound"])
        self.assertEqual(audit.summarize(rows)["bilateral"], 1)
        queue = audit.rail_gap_queue(rows)
        self.assertEqual([r["destination"] for r in queue], ["paris", "e", "d", "c"])
        self.assertEqual(sum(len(r["missing_directions"]) for r in queue), 7)

    def test_fixed_scope_and_no_inferred_return(self):
        calls = []
        def fake(pairs):
            calls.append(set(pairs))
            return {("colmar", "paris"): {"references": [{"couple_amount": 20}],
                                          "rejected": []}}
        with patch.object(audit, "directed_fare_references", fake), \
             patch.object(audit, "load_fare_references", return_value={}):
            result = audit.measure()
        assert result["nonlocal_relationships"] == 192
        assert result["directional_slots"] == 384
        assert len(result["by_base"]) == 15
        assert len(result["by_destination"]) == 13
        assert result["coverage"]["bilateral"] == 0
        assert result["coverage"]["unilateral"] == 1
        assert result["coverage"]["missing"] == 191
        assert result["coverage"]["priced_slots"] == 1
        assert len(calls) == 1
        assert ("paris", "colmar") in calls[0]
        assert all(a != b for a, b in calls[0])
        assert sum(x["relationships"] for x in result["by_base"].values()) == 192
        assert sum(x["relationships"] for x in result["by_destination"].values()) == 192

    def test_real_catalog_documentary_baseline(self):
        result = audit.measure()
        coverage = result["coverage"]
        self.assertEqual(coverage["relationships"], 192)
        self.assertEqual(sum(coverage[k] for k in
                             ("bilateral", "unilateral", "missing")), 192)
        self.assertEqual(coverage["priced_slots"],
                         2 * coverage["bilateral"] + coverage["unilateral"])
        self.assertEqual(len(result["rows"]), 192)
        candidates = result["fin18_regional_candidate_presence"]
        self.assertEqual(candidates["relationships_with_candidates"], 69)
        self.assertEqual(sum(bool(r["fin18_regional_candidate_ids"])
                             for r in result["rows"]), 69)
        self.assertLessEqual(candidates["without_scalar_or_published_range"],
                             candidates["without_scalar_prices"])
        documentary = result["documentary_coverage"]
        self.assertEqual(documentary["rail_bilateral"], coverage["bilateral"])
        self.assertEqual(sum(documentary[k] for k in audit.DOCUMENTARY_STATUSES), 192)
        gaps = result["rail_scalar_gap_queue"]
        self.assertEqual(len(gaps), 192 - coverage["bilateral"])
        self.assertEqual(sum(len(r["missing_directions"]) for r in gaps),
                         384 - coverage["priced_slots"])
        self.assertEqual(sum(v["relationships"] for v in result["documentary_by_base"].values()), 192)
        self.assertEqual(sum(v["relationships"] for v in result["documentary_by_destination"].values()), 192)
        print("FIN18 documentary baseline:", coverage)
        print("FIN18 disjoint documentary coverage:", documentary)
        print("FIN18 coverage by base:", result["documentary_by_base"])
        print("FIN18 coverage by destination:", result["documentary_by_destination"])
        print("FIN18 regional alternatives (non-price):", candidates)
        # The dated Paris batch must reach the real audit in both directions.
        paris = {r["base"]: r for r in result["rows"] if r["destination"] == "paris"}
        for base in ("selestat", "saverne", "thionville", "saint_louis", "belfort"):
            with self.subTest(base=base):
                self.assertTrue(paris[base]["outbound"]["references"])
                self.assertTrue(paris[base]["inbound"]["references"])
        # The new regional batch must reach the same research-only consumer.
        regional = {(r["base"], r["destination"]): r for r in result["rows"]}
        for base, destination in (
            ("selestat", "strasbourg"), ("selestat", "colmar"),
            ("saverne", "strasbourg"), ("benfeld", "strasbourg"),
            ("brumath", "strasbourg"), ("barr", "strasbourg"),
            ("haguenau", "strasbourg"), ("thionville", "strasbourg"),
            ("saint_louis", "strasbourg"), ("mulhouse", "basel"),
        ):
            with self.subTest(base=base, destination=destination):
                for direction in ("outbound", "inbound"):
                    self.assertTrue(regional[(base, destination)][direction]["references"])




    def test_calendar_scope_and_directional_index(self):
        from data26b1_fare_reference_model import _fin18_calendar_pair
        from rec08_economic_comparison_model import directional_reference_indexes
        self.assertTrue(_fin18_calendar_pair("selestat", "paris"))
        self.assertTrue(_fin18_calendar_pair("paris", "selestat"))
        self.assertTrue(_fin18_calendar_pair("selestat", "basel"))
        self.assertTrue(_fin18_calendar_pair("amsterdam", "selestat"))
        self.assertFalse(_fin18_calendar_pair("selestat", "freiburg"))
        self.assertFalse(_fin18_calendar_pair("selestat", "selestat"))
        self.assertFalse(_fin18_calendar_pair("paris", "lyon"))
        row = {"origin_id": "selestat", "destination_id": "paris",
               "status": "observed_calendar"}
        refs, _ = directional_reference_indexes(
            {"fares": {"fin18_calendar_references": [row]}})
        self.assertEqual(refs[("selestat", "paris")], [row])
        self.assertNotIn(("paris", "selestat"), refs)
        self.assertIsNot(refs[("selestat", "paris")][0], row)


    def test_log01d_consumes_fin18_without_inferred_return(self):
        from log01d_fare_planning_model import directed_fare_references
        row = {"origin_id": "selestat", "destination_id": "paris",
               "status": "observed_calendar", "currency": "EUR",
               "passengers": 1, "direction": "oneway", "kind": "advertised_from",
               "transport_mode": "rail_label", "fare_class": "second",
               "amount_minor": 2500, "travel_date": "2026-12-20",
               "researched_at": "2026-12-19",
               "source_url": "https://www.sncf-connect.com/train/trajet/selestat/paris"}
        result = directed_fare_references(
            [("selestat", "paris"), ("paris", "selestat")],
            sources={"fares": {"fin18_calendar_references": [row]}})
        refs = result[("selestat", "paris")]["references"]
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0]["couple_amount"], 50)
        self.assertEqual(refs[0]["basis"], "calendar_from")
        self.assertFalse(refs[0]["eligibility_verified"])
        self.assertEqual(result[("paris", "selestat")]["references"], [])

    def test_saint_louis_official_slug_in_both_directions(self):
        from datetime import date
        from data26b1_fare_reference_model import _validate_additional_directions
        row = dict(origin_id="saint_louis", destination_id="paris",
                   origin_country="FR", destination_country="FR",
                   travel_date="2026-12-21", researched_at="2026-12-20",
                   source_capture_date=None, amount_minor=4300, currency="EUR",
                   passengers=1, direction="oneway", fare_class="second",
                   kind="advertised_from", transport_mode="rail_label",
                   status="observed_calendar", valid_for_2027=False,
                   discount_eligibility=None, mandatory_fees_included=None,
                   availability=None, service_id=None, review=None,
                   passenger_profile=None, actual_operator=None,
                   commercial_brand="TGV", evidence_note="Synthetic test fixture",
                   distributor="SNCF Connect",
                   source_url="https://www.sncf-connect.com/train/trajet/saint-louis/paris")
        reverse = dict(row, origin_id="paris", destination_id="saint_louis",
                       source_url="https://www.sncf-connect.com/train/trajet/paris/saint-louis")
        checked = date(2026, 12, 20)
        _validate_additional_directions([row, reverse], checked, fin18=True)
        for url in ("https://www.sncf-connect.com/train/trajet/saint_louis/paris",
                    "https://www.sncf-connect.com/train/trajet/paris/saint-louis"):
            with self.assertRaises(ValueError):
                _validate_additional_directions([dict(row, source_url=url)],
                                                checked, fin18=True)

    def test_fin18_research_index_does_not_change_itinerary_projection(self):
        from rec08_economic_comparison_model import (
            directional_reference_indexes, project_itinerary_intercity)
        historical = {"origin_id": "colmar", "destination_id": "paris",
                      "status": "observed_calendar", "amount_minor": 9000}
        research = dict(historical, amount_minor=1000)
        sources = {"fares": {"references": [historical],
                             "fin18_calendar_references": [research]},
                   "rail_quotes": {"records": []}}
        refs, _ = directional_reference_indexes(sources)
        self.assertEqual(refs[("colmar", "paris")], [historical, research])
        refs, _ = directional_reference_indexes(sources, include_fin18=False)
        self.assertEqual(refs[("colmar", "paris")], [historical])
        basket = {"visits": [{"destination_id": "paris", "kind": "unresolved"}],
                  "destination_ids": ["paris"]}
        with patch("rec08_economic_comparison_model._itinerary_rail_sources",
                   return_value=sources), patch(
                   "rec08_economic_comparison_model.comparison_basket",
                   return_value=basket):
            result = project_itinerary_intercity({"base_city": "colmar"}, ["paris"])
        visit = result["cities"]["colmar"]["intercity"]["visits"][0]
        self.assertEqual(visit["outbound_references"], [historical])
        self.assertEqual(visit["inbound_references"], [])

    def test_annual_card_is_fixed_and_individual(self):
        from datetime import date
        from data26b1_fare_reference_model import _validate_regional_products
        row = dict(id="synthetic_annual_card", name="Synthetic card",
                   operator="SNCF", source_url="https://www.ter.sncf.com/grand-est/tarifs-cartes/cartes-reduction/carte-fluo",
                   additional_source_urls=[], checked_at="2026-12-20",
                   amount_minor=3000, currency="EUR", price_kind="fixed",
                   price_unit="person_year", group_min=1, group_max=1,
                   couple_use="individual_ticket", fare_class="both",
                   validity="One year", geography="Synthetic scope",
                   modes=["rail"], reservations=None,
                   conditions="Synthetic discount card fixture",
                   valid_for_2027=False)
        checked = date(2026, 12, 20)
        _validate_regional_products([row], checked)
        for changes in (
            dict(price_kind="from"),
            dict(couple_use="group_allowed", group_min=2, group_max=2),
            dict(couple_use="unknown", group_min=None, group_max=None),
            dict(amount_minor=0),
            dict(valid_for_2027=True),
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                _validate_regional_products([dict(row, **changes)], checked)

    def test_annual_card_is_not_a_trip_price_option(self):
        from log01d_fare_planning_model import regional_price_options
        card = dict(id="synthetic_card", amount_minor=3000, currency="EUR",
                    price_kind="fixed", price_unit="person_year",
                    couple_use="individual_ticket", group_min=1, group_max=1,
                    source_url="https://www.ter.sncf.com/grand-est/tarifs-cartes/cartes-reduction/carte-fluo",
                    valid_for_2027=False)
        self.assertEqual(regional_price_options([card]), [])

    def test_published_range_catalog_and_negative_cases(self):
        from datetime import date
        from data26b1_fare_reference_model import (
            load_fare_references, validate_fin18_published_ranges)
        data = load_fare_references()
        rows = data["fin18_published_fare_ranges"]
        self.assertEqual(len(rows), 40)
        self.assertEqual(len({(r["origin_uic"], r["destination_uic"]) for r in rows}), 37)
        self.assertEqual(sum(r["operator"] == "OUIGO" for r in rows), 6)
        checked = date.fromisoformat(data["checked_at"])
        row = rows[0]
        for changes in (dict(origin_uic="87184002"), dict(amount_min_minor=99999),
                        dict(amount_max_minor=0), dict(valid_for_2027=True),
                        dict(passengers=True), dict(valid_until="2027-12-31"),
                        dict(source_sha256="unverified"), dict(fare_profile="Promo")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_fin18_published_ranges([dict(row, **changes)], checked)
        with self.assertRaises(ValueError):
            validate_fin18_published_ranges([row, row], checked)

    def test_published_ranges_stay_out_of_scalar_prices_and_official_projection(self):
        from data26b1_fare_reference_model import load_fare_references
        from log01d_fare_planning_model import (
            directed_fare_references, project_fare_planning, published_fin18_range_index)
        from rec08_economic_comparison_model import _rail
        data = load_fare_references()
        rows = data["fin18_published_fare_ranges"]
        row = next(r for r in rows if r["origin_id"] == "colmar"
                   and r["destination_uic"] == "87113001")
        sources = {"fares": {"checked_at": data["checked_at"],
                             "fin18_published_fare_ranges": [row]},
                   "rail_quotes": {"records": []}}
        index = published_fin18_range_index(sources)
        ref = index[("colmar", "paris")][0]
        self.assertEqual(ref["couple_range_eur"], [51.0, 258.0])
        self.assertFalse(ref["service_compatibility_verified"])
        self.assertFalse(ref["included_in_budget"])
        self.assertNotIn(("paris", "colmar"), index)
        result = directed_fare_references([("colmar", "paris"), ("paris", "colmar")],
                                          sources=sources)
        self.assertEqual(result[("colmar", "paris")]["references"], [])
        self.assertEqual(result[("colmar", "paris")]["published_normal_ranges"], [ref])
        self.assertNotIn("published_normal_ranges", result[("paris", "colmar")])
        basket = {"visits": [{"destination_id": "paris", "kind": "hypothetical_one_visit"}]}
        comparison = _rail("colmar", basket, set(), sources)
        official = _rail("colmar", basket, set(), sources, include_fin18=False)
        visit = comparison["visits"][0]
        self.assertEqual(visit["published_normal_ranges"], {"outbound": [ref], "inbound": []})
        self.assertNotIn("published_normal_ranges", official["visits"][0])
        def project(rail):
            return project_fare_planning({"base_ids": ["colmar"],
                "cities": {"colmar": {"intercity": rail}}})["cities"]["colmar"]
        comp = project(comparison)
        baseline = project(official)
        self.assertIsNone(comp["visits"]["paris"]["two_direction_eur"])
        self.assertEqual(comp["visits"]["paris"].pop("published_normal_ranges"),
                         {"outbound": [ref], "inbound": []})
        self.assertEqual(comp, baseline)
        self.assertEqual(comparison["documented_expense_range_brl"],
                         official["documented_expense_range_brl"])

    def test_published_range_station_and_operator_alternatives_not_collapsed(self):
        from data26b1_fare_reference_model import load_fare_references
        from log01d_fare_planning_model import published_fin18_range_index
        index = published_fin18_range_index({"fares": load_fare_references()})
        self.assertEqual({r["destination_uic"] for r in index[("colmar", "paris")]},
                         {"87113001", "87686006"})
        self.assertEqual({r["operator"] for r in index[("metz", "strasbourg")]},
                         {"TGV INOUI", "OUIGO"})
        self.assertTrue(all(r["requires_feeder_confirmation"]
                            for r in index[("colmar", "belfort")]))
        rows = [{"outbound": {"references": [], "published_normal_ranges": [1]},
                 "inbound": {"references": [], "published_normal_ranges": [2]}}]
        self.assertEqual(audit.summarize(rows)["bilateral"], 0)
        self.assertEqual(audit.summarize(rows, evidence_key="published_normal_ranges")["bilateral"], 1)

    def test_fin18_regional_candidates_are_research_only_not_fares(self):
        from data26b1_fare_reference_model import load_fare_references
        from log01d_fare_planning_model import (
            corridor_candidates, project_fare_planning, regional_price_options)
        catalog = load_fare_references()
        products = catalog["regional_products"]
        corridors = catalog["fin18_regional_corridors"]
        options = regional_price_options(products)
        expected = {
            ("colmar", "riquewihr"): {"alsa_group_alsace", "alsa_group_department", "fluo_car_group_day_2027"},
            ("rouffach", "colmar"): {"fluo_car_group_day_2027"},
            ("rouffach", "riquewihr"): {"fluo_car_group_day_2027"},
            ("selestat", "riquewihr"): {"alsa_group_alsace", "alsa_group_department"},
            ("selestat", "haut_koenigsbourg"): {"alsa_group_alsace", "alsa_group_department"},
            ("colmar", "freiburg"): {"rvf_regio_elsass_single", "rvf_regio_elsass_group"},
            ("rouffach", "freiburg"): {"rvf_regio_elsass_single", "rvf_regio_elsass_group"},
        }
        for (base, dest), ids in expected.items():
            with self.subTest(base=base, dest=dest):
                self.assertEqual(set(corridor_candidates(base, dest, options,
                                                         fin18_corridors=corridors)), ids)
                self.assertEqual(corridor_candidates(base, dest, options), [])
                self.assertEqual(corridor_candidates(base, dest, options,
                    fin18_corridors=corridors, itinerary=True), [])
                row = {"destination_id": dest, "local": False,
                       "visit": {"kind": "hypothetical_one_visit"},
                       "outbound_references": [], "inbound_references": [],
                       "legacy_outbound": [], "legacy_inbound": []}
                projection = {"base_ids": [base], "regional_products": products,
                              "cities": {base: {"intercity": {"visits": [row]}}}}
                historical = project_fare_planning(projection)["cities"][base]["visits"][dest]
                self.assertEqual(historical["regional_candidates"], [])
                projection["fin18_regional_corridors"] = corridors
                research = project_fare_planning(projection)["cities"][base]["visits"][dest]
                official = project_fare_planning(projection, financial_metadata=True)
                self.assertEqual(set(research["regional_candidates"]), ids)
                self.assertIsNone(research["two_direction_eur"])
                self.assertEqual(official["cities"][base]["visits"][dest]["regional_candidates"], [])
        self.assertEqual(corridor_candidates("strasbourg", "riquewihr", options,
                                             fin18_corridors=corridors), [])
        car = next(p for p in options if p["id"] == "fluo_car_group_day_2027")
        self.assertEqual(car["couple_amount"], 15.0)
        self.assertEqual(car["modes"], ["bus"])
        self.assertFalse(car["valid_for_2027"])
        from data26b1_fare_reference_model import official_source, official_regional_product_source
        self.assertFalse(official_source(car["source_url"]))
        self.assertTrue(official_regional_product_source(car["source_url"]))
        self.assertFalse(official_regional_product_source("https://www.fluo.grandest.fr/"))
        self.assertFalse(official_regional_product_source("https://example.org/cars-fluo/"))
        self.assertEqual(regional_price_options([dict(car, source_url="https://example.org/cars-fluo/")]), [])


    def test_fin18_basel_pass_alternatives_preserve_currency_and_scope(self):
        from data26b1_fare_reference_model import load_fare_references
        from log01d_fare_planning_model import corridor_candidates, regional_price_options
        catalog = load_fare_references()
        corridors = catalog["fin18_regional_corridors"]
        options = regional_price_options(catalog["regional_products"])
        by_id = {p["id"]: p for p in options}
        for ident, expected_currency, expected_amount in (
            ("tri_regio_mini_tnw", "CHF", 25.40),
            ("tri_regio_full_tnw", "CHF", 53.00),
            ("tri_regio_mini_ter", "EUR", 21.40),
            ("tri_regio_full_ter", "EUR", 44.60),
        ):
            self.assertEqual(by_id[ident]["currency"], expected_currency)
            self.assertEqual(by_id[ident]["couple_amount"], expected_amount)
            self.assertFalse(by_id[ident]["valid_for_2027"])
        def candidates(base, dest, **kwargs):
            return set(corridor_candidates(base, dest, options, **kwargs))
        group = {"fluo_group_weekend", "alsa_group_alsace"}
        full = {"tri_regio_full_tnw", "tri_regio_full_ter"}
        mini = {"tri_regio_mini_tnw", "tri_regio_mini_ter"}
        self.assertEqual(candidates("saint_louis", "basel", fin18_corridors=corridors),
                         group | full | mini)
        self.assertEqual(candidates("mulhouse", "basel", fin18_corridors=corridors),
                         group | full)
        self.assertEqual(candidates("colmar", "basel", fin18_corridors=corridors), group)
        self.assertEqual(candidates("metz", "basel", fin18_corridors=corridors),
                         {"fluo_group_weekend"})
        self.assertEqual(candidates("thionville", "basel", fin18_corridors=corridors),
                         {"fluo_group_weekend"})
        self.assertEqual(candidates("belfort", "basel", fin18_corridors=corridors), set())
        self.assertEqual(candidates("chatenois", "basel", fin18_corridors=corridors), set())
        self.assertEqual(candidates("strasbourg", "paris", fin18_corridors=corridors),
                         {"fluo_group_weekend"})
        self.assertEqual(candidates("mulhouse", "paris", fin18_corridors=corridors),
                         {"fluo_group_weekend"})
        self.assertEqual(candidates("colmar", "paris", fin18_corridors=corridors),
                         {"fluo_group_weekend"})
        self.assertEqual(candidates("chatenois", "paris", fin18_corridors=corridors), set())
        self.assertEqual(candidates("belfort", "paris", fin18_corridors=corridors), set())
        self.assertEqual(candidates("saint_louis", "basel"), set())
        self.assertEqual(candidates("mulhouse", "basel", itinerary=True,
                                    fin18_corridors=corridors), group)


    def test_fin18_weekend_batch_uses_existing_fluo_evidence_without_inventing_scalar(self):
        from data26b1_fare_reference_model import load_fare_references
        from log01d_fare_planning_model import corridor_candidates, regional_price_options
        catalog = load_fare_references()
        products = regional_price_options(catalog["regional_products"])
        corridors = catalog["fin18_regional_corridors"]
        rows = {(r["base_id"], r["destination_id"]): r["product_ids"] for r in corridors}
        fluo = {(r["origin_id"], r["destination_id"])
                for section in ("fin18_ter_regular_directions", "references",
                                "additional_directional_references", "fin18_calendar_references")
                for r in catalog[section]
                if r.get("commercial_brand") == "Fluo" and (r.get("amount_minor") or 0) > 0}
        domestic = [
            ("colmar", "obernai"), ("colmar", "strasbourg"), ("selestat", "colmar"),
            ("selestat", "obernai"), ("selestat", "strasbourg"), ("strasbourg", "colmar"),
            ("strasbourg", "obernai"), ("mulhouse", "colmar"), ("mulhouse", "obernai"),
            ("mulhouse", "strasbourg"), ("metz", "colmar"), ("metz", "obernai"),
            ("metz", "strasbourg"), ("saverne", "colmar"), ("saverne", "obernai"),
            ("saverne", "strasbourg"), ("saint_louis", "colmar"), ("saint_louis", "obernai"),
            ("saint_louis", "strasbourg"), ("benfeld", "colmar"), ("benfeld", "strasbourg"),
            ("brumath", "colmar"), ("brumath", "obernai"), ("brumath", "strasbourg"),
            ("rouffach", "obernai"), ("rouffach", "strasbourg"), ("barr", "colmar"),
            ("barr", "obernai"), ("barr", "strasbourg"), ("haguenau", "colmar"),
            ("haguenau", "obernai"), ("haguenau", "strasbourg"), ("thionville", "colmar"),
            ("thionville", "obernai"), ("thionville", "strasbourg"),
        ]
        paris_feeders = [
            "colmar", "selestat", "metz", "saverne", "saint_louis",
            "benfeld", "brumath", "rouffach", "barr", "haguenau", "thionville",
        ]
        self.assertEqual(len(domestic), 35)
        self.assertEqual(len(paris_feeders), 11)
        for base, dest in domestic + [(base, "paris") for base in paris_feeders]:
            with self.subTest(base=base, destination=dest):
                feeder = "strasbourg" if dest == "paris" else dest
                self.assertIn((base, feeder), fluo)
                self.assertIn((feeder, base), fluo)
                self.assertEqual(rows[(base, dest)], ["fluo_group_weekend"])
                self.assertEqual(corridor_candidates(base, dest, products,
                                 fin18_corridors=corridors), ["fluo_group_weekend"])
                # Existing selected-itinerary special rule for Sélestat–Obernai
                # remains unchanged; all other new candidates are research-only.
                if (base, dest) != ("selestat", "obernai"):
                    self.assertEqual(corridor_candidates(base, dest, products,
                                     fin18_corridors=corridors, itinerary=True), [])

    def test_fin18_regional_corridor_contract_rejects_unknown_and_duplicate(self):
        from data26b1_fare_reference_model import (
            load_fare_references, validate_fin18_regional_corridors)
        data = load_fare_references()
        rows, products = data["fin18_regional_corridors"], data["regional_products"]
        self.assertEqual(len(rows), 69)
        validate_fin18_regional_corridors(rows, products)
        validate_fin18_regional_corridors([], products)
        row = rows[0]
        for changes in (dict(base_id="belfort"), dict(destination_id="london"),
                        dict(destination_id="colmar"),
                        dict(product_ids=["unknown"]), dict(product_ids=[]),
                        dict(product_ids=["alsa_group_alsace", "alsa_group_alsace"])):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_fin18_regional_corridors([dict(row, **changes)], products)
        with self.assertRaises(ValueError):
            validate_fin18_regional_corridors([row, row], products)

    def test_surface_fares_are_mode_and_market_specific(self):
        from datetime import date
        from data26b1_fare_reference_model import (
            load_fare_references, validate_fin18_surface_fares)
        from log01d_fare_planning_model import directed_fare_references
        catalog = load_fare_references()
        fares = catalog["fin18_surface_fares"]
        self.assertEqual(len(fares), 12)
        checked = date.fromisoformat(catalog["checked_at"])
        validate_fin18_surface_fares(fares, checked)
        tram = next(r for r in fares if r["line"] == "3")
        for changes in (
            dict(mode="rail"), dict(origin_stop="Basel SBB"),
            dict(currency="USD"), dict(purchase_market="DE"),
            dict(valid_for_2027=True), dict(amount_minor=0),
            dict(route_source_url="https://example.org/"),
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_fin18_surface_fares([dict(tram, **changes)], checked)
        with self.assertRaises(ValueError):
            validate_fin18_surface_fares([tram, tram], checked)
        sources = {"fares": {"checked_at": catalog["checked_at"],
                            "fin18_surface_fares": fares}, "rail_quotes": {"records": []}}
        keys = [("saint_louis", "basel"), ("basel", "saint_louis"),
                ("colmar", "riquewihr"), ("riquewihr", "colmar"), ("metz", "basel")]
        result = directed_fare_references(keys, sources=sources)
        for key in keys[:2]:
            refs = result[key]["published_surface_fares"]
            self.assertEqual({(r["purchase_market"], r["currency"], r["couple_amount"])
                              for r in refs}, {("FR", "EUR", 7.60), ("CH", "CHF", 7.20)})
            self.assertTrue(all(r["mode"] == "tram" and not r["included_in_budget"]
                                and not r["service_compatibility_verified"] for r in refs))
            self.assertEqual(result[key]["references"], [])
        for key in keys[2:4]:
            self.assertEqual(result[key]["published_surface_fares"][0]["couple_amount"], 8.0)
            self.assertEqual(result[key]["references"], [])
        self.assertNotIn("published_surface_fares", result[keys[-1]])
        report = audit.measure()
        self.assertEqual(report["published_surface_presence"]["bilateral"], 5)
        self.assertEqual(report["published_surface_presence"]["unilateral"], 0)

    def test_composed_network_ticket_keeps_connections_and_free_legs_separate(self):
        from datetime import date
        from data26b1_fare_reference_model import (
            load_fare_references, validate_fin18_surface_connections)
        from log01d_fare_planning_model import directed_fare_references
        catalog = load_fare_references()
        rows = catalog["fin18_surface_connections"]
        self.assertEqual(len(rows), 12)
        checked = date.fromisoformat(catalog["checked_at"])
        validate_fin18_surface_connections(rows, checked)
        vianden = next(r for r in rows if r["origin_id"] == "thionville")
        for changes in (
            dict(segments=vianden["segments"][:-1]),
            dict(segments=list(reversed(vianden["segments"]))),
            dict(free_domestic_source_url=None), dict(amount_minor=0),
            dict(valid_for_2027=True), dict(origin_id="metz"),
            dict(fare_kind="calendar_from"),
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_fin18_surface_connections([dict(vianden, **changes)], checked)
        with self.assertRaises(ValueError):
            validate_fin18_surface_connections([vianden, vianden], checked)
        reverse = next(r for r in rows if r["origin_id"] == "riquewihr"
                       and r["destination_id"] == "rouffach")
        self.assertEqual(reverse["segments"][0]["source_url"],
                         "https://services.fluo.grandest.fr/fr/schedules/line/30671")
        wrong = dict(reverse, segments=[dict(reverse["segments"][0], source_url=
                    "https://services.fluo.grandest.fr/en/schedules/line/30671?direction=RETURN"),
                    reverse["segments"][1]])
        with self.assertRaises(ValueError):
            validate_fin18_surface_connections([wrong], checked)
        castle = next(r for r in rows if r["origin_id"] == "chatenois")
        self.assertEqual([s["line"] for s in castle["segments"]], ["510", "500"])
        with self.assertRaises(ValueError):
            validate_fin18_surface_connections([dict(castle, amount_minor=600)], checked)
        sources = {"fares": {"checked_at": catalog["checked_at"],
                            "fin18_surface_connections": rows}, "rail_quotes": {"records": []}}
        keys = [(r["origin_id"], r["destination_id"]) for r in rows]
        keys.append(("metz", "vianden"))
        result = directed_fare_references(keys, sources=sources)
        for key in keys[:-1]:
            ref = result[key]["published_surface_connections"][0]
            self.assertEqual(ref["couple_amount"], 7.0 if "brumath" in key else
                             8.0 if "rouffach" in key else 6.0)
            self.assertFalse(ref["included_in_budget"])
            self.assertFalse(ref["service_compatibility_verified"])
            self.assertEqual(result[key]["references"], [])
            self.assertNotIn("published_surface_fares", result[key])
        self.assertNotIn("published_surface_connections", result[keys[-1]])
        report = audit.measure()
        self.assertEqual(report["published_connection_presence"]["bilateral"], 6)
        self.assertEqual(report["published_connection_presence"]["unilateral"], 0)
        self.assertEqual(report["published_surface_presence"]["bilateral"], 5)

    def test_ter_normal_two_adult_offers_keep_observed_units(self):
        from datetime import date
        from data26b1_fare_reference_model import (
            load_fare_references, validate_fin18_ter_regular_directions)
        from log01d_fare_planning_model import directed_fare_references
        catalog = load_fare_references()
        rows = catalog["fin18_ter_regular_directions"]
        self.assertEqual(len(rows), 81)
        checked = date.fromisoformat(catalog["checked_at"])
        validate_fin18_ter_regular_directions(rows, checked)
        source = {"fares": {"checked_at": catalog["checked_at"],
                            "fin18_ter_regular_directions": rows}, "rail_quotes": {"records": []}}
        expected = {("rouffach", "colmar"): 7.80, ("barr", "colmar"): 20.80, ("benfeld", "colmar"): 20.40,
                    ("brumath", "colmar"): 38.20, ("haguenau", "colmar"): 44.00,
                    ("colmar", "obernai"): 23.20, ("barr", "obernai"): 6.40,
                    ("selestat", "obernai"): 13.20, ("rouffach", "strasbourg"): 36.00,
                    ("saverne", "colmar"): 49.40, ("brumath", "obernai"): 23.60,
                    ("colmar", "belfort"): 40.80, ("belfort", "colmar"): 40.80,
                    ("haguenau", "obernai"): 30.00, ("saint_louis", "belfort"): 35.60,
                    ("rouffach", "obernai"): 28.00, ("selestat", "belfort"): 50.20,
                    ("saverne", "obernai"): 34.40, ("rouffach", "belfort"): 36.20,
                    ("mulhouse", "obernai"): 39.20, ("benfeld", "belfort"): 55.80,
                    ("saint_louis", "obernai"): 50.40, ("saverne", "belfort"): 79.80,
                    ("barr", "belfort"): 56.20,
                    ("haguenau", "belfort"): 76.60,
                    ("brumath", "belfort"): 71.80,
                    ("saint_louis", "colmar"): 32.60,
                    ("metz", "obernai"): 76.00, ("belfort", "obernai"): 58.40,
                    ("thionville", "colmar"): 96.20, ("metz", "belfort"): 114.80,
                    ("thionville", "obernai"): 85.00,
                    ("belfort", "basel"): 38.20, ("thionville", "basel"): 118.80,
                    ("selestat", "basel"): 43.40, ("benfeld", "basel"): 50.40,
                    ("brumath", "basel"): 67.20, ("rouffach", "basel"): 30.40,
                    ("saverne", "basel"): 75.40, ("barr", "basel"): 50.80,
                    ("haguenau", "basel"): 72.00}
        directional_expected = {key: amount for (a,b), amount in expected.items()
                                for key in ((a,b),(b,a))}
        pairs = {(r["origin_id"], r["destination_id"]) for r in rows}
        self.assertEqual(pairs, set(directional_expected))
        self.assertEqual(len(pairs), 80)
        result = directed_fare_references(pairs, sources=source)
        for key in pairs:
            refs = result[key]["references"]
            expected_amounts = {directional_expected[key]}
            if key == ("colmar", "obernai"):
                expected_amounts.add(41.80)
            self.assertEqual({ref["couple_amount"] for ref in refs}, expected_amounts)
            for ref in refs:
                self.assertEqual(ref["original_passengers"], 2)
                self.assertEqual(ref["basis"], "observed_regular")
                self.assertTrue(ref["through_ticket"])
                self.assertFalse(ref["included_in_budget"])
                self.assertFalse(ref["service_compatibility_verified"])
                self.assertFalse(ref["valid_for_2027"])
        for changes in (dict(passengers=1), dict(amount_minor=1040),
                        dict(fare_profile="P'tits prix"), dict(currency="CHF"),
                        dict(through_ticket=False), dict(valid_for_2027=True),
                        dict(discount_eligibility="card"), dict(origin_station="Paris"),
                        dict(source_url="https://www.ter.sncf.com/grand-est"),
                        dict(service_ids=[]), dict(arrival_local="01:00")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_fin18_ter_regular_directions([dict(rows[0], **changes)], checked)
        with self.assertRaises(ValueError):
            validate_fin18_ter_regular_directions([rows[0], rows[0]], checked)
        report = audit.measure()
        scoped = {(r["base"], r["destination"]): r for r in report["rows"]}
        for key in expected:
            row = scoped[key]
            self.assertEqual(row["documentary_status"], "rail_bilateral")
            for direction in ("outbound", "inbound"):
                self.assertTrue(any(r["basis"] == "observed_regular"
                                    for r in row[direction]["references"]))
