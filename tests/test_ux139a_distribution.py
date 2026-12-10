"""UX139A: category identity, visible counts and zero/local treatment."""
from unittest import TestCase
from xml.etree import ElementTree as ET
from ux136d_summary_presentation import _logistics_html
from practical_trip_comparison_ui import DISTRIBUTION


class UX139AIndicatorsTest(TestCase):
    def test_four_categories_match_bar_and_preserve_zero(self):
        facts = dict(n=15, near=7, far=3, divergent=0, unknown=5, local=1,
                     ret=6, overnight=1, ida=0, return_pending=1)
        root = ET.fromstring("<root>" + _logistics_html(facts) + "</root>")
        indicators = root.findall('.//div[@class="ux139a-indicator"]')
        self.assertEqual([i.get("data-category") for i in indicators],
                         ["near", "far", "divergent", "unknown"])
        for item, (key, label, color) in zip(indicators, DISTRIBUTION):
            self.assertEqual(item.find('.//strong').text, str(facts[key]))
            self.assertEqual(item.find('.//span[@class="ux139a-indicator-label"]').text, label)
            self.assertEqual(item.find('.//span[@class="ux139a-swatch"]').get("style"),
                             "background:" + color)
            self.assertEqual(item.get("data-zero"), str(facts[key] == 0).lower())
        self.assertEqual([s.get("data-segment") for s in root.findall('.//span[@data-segment]')],
                         ["near", "far", "unknown"])
        self.assertEqual(root.find('.//strong[@data-field="near_pct"]').text, "47%")

    def test_no_nonlocal_destinations(self):
        facts = dict(n=0, near=0, far=0, divergent=0, unknown=0, local=1,
                     ret=0, overnight=0, ida=0, return_pending=0)
        root = ET.fromstring("<root>" + _logistics_html(facts) + "</root>")
        self.assertIsNone(root.find('.//div[@role="img"]'))
        self.assertEqual(root.find('.//strong[@data-field="near_pct"]').text, "Não se aplica")
        self.assertEqual(len(root.findall('.//div[@data-zero="true"]')), 4)
        self.assertNotIn("ux139a-indicator", _logistics_html(None))
