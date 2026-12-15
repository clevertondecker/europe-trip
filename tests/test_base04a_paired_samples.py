import unittest
from tools.base04a_paired_samples import pair_samples, usable


class Base04APairedSamplesTest(unittest.TestCase):
    def test_exact_terminal_and_same_day_window(self):
        a={"arrival_seconds":36000,"destination_stop_id":"same","origin_stop_id":"base","origin_feed":"f","destination_feed":"f"}
        b={"departure_seconds":50400,"arrival_seconds":79200,"origin_stop_id":"same","destination_stop_id":"base","origin_feed":"f","destination_feed":"f"}
        self.assertEqual(pair_samples([a],[b]),[(a,b,14400)])
        self.assertFalse(pair_samples([a],[dict(b,origin_stop_id="other")]))
        self.assertFalse(pair_samples([a],[dict(b,origin_feed="other")]))
        self.assertFalse(pair_samples([a],[dict(b,destination_stop_id="other")]))
        self.assertFalse(pair_samples([a],[dict(b,destination_feed="other")]))
        self.assertFalse(pair_samples([a],[dict(b,departure_seconds=50399)]))
        self.assertFalse(pair_samples([a],[dict(b,arrival_seconds=86400)]))

    def test_unresolved_last_mile_not_paired(self):
        row={"source_observations":[{"service_date":"2026-12-19","flags":["last_mile_unresolved"]},
              {"service_date":"2026-12-20","flags":[]}]}
        self.assertEqual(usable(row,"2026-12-19"),[])
        self.assertEqual(len(usable(row,"2026-12-20")),1)


if __name__=="__main__":
    unittest.main()
