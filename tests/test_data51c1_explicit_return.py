"""Explicit return role is not a reversal or weaker admission gate."""
import unittest
from copy import deepcopy

from rec06_base_research_model import validate_research, directed_route_scope
from rec12c_grouped_outings_model import recover_directed_references


def reviewed_return():
    # Synthetic, never a production observation or a claim about a real train.
    selected={"provider":"synthetic_operator","source_url":"https://example.org/return",
        "origin_station":"Paris synthetic station","destination_station":"Kehl synthetic station",
        "mode":"rail","duration_kind":"dated_service","endpoint_status":"named_endpoints",
        "capture_origin":"current_page","feed_relation":"operator","duration_min":180,
        "average_min":None,"service_date":"2026-12-06","checked_at":"2026-12-07",
        "service_id":"test-service","departure_local":"17:00","arrival_local":"20:00","transfers":0}
    other={**selected,"provider":"synthetic_secondary","source_url":"https://example.net/return",
           "feed_relation":"same_operator_feed"}
    return {"base_id":"paris","destination_id":"kehl","direction_scope":"destination_to_base",
        "mode":"rail","kind":"official_dated_rail_service","duration_kind":"service_duration",
        "duration_min":180,"average_min":None,"source_url":selected["source_url"],
        "checked_at":"2026-12-07","service_date":"2026-12-06",
        "origin_station":selected["origin_station"],"destination_station":selected["destination_station"],
        "notes":"Synthetic reviewed service.","valid_for_2027":False,"return_verified":False,
        "price_range_eur":None,"service_sample":{"date":"2026-12-06","duration_min":180,
            "departure_local":"17:00","arrival_local":"20:00","transfers":0},
        "source_crosscheck":{"status":"corroborated","checked_at":"2026-12-07",
            "agreement_kind":"exact_dated_service","concordance":"same_duration_shared_operator_feed",
            "observations":[selected,other]}}


def payload(*rows):
    return {"schema_version":1,"scope":"rec06_directional_base_research",
        "checked_at":"2026-12-07","routes":list(rows),"housing":[],"urban":[]}


class ExplicitReturnTests(unittest.TestCase):
    def test_catalog_role_is_explicit_and_preserves_forward(self):
        row=reviewed_return()
        data=payload(row)
        before=deepcopy(data)
        overlay=validate_research(data)
        self.assertEqual(data,before)
        self.assertEqual(overlay["by_pair"],{("paris","kehl"):row})
        self.assertNotIn(("kehl","paris"),overlay["by_pair"])
        self.assertEqual(directed_route_scope("kehl","paris",{"kehl"},{"paris"}),"base_to_destination")
        self.assertIsNone(directed_route_scope("luxembourg","luxembourg_city",{"luxembourg"},{"luxembourg_city"}))

    def test_recovered_reference_reaches_exact_direction(self):
        overlay=validate_research(payload(reviewed_return()))
        pairs={("paris","kehl"),("kehl","paris")}
        options={"rec06_overlay":overlay}
        empty={"by_pair":{}}
        before=recover_directed_references(pairs,rail=empty,exploration={"routes":[]},
                                            projection_options={"rec06_overlay":{"by_pair":{}}})
        after=recover_directed_references(pairs,rail=empty,exploration={"routes":[]},projection_options=options)
        observed=after[("paris","kehl")]
        self.assertEqual(observed["status"],"recovered_reference")
        self.assertTrue(observed["projection_qualified"])
        self.assertFalse(observed["rec11_assessed"] or observed["return_verified"] or observed["valid_for_2027"])
        self.assertEqual(observed["duration_kind"],"service_duration")
        self.assertEqual(observed["minutes"],180)
        self.assertEqual(after[("kehl","paris")],before[("kehl","paris")])

    def test_rejects_unreviewed_unknown_reversed_or_mismatched_evidence(self):
        for changes in ({"direction_scope":"base_to_destination"},{"base_id":"fake"},
                        {"destination_id":"fake"},{"return_verified":True},{"valid_for_2027":True},
                        {"price_range_eur":[10,20]},{"source_crosscheck":None},
                        {"service_sample":None},{"kind":"secondary_rail_summary","duration_kind":"published_route_minimum"}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                validate_research(payload({**reviewed_return(),**changes}))
        row=reviewed_return()
        row["service_sample"].update(departure_local="18:00",arrival_local="21:00")
        with self.assertRaises(ValueError):
            validate_research(payload(row))
        # A fully matched but non-direct sample is still ineligible under
        # the existing exact service contract. Multi-leg returns need a
        # reviewed composition, never a crosschecked aggregate.
        row=reviewed_return()
        row["service_sample"]["transfers"]=1
        for observation in row["source_crosscheck"]["observations"]:
            observation["transfers"]=1
        with self.assertRaisesRegex(ValueError,"complete direct service"):
            validate_research(payload(row))
        row=reviewed_return()
        with self.assertRaises(ValueError):
            validate_research(payload(row,deepcopy(row)))
