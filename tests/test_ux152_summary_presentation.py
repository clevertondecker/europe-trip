"""UX152: compact summary presentation, using synthetic values only."""
import unittest
from xml.etree import ElementTree as ET

from ux136d_summary_presentation import summary_cards_html


class UX152SummaryPresentationTest(unittest.TestCase):
    def test_proximity_detail_preserved_without_overloading_initial_card(self):
        direction = {"counts": [1, 2, 2, 2], "with_caveats": [0, 1, 1, 1],
                     "outside_limit_disputed": [0, 0, 0, 0],
                     "unknown": 1, "divergent": 0, "over_180": 0}
        facts = {"n": 3, "near": 2, "far": 1, "divergent": 0, "unknown": 0,
                 "local": 1, "ret": 2, "overnight": 1, "ida": 0, "return_pending": 1,
                 "proximity": {"nonlocal": 3, "total": 4, "local": 1,
                               "outbound": direction, "both": direction}}
        # Use the canonical category keys, not assumptions about their spelling.
        from practical_trip_comparison_ui import DISTRIBUTION
        for key, _, _ in DISTRIBUTION:
            facts.setdefault(key, 0)
        for count in (2, 3, 5):
            bases = [str(i) for i in range(count)]
            names = {b: "Cidade " + b for b in bases}
            html = summary_cards_html(bases, names, dict.fromkeys(bases, facts),
                                      None, None, None, {}, work_available=False)
            markup = html.split("</style>", 1)[1]
            root = ET.fromstring(markup)
            cards = root.findall('.//article[@class="ux136d-city"]')
            self.assertEqual([c.get("data-base") for c in cards], bases)
            for card in cards:
                detail = card.find('./details[@class="ux152-city-proximity"]')
                self.assertIsNotNone(detail)
                self.assertNotIn("open", detail.attrib)
                self.assertIsNotNone(detail.find(".//table"))
                self.assertIn("não bate-volta confirmado", "".join(detail.itertext()))
                self.assertLess(list(card).index(card.find('./div[@class="ux136e-cost-grid"]')),
                                list(card).index(detail))
                self.assertIsNotNone(card.find('.//*[@data-field="mandatory"]'))
                self.assertIsNotNone(card.find('.//*[@data-field="near"]'))
                self.assertIn("retorno 1", "".join(card.find('.//*[@data-field="mandatory"]').itertext()))
            self.assertIsNotNone(root.find('.//p[@class="ux138a-essential-limits"]'))

    def test_missing_logistics_does_not_create_empty_disclosure(self):
        html = summary_cards_html(["a", "b"], {"a": "A", "b": "B"},
                                  {"a": None, "b": None}, None, None, None, {},
                                  work_available=False)
        markup = html.split("</style>", 1)[1]
        self.assertNotIn('class="ux152-city-proximity"', markup)
        self.assertIn("Indicadores logísticos indisponíveis", markup)
        self.assertIn("Estimativas indisponíveis", markup)
