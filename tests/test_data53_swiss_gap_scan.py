"""Advisory DATA53: exact station identities and scope only."""
from unittest import TestCase
from tools.data37_crossfeed_candidates import identifies_hub
from tools.data53_swiss_gap_scan import OUTBOUND, SCOPE, SPECS, join


class Data53SwissScanTest(TestCase):
    def test_exact_scope_and_station_names(self):
        self.assertEqual(len(SCOPE), 12)
        self.assertEqual(SCOPE - OUTBOUND, {(b, a) for a, b in OUTBOUND})
        for key, number, label in (("kandersteg", 7475, "Kandersteg"),
                                   ("spiez", 7483, "Spiez"),
                                   ("wengen", 7372, "Wengen"),
                                   ("bern", 7000, "Bern")):
            stop = {"stop_id": f"ch:1:sloid:{number}:0:1", "stop_name": label}
            self.assertTrue(identifies_hub("swiss", stop, key, hub_specs=SPECS))
            self.assertFalse(identifies_hub("swiss", {**stop, "stop_name": label+" Bus"}, key, hub_specs=SPECS))
            self.assertFalse(identifies_hub("swiss", {**stop, "stop_id": f"ch:1:sloid:{number}9:0:1"}, key, hub_specs=SPECS))

    def test_missing_or_unreviewed_feeds_fail(self):
        with self.assertRaises(ValueError):
            join([])
        with self.assertRaises(ValueError):
            join([{"feed": "sncf", "sha256": "bad", "source_url": ""},
                  {"feed": "swiss", "sha256": "bad", "source_url": ""}])
