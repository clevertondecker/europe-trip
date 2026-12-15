"""DATA40C: dated evidence, preservation and real full-catalog coverage delta."""
import json
import unittest
from datetime import date, time

from rec06_base_research_model import validate_research, rec06_duration_label, _validate_connection_review
from copy import deepcopy
from tools.audit_rec11_evidence import read
from test_data37_reconciliation import projection_context, totals
from test_data39_documentary_recovery import pair_sets
from trip01_supplemental_discovery import build_exploration_discovery


def minute(clock):
    t = time.fromisoformat(clock)
    return t.hour * 60 + t.minute


class Data40cLowCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = read("data40c_low_coverage_2026_12.json")
        cls.old = validate_research(read(cls.audit["baseline_snapshot"]))
        cls.live = validate_research(read("data40c_rec06_snapshot_2026_12.json"))
        cls.additions = {(a["row"]["base_id"], a["row"]["destination_id"]): a
                         for a in cls.audit["additions"]}

    def test_evidence_and_preservation(self):
        self.assertEqual(len(self.additions), len(self.audit["additions"]))
        self.assertFalse(set(self.additions) & set(self.old["by_pair"]))
        self.assertEqual(set(self.live["by_pair"]) - set(self.old["by_pair"]), set(self.additions))
        self.assertEqual({k: v for k, v in self.live["by_pair"].items() if k not in self.additions},
                         self.old["by_pair"])
        for field in ("housing", "urban"):
            self.assertEqual(self.live[field], self.old[field])
        for key, evidence in self.additions.items():
            with self.subTest(pair=key):
                row = self.live["by_pair"][key]
                self.assertEqual(row, evidence["row"])
                self.assertIn(key[0], self.audit["target_bases"])
                if row["kind"] == "secondary_complete_option":
                    self.assertEqual(row["mode"], "multimodal")
                    self.assertEqual(row["duration_kind"], "published_option_duration")
                    self.assertIsNone(row["service_date"])
                    self.assertIsNone(row["service_sample"])
                    self.assertIsNone(row["average_min"])
                    self.assertFalse(row["return_verified"] or row["valid_for_2027"])
                    self.assertIsNone(row["price_range_eur"])
                    if "published_interstation_option" in evidence:
                        option = evidence["published_interstation_option"]
                        self.assertFalse(option["urban_service_timed"])
                        self.assertGreaterEqual(date.fromisoformat(option["table_date"]), date.fromisoformat(row["checked_at"]))
                        self.assertEqual(option["admission_margin_min"], 30)
                        self.assertEqual(option["minimum_same_station_wait_min"], 15)
                        self.assertEqual(option["admission_margin_basis"], "editorial_not_operator_guarantee")
                        self.assertEqual(row["connection_review"]["status"], "estimated_interstation_transfer")
                        legs, connections = option["legs"], option["connections"]
                        self.assertEqual(len(connections), len(legs) - 1)
                        self.assertEqual((legs[0][1], legs[-1][3]), (row["origin_station"], row["destination_station"]))
                        self.assertTrue(all(l[0] and minute(l[4]) > minute(l[2]) for l in legs))
                        self.assertEqual(minute(legs[-1][4]) - minute(legs[0][2]), row["duration_min"])
                        self.assertTrue(any("guide" in c for c in connections))
                        for a, b, c in zip(legs, legs[1:], connections):
                            self.assertEqual((a[3], b[1]), (c["from"], c["to"]))
                            self.assertEqual(minute(b[2]) - minute(a[4]), c["window_min"])
                            if a[3] != b[1]:
                                guide = c["guide"]
                                self.assertTrue(guide["source_url"].startswith("https://www.sncf-connect.com/aide/correspondances-depuis-"))
                                self.assertTrue(guide["urban_lines"])
                                self.assertGreater(guide["approx_min"], 0)
                                self.assertEqual(c["remaining_after_approx_min"], c["window_min"] - guide["approx_min"])
                                self.assertGreaterEqual(c["remaining_after_approx_min"], option["admission_margin_min"])
                                if b[0].startswith("EUROSTAR"):
                                    boarding = option["eurostar_boarding_review"]
                                    self.assertEqual(boarding["editorial_slack_min"], 60)
                                    self.assertEqual(boarding["recommended_arrival_before_min"], 20)
                                    self.assertEqual(boarding["ready_to_board_before_min"], 10)
                                    self.assertGreaterEqual(c["remaining_after_approx_min"], 60)
                            else:
                                self.assertNotIn("guide", c)
                                self.assertGreaterEqual(c["window_min"], option["minimum_same_station_wait_min"])
                        self.assertEqual(row["connection_review"]["minimum_nominal_slack_min"],
                                         min(c["remaining_after_approx_min"] for c in connections if "guide" in c))
                        continue
                    self.assertEqual(row["connection_review"]["status"], "coach_duration_only")
                    self.assertFalse(evidence["timezone_review"]["exact_dated_service_corroborated"])
                    self.assertEqual(evidence["timezone_review"]["status"], "raw_timezone_reproduced")
                    timezone = evidence["timezone_review"]
                    self.assertTrue(timezone["clock_agrees_after_conversion"])
                    self.assertTrue(row["connection_review"]["local_clock_verified"])
                    self.assertEqual(timezone["agency_timezone"], "UTC")
                    self.assertEqual(timezone["feed_sha256"], evidence["gtfs_candidate"]["sha256"])
                    published, gtfs = evidence["published_option"], evidence["gtfs_candidate"]
                    self.assertEqual(published["source_url"], row["source_url"])
                    self.assertEqual(gtfs["pair"], list(key))
                    self.assertEqual(len(gtfs["legs"]), 1)
                    leg = gtfs["legs"][0]
                    self.assertEqual(leg["route_type"], "3")
                    self.assertEqual(published["route"], leg["route_short_name"])
                    self.assertEqual(published["transfers"], 0)
                    self.assertEqual((published["origin_stop"], published["destination_stop"]),
                                     (row["origin_station"], row["destination_station"]))
                    self.assertEqual((leg["origin_stop"], leg["destination_stop"]),
                                     (row["origin_station"], row["destination_station"]))
                    self.assertEqual(published["duration_min"], row["duration_min"])
                    self.assertEqual(gtfs["duration_seconds"], row["duration_min"] * 60)
                    self.assertEqual(leg["arrival_seconds"] - leg["departure_seconds"], gtfs["duration_seconds"])
                    from tools.data40c_replay_sources import local_clock
                    day = date.fromisoformat(gtfs["service_date"])
                    start = local_clock(day, leg["departure_seconds"], timezone["agency_timezone"], "Europe/Paris")
                    end = local_clock(day, leg["arrival_seconds"], timezone["agency_timezone"], "Europe/Berlin")
                    self.assertEqual(start.isoformat(), timezone["local_departure"])
                    self.assertEqual(end.isoformat(), timezone["local_arrival"])
                    self.assertEqual(start.strftime("%H:%M"), published["departure_local"])
                    self.assertEqual(end.strftime("%H:%M"), published["arrival_local"])
                    self.assertEqual(minute(published["arrival_local"]) + 1440 * published["arrival_day_offset"]
                                     - minute(published["departure_local"]), row["duration_min"])
                    continue
                self.assertIn(row["kind"], ("official_dated_rail", "official_dated_rail_service"))
                self.assertEqual(row["mode"], "rail")
                if row["kind"] == "official_dated_rail_service":
                    self.assertEqual(row["duration_kind"], "service_duration")
                    self.assertEqual(row["source_crosscheck"]["agreement_kind"], "exact_dated_service")
                    self.assertEqual(row["source_crosscheck"]["concordance"], "same_duration_shared_operator_feed")
                    self.assertIsNone(row["average_min"])
                    candidate = evidence["rail_gtfs_candidate"]
                    self.assertEqual(candidate["pair"], list(key))
                    self.assertEqual(candidate["service_date"], row["service_date"])
                    self.assertEqual(candidate["duration_seconds"], row["duration_min"] * 60)
                    self.assertEqual(len(candidate["legs"]), 1)
                    leg = candidate["legs"][0]
                    self.assertEqual(leg["route_type"], "2")
                    self.assertEqual((leg["origin_stop"], leg["destination_stop"]),
                                     (row["origin_station"], row["destination_station"]))
                    self.assertEqual(leg["departure_seconds"], minute(row["service_sample"]["departure_local"])*60)
                    self.assertEqual(leg["arrival_seconds"], minute(row["service_sample"]["arrival_local"])*60)
                    self.assertTrue(leg["trip_id"].startswith("OCESN" + evidence["legs"][0][0] + "F"))
                else:
                    self.assertEqual(row["duration_kind"], "published_day_minimum")
                self.assertGreaterEqual(date.fromisoformat(row["service_date"]),
                                        date.fromisoformat(row["checked_at"]))
                self.assertFalse(row["return_verified"] or row["valid_for_2027"])
                self.assertIsNone(row["price_range_eur"])
                legs, sample = evidence["legs"], row["service_sample"]
                self.assertEqual(sample["date"], row["service_date"])
                self.assertEqual(sample["transfers"], len(legs)-1)
                self.assertEqual((legs[0][1], legs[-1][3]), (row["origin_station"], row["destination_station"]))
                self.assertEqual((legs[0][2], legs[-1][4]), (sample["departure_local"], sample["arrival_local"]))
                self.assertTrue(all(l[0] and minute(l[4]) > minute(l[2]) for l in legs))
                self.assertTrue(all(a[3] == b[1] for a,b in zip(legs, legs[1:])))
                waits = [minute(b[2])-minute(a[4]) for a,b in zip(legs,legs[1:])]
                self.assertEqual(waits, evidence["transfer_wait_min"])
                self.assertTrue(all(w > 0 for w in waits))
                if waits and min(waits) < 15:
                    review = row["connection_review"]
                    self.assertEqual(review["minimum_wait_min"], min(waits))
                    alt, source = review["alternative"], evidence["connection_alternative"]
                    self.assertEqual(source["source_url"], row["source_url"])
                    self.assertEqual(source["table_date"], row["service_date"])
                    alternate = source["legs"]
                    self.assertEqual((alternate[0][1], alternate[-1][3]), (row["origin_station"], row["destination_station"]))
                    self.assertTrue(all(a[3] == b[1] for a,b in zip(alternate,alternate[1:])))
                    self.assertTrue(all(l[0] and minute(l[4]) > minute(l[2]) for l in alternate))
                    alt_waits = [minute(b[2])-minute(a[4]) for a,b in zip(alternate,alternate[1:])]
                    self.assertEqual(alt_waits, source["transfer_wait_min"])
                    self.assertEqual(min(alt_waits), alt["minimum_wait_min"])
                    self.assertGreaterEqual(min(alt_waits), 15)
                    self.assertEqual(minute(alternate[-1][4])-minute(alternate[0][2]), alt["duration_min"])
                    self.assertEqual((alternate[0][2], alternate[-1][4]),
                                     (alt["departure_local"], alt["arrival_local"]))
                    self.assertEqual(alt["transfers"], len(alternate)-1)
                    self.assertIn("conexão curta", rec06_duration_label(row))
                self.assertEqual(minute(legs[-1][4])-minute(legs[0][2]), row["duration_min"])
        for pending in self.audit["pending"]:
            self.assertNotIn((pending["base_id"],pending["destination_id"]), self.additions)

    def test_connection_review_fails_closed(self):
        for evidence in self.additions.values():
            row = evidence["row"]
            review = row.get("connection_review")
            if review is None:
                continue
            bad = deepcopy(row)
            if review["status"] == "published_short_connection":
                bad["connection_review"]["alternative"]["minimum_wait_min"] = 6
            elif review["status"] == "estimated_interstation_transfer":
                bad["connection_review"]["minimum_nominal_slack_min"] = 29
            else:
                bad["connection_review"]["agency_timezone"] = "Europe/Paris"
            with self.assertRaises(ValueError):
                _validate_connection_review(bad)
            if review.get("eurostar_editorial_slack_min"):
                bad = deepcopy(row)
                bad["connection_review"]["minimum_nominal_slack_min"] = 59
                with self.assertRaises(ValueError):
                    _validate_connection_review(bad)

    def test_catalog_delta(self):
        ids = [d["id"] for d in build_exploration_discovery(include_regional=False)["destinations"]]
        calculate, *_ = projection_context(ids)
        before, after = calculate(self.old), calculate(self.live)
        self.assertEqual(set(before), set(after))
        a, b = pair_sets(before, ids), pair_sets(after, ids)
        for metric in ("documented", "assessed"):
            self.assertEqual(len(a[metric]), self.audit["baseline"][metric])
            self.assertEqual(len(b[metric]), self.audit["expected"][metric])
            self.assertFalse(set(self.additions) & a[metric])
            self.assertEqual(b[metric]-a[metric], set(self.additions))
            self.assertFalse(a[metric]-b[metric])
        self.assertEqual(len(ids)*len(before), self.audit["baseline"]["total"])
        impact = {}
        for base, city in after.items():
            prior = before[base]
            added = {d for b_id,d in self.additions if b_id == base}
            for d, cell in city["evidence"].items():
                if d not in added:
                    self.assertEqual(cell, prior["evidence"][d], (base,d))
                else:
                    row = self.additions[base,d]["row"]
                    if row["mode"] == "multimodal":
                        self.assertEqual(cell["rec06_reference"], row)
                        self.assertEqual(city["qualification"]["integral_other_minutes"][d], row["duration_min"])
                        self.assertIsNone(cell["fastest_min"])
                        self.assertNotIn(d, city["qualification"]["rail_ids"])
                    else:
                        self.assertEqual(cell["display_min"], row["duration_min"])
                        self.assertIn(d, city["qualification"]["rail_ids"])
            if not added:
                self.assertEqual(city["qualification"], prior["qualification"], base)
            old_count = prior["qualification"]["assessed"]["numerator"]
            new_count = city["qualification"]["assessed"]["numerator"]
            self.assertEqual(new_count-old_count, len(added), base)
            if base in self.audit["target_bases"]:
                self.assertEqual(old_count, self.audit["target_bases"][base])
                impact[base] = [old_count,new_count]
        print("DATA40C_IMPACT", json.dumps({"before":totals(before),"after":totals(after),
                                           "pairs":sorted(self.additions),"cities":impact}))
