"""DATA53 exact source-row review and independent directions."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_data52_crossfeed import validate_crossfeed
from rec06_data53_crossfeed import CAPTURES, CONNECTIONS

EXPECTED = {
    ("bruges_be", "colmar"): (460, 2),
    ("bruges_be", "metz"): (344, 2),
    ("oeschinen", "mulhouse"): (209, 2),
    ("oeschinen", "colmar"): (230, 2),
    ("oeschinen", "strasbourg"): (265, 2),
    ("oeschinen", "metz"): (347, 3),
    ("wengen", "colmar"): (293, 3),
    ("lauterbrunnen", "metz"): (390, 4),
}


class Data53CrossfeedTest(TestCase):
    def test_documentary_sunday_returns(self):
        rows = load_rec06()["by_pair"]
        for pair, (minutes, changes) in EXPECTED.items():
            with self.subTest(pair=pair):
                row = rows[pair]
                detail = composed_rail_detail(row)
                self.assertEqual(row["duration_min"], minutes)
                self.assertEqual(row["service_sample"]["transfers"], changes)
                self.assertEqual(len(detail["legs"]), changes+1)
                self.assertFalse(row["return_verified"] or row["valid_for_2027"])
                self.assertFalse(detail["operation_verified"] or detail["independent_crosscheck"])
                self.assertIsNone(row["price_range_eur"])
                self.assertTrue(all(c["wait_min"] >= 20 for c in detail["connections"]))
                if pair[0] == "oeschinen":
                    self.assertEqual(row["origin_station"], "Kandersteg")
                    self.assertIn("não o lago", row["notes"])

    def test_reject_mutated_evidence(self):
        row = load_rec06()["by_pair"]["oeschinen", "mulhouse"]
        for field, value in (("duration_min", 208), ("return_verified", True),
                             ("valid_for_2027", True), ("origin_station", "Oeschinensee"),
                             ("service_date", "2026-12-19"), ("destination_id", "metz")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_crossfeed({**row, field: value})
        for field, value in (("calendar", ("TA", "20261213", "20271211", "1111110", ())),
                             ("artifact_id", 0), ("route_type", "3"),
                             ("origin", ("ch:1:sloid:7475:0:384658", 13, "15:14", "1", "0"))):
            with self.subTest(field=field), patch.dict(CAPTURES, {
                "re4274": {**CAPTURES["re4274"], field: value}}), self.assertRaises(ValueError):
                validate_crossfeed(row)
        with patch.dict(CONNECTIONS, {("re4274", "ic978"): ("Spiez", "spiez", 39, None)}):
            with self.assertRaises(ValueError):
                validate_crossfeed(row)

    def test_rack_type_is_exact_not_general_allowlist(self):
        rows = load_rec06()["by_pair"]
        with patch.dict(CAPTURES, {"re4274": {**CAPTURES["re4274"], "route_type": "116"}}):
            with self.assertRaises(ValueError):
                validate_crossfeed(rows["oeschinen", "mulhouse"])
        with patch.dict(CAPTURES, {"rack366": {**CAPTURES["rack366"], "trip_id": "unreviewed"}}):
            with self.assertRaises(ValueError):
                validate_crossfeed(rows["wengen", "colmar"])

    def test_belgian_calendar_and_transfer_boundaries(self):
        rows = load_rec06()["by_pair"]
        for pair, expected, departure in (
                (("bruges_be", "colmar"), [69, 44], "11:11"),
                (("bruges_be", "metz"), [24, 22], "15:11")):
            row = rows[pair]
            detail = composed_rail_detail(row)
            self.assertEqual([c["wait_min"] for c in detail["connections"]], expected)
            self.assertEqual(row["service_sample"]["departure_local"], departure)
        early = rows["bruges_be", "colmar"]
        self.assertIn("Saída antecipada pela manhã", early["notes"])
        with patch.dict(CONNECTIONS, {("ic2810", "tgv9874_be"): ("Bruxelles-Midi", "brussels", 70, None)}):
            with self.assertRaises(ValueError):
                validate_crossfeed(early)
        with patch.dict(CAPTURES, {"ic2810": {**CAPTURES["ic2810"],
                "calendar": ("gc:nmbssncb:015103", "20261207", "20270930", "0000000", ())}}):
            with self.assertRaises(ValueError):
                validate_crossfeed(early)
        with patch.dict(CAPTURES, {"ic2810": {**CAPTURES["ic2810"], "artifact_id": 16455737633}}):
            with self.assertRaises(ValueError):
                validate_crossfeed(early)


    def test_practical_projection_and_visible_caveats(self):
        from practical_trip_comparison_model import direction
        from practical_trip_comparison_ui import _direction_html, _render_rail_composition
        rows = load_rec06()["by_pair"]
        def project(pair, role="inbound"):
            row=rows[pair]
            ref={"origin_id":pair[0], "destination_id":pair[1], "status":"indicative",
                 "minutes":row["duration_min"], "source_url":row["source_url"],
                 "origin_station":row["origin_station"], "destination_station":row["destination_station"],
                 "duration_kind":row["duration_kind"], "service_date":row["service_date"],
                 "mode":"rail", "scope":"station_named_in_route_page",
                 "family":"rec06_rail", "kind":row["kind"]}
            return direction(ref,row,role=role)
        early=project(("bruges_be","colmar"))
        late=project(("bruges_be","metz"))
        self.assertIn("morning_return_sample",early["alerts"])
        self.assertNotIn("morning_return_sample",project(("bruges_be","colmar"),"outbound")["alerts"])
        self.assertNotIn("morning_return_sample",late["alerts"])
        self.assertIn("11:11",_direction_html(early,"inbound"))
        self.assertIn("amostra matinal",_direction_html(early,"inbound"))
        self.assertNotIn("amostra matinal",_direction_html(late,"inbound"))
        for pair, role in ((("colmar","oeschinen"),"outbound"), (("oeschinen","colmar"),"inbound")):
            selected=project(pair,role)
            self.assertIn("kandersteg_station_not_lake",selected["alerts"])
            self.assertIn("não o lago",_direction_html(selected,role))
        self.assertEqual(early["details"]["sample_arrival"],"18:51")
        self.assertFalse(early["operational_return_verified"])
        with patch("practical_trip_comparison_ui.st") as st:
            seen={rows["bruges_be","colmar"]["source_url"]}
            _render_rail_composition(early["details"]["rail_composition"],"Colmar",seen)
            captions=" ".join(str(c) for c in st.caption.call_args_list)
            self.assertIn("TGV INOUI 9874",captions)
            self.assertIn("Espera: 69 min",captions)
            self.assertIn("sem confirmação para 2027",captions)
            self.assertEqual(len(seen),2)
