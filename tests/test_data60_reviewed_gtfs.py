import unittest
from copy import deepcopy
from rec06_base_research_model import load_rec06, composed_rail_detail
from rec06_composed_rail import COMPOSED_KIND
from rec06_data60_gtfs import CAPTURES, CHAINS
from tools.data52_test_cohort import without_data60
from tools.research_opportunities import _blocks

class Data60ReviewedTest(unittest.TestCase):
    def test_exact_chains(self):
        expected={("selestat","metz"):185,("basel","haguenau"):128,("besancon","saint_louis"):146,("besancon","selestat"):151,("dijon","saint_louis"):119,("dijon","saverne"):227,("dijon","selestat"):147,("baden_baden","mulhouse"):152,("karlsruhe","mulhouse"):171,("colmar","saarbrucken"):334,("strasbourg","esch"):218,("lausanne","saint_louis"):175,("lucerne","selestat"):143,("freiburg","saint_louis"):83,("freiburg","saverne"):221,("stuttgart","selestat"):284,("belfort","lorrach"):172,("interlaken","lorrach"):179}
        self.assertEqual(set(CHAINS),set(expected))
        rows=load_rec06()["by_pair"]
        for key,minutes in expected.items():
            r=rows[key]
            self.assertEqual(r["duration_min"],minutes)
            self.assertFalse(r["return_verified"])
            self.assertFalse(r["valid_for_2027"])
            self.assertIsNone(r["price_range_eur"])
            detail=composed_rail_detail(r)
            self.assertFalse(detail["operation_verified"])
            self.assertFalse(detail["independent_crosscheck"])
            self.assertTrue(all(c["wait_min"]>=20 for c in detail["connections"]))
            self.assertNotIn(key,without_data60(rows))
            bad=deepcopy(r);bad["duration_min"]+=1
            with self.assertRaises(ValueError):
                composed_rail_detail(bad)
        self.assertTrue(all(k.startswith("data60-") for k in CAPTURES))
        self.assertTrue(_blocks([composed_rail_detail(r) for r in rows.values() if r["kind"]==COMPOSED_KIND]))
