"""UX152: compact summary presentation, using synthetic values only."""
import unittest
from xml.etree import ElementTree as ET

from ux136d_summary_presentation import summary_cards_html, criterion_matrix_html, pair_summary_html
from ux44_finance_comparison_model import CATEGORIES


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

    def matrix(self, bases, facts, preview, samples=None):
        names={b:"Cidade "+b for b in bases}
        return ET.fromstring("<root>"+criterion_matrix_html(bases,names,facts,preview,samples,None,{},
                                                            work_available=False)+"</root>")

    @staticmethod
    def preview(bases, amounts, *, complete=True, excluded=()):
        return {"rows":{b:{"shared_eur":v} for b,v in zip(bases,amounts)},
                "shared_categories":list(CATEGORIES) if complete else ["groceries"],
                "all_baskets_complete":complete,"excluded_non_equivalent":list(excluded)}

    def test_highlight_only_equivalent_complete_cost_and_ties(self):
        for bases, amounts, expected in (
            (["a","b","c"],[100,200,100],{"a","c"}),
            (["c","b","a"],[100,200,100],{"a","c"}),
            (["a","b","c"],[0,100,200],{"a"}),
            (["a","b","c"],[100,100.001,200],set()),
        ):
            with self.subTest(bases=bases,amounts=amounts):
                root=self.matrix(bases,dict.fromkeys(bases),self.preview(bases,amounts))
                self.assertEqual([e.get("data-city") for e in root.findall(".//thead/tr/th")[1:]],bases)
                self.assertEqual({e.get("data-city") for e in root.findall('.//td[@class="ux152-best"]')},expected)
                self.assertTrue(all(e.get("class")!="ux152-best"
                                    for r in root.findall('.//tr[@data-criterion]') if r.get("data-criterion")!="subtotal"
                                    for e in r.findall("td")))
                if len(expected)>1:
                    self.assertIn("empate","".join(root.itertext()))

    def test_partial_missing_and_incompatible_costs_never_highlight(self):
        bases=["a","b","c"]
        for preview in (None,self.preview(bases,[0,100,200],complete=False),
                        self.preview(bases,[0,100,200],excluded=["housing"]),
                        self.preview(bases,[0,100,None])):
            root=self.matrix(bases,dict.fromkeys(bases),preview)
            self.assertFalse(root.findall('.//td[@class="ux152-best"]'))
        root=self.matrix(bases,dict.fromkeys(bases),self.preview(bases,[0,100,200],complete=False),
                         {"a":{"count":5,"stay_range_eur":[10,100]},
                          "b":{"count":1,"stay_range_eur":[100,200]}})
        self.assertIn("não cotação","".join(root.itertext()))
        self.assertIn("Faixa indisponível","".join(root.itertext()))
        self.assertIn("Parcial; não é custo total","".join(root.itertext()))

    def test_same_denominator_does_not_certify_logistics_advantage(self):
        bases=["a","b","c"]
        common=dict(n=3,local=0,unknown=1,divergent=0,ret=1,overnight=1,ida=1,return_pending=2)
        facts={"a":dict(common,near=2,scope_ids=frozenset(("d","e","f"))),
               "b":dict(common,near=1,scope_ids=frozenset(("d","e","f"))),"c":None}
        root=self.matrix(bases,facts,None)
        self.assertFalse(root.findall('.//td[@class="ux152-best"]'))
        self.assertIn("Ida 1 · retorno 2","".join(root.itertext()))
        self.assertIn("Indisponível","".join(root.itertext()))
        pair=pair_summary_html({"base_ids":["a","b"]},{"a":"A","b":"B"},facts,None,None,{},[],None,{})
        self.assertNotIn("próximo(s) a mais",pair)
        self.assertIn("Contagens de proximidade são descritivas",pair)
