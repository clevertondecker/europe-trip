"""Offline parser/timezone regressions; no live network in normal tests."""
import datetime as dt
import unittest
from tools.data40c_replay_sources import check_page, exact_sequence, local_clock, duration_minutes


class Data40cReplayTest(unittest.TestCase):
    def test_exact_sequence_requires_train_and_endpoints_in_order(self):
        legs=[["TER 12345","Annecy","05:10","Annemasse","06:10"],
              ["CFF 18407","Annemasse","06:42","Lausanne","07:59"]]
        text="5h10 Annecy TER 12345 6h10 Annemasse Connection 32 min 6h42 Annemasse CFF 18407 7h59 Lausanne"
        self.assertTrue(exact_sequence(text,legs))
        self.assertFalse(exact_sequence(text.replace("TER 12345","TER 123456"),legs))
        self.assertFalse(exact_sequence(text.replace("6h42 Annemasse","6h42 Annecy"),legs))

    def test_duration_minutes(self):
        self.assertEqual(duration_minutes("44 min"),44)
        self.assertEqual(duration_minutes("1h05"),65)
        self.assertIsNone(duration_minutes("4"))

    def test_gtfs_utc_to_local_and_next_day(self):
        day=dt.date(2026,12,2)
        self.assertEqual(local_clock(day,63300,"Etc/UTC","Europe/Paris").isoformat(),"2026-12-02T18:35:00+01:00")
        self.assertEqual(local_clock(day,86400,"Etc/UTC","Europe/Berlin").isoformat(),"2026-12-03T01:00:00+01:00")
        self.assertEqual(local_clock(day,63300,"Europe/Paris","Europe/Paris").hour,17)

    def test_table_rejects_wrong_day_and_other_row(self):
        try:
            import bs4
        except ImportError:
            self.skipTest("BeautifulSoup installed by advisory workflow")
        html="""<h2>Quels sont les horaires des trains A - B le Mercredi 2 décembre 2026 ?</h2>
        <table><tr><td>05h10</td><td>06h10</td><td>1h00</td><td>TER</td></tr>
        <tr><td colspan="4">5h10 Annecy TER 12345 6h10 Annemasse</td></tr>
        <tr><td>05h10</td><td>06h10</td><td>1h00</td><td>TER</td></tr>
        <tr><td colspan="4">5h10 Annecy TER 99999 6h10 Geneva</td></tr></table>"""
        day=dt.date(2026,12,2)
        legs=[["TER 12345","Annecy","05:10","Annemasse","06:10"]]
        self.assertEqual(check_page(html.encode(),day,legs,60)["status"],"reproduced")
        self.assertEqual(check_page(html.encode(),day-dt.timedelta(days=1),legs,60)["status"],"date_not_reproduced")
        bad=[["TER 12345","Annecy","05:10","Geneva","06:10"]]
        self.assertEqual(check_page(html.encode(),day,bad,60)["status"],"journey_not_reproduced")
