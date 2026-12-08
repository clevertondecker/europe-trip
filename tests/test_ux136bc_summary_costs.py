"""UX136BC: presentation guards for equivalence and sample ranges."""
from unittest import TestCase
from copy import deepcopy
from comparison_cost_presentation import (equivalent_amounts, scope_label,
    housing_range_text, housing_ranges_html)
from ux44_finance_comparison_model import CATEGORIES


class PresentationTest(TestCase):
    def test_highlights_keep_material_claims_and_group_only_equivalent_region(self):
        from rec09_base_fit_ui import summary_highlights
        def claim(dest,delta,mandatory=True,role="outbound"):
            return {"destination_id":dest,"delta_minutes":delta,"mandatory":mandatory,
                    "role":role,"semantics":"minimum","favored":"b","peer":"a"}
        claims=[claim("interlaken",58),claim("wengen",58,False),claim("basel",35)]
        limited=[{"destination_id":"paris"}]
        groups,neutral=summary_highlights(claims,limited)
        self.assertEqual([[d["destination_id"] for d in g] for g in groups],[["interlaken","wengen"],["basel"]])
        self.assertIsNone(neutral)
        groups,neutral=summary_highlights(claims[:2],limited)
        self.assertEqual(len(groups),1)
        self.assertEqual(neutral,limited[0])
        groups,neutral=summary_highlights([claim("interlaken",58),claim("wengen",58,role="inbound")],limited)
        self.assertEqual(len(groups),2)
        self.assertIsNone(neutral)

    def test_housing_sample_extraction_matches_original_range_contract(self):
        from rec08_economic_comparison_model import housing_sample_sensitivity
        options={"a":[{"monthly_eur":1000,"amount_eur":2000},{"monthly_eur":1500,"amount_eur":3000}],
                 "b":[]}
        before=deepcopy(options)
        samples=housing_sample_sensitivity(options)
        self.assertEqual(samples["a"]["count"],2)
        self.assertEqual(tuple(samples["a"]["monthly_range_eur"]),(1000,1500))
        self.assertEqual(tuple(samples["a"]["stay_range_eur"]),(2000,3000))
        self.assertEqual(samples["a"]["sample_spread_eur"],1000)
        self.assertIsNone(samples["b"]["stay_range_eur"])
        self.assertEqual(options,before)

    def test_complete_individual_not_equivalent_group(self):
        p={"all_baskets_complete":True,"shared_categories":["groceries"],
           "excluded_non_equivalent":["housing"],"rows":{
               "a":{"shared_eur":0,"full_hypothetical_eur":2100},
               "b":{"shared_eur":100,"full_hypothetical_eur":2000}}}
        before=deepcopy(p)
        self.assertEqual(equivalent_amounts(p,["a","b"]),{"a":0,"b":100})
        self.assertEqual(scope_label(p,["a","b"]),"Subtotal equivalente parcial")
        self.assertEqual(scope_label({**p,"shared_categories":list(CATEGORIES)},["a","b"]),"Subtotal equivalente parcial")
        complete={**p,"shared_categories":list(CATEGORIES),"excluded_non_equivalent":[]}
        self.assertEqual(scope_label(complete,["a","b"]),"Cesta hipotética equivalente")
        self.assertEqual(scope_label({**complete,"all_baskets_complete":False},["a","b"]),"Subtotal equivalente parcial")
        self.assertEqual(equivalent_amounts({**p,"shared_categories":[]},["a","b"]),{})
        self.assertEqual(scope_label({**p,"rows":{"a":{"shared_eur":0},"b":{"shared_eur":None}}},["a","b"]),"Sem subtotal equivalente")
        self.assertEqual(equivalent_amounts(p,["a","b","c"]),{})
        self.assertEqual(p,before)

    def test_housing_sample_ranges_share_scale_and_keep_missing_distinct(self):
        samples={"a":{"count":2,"stay_range_eur":[1000,2000]},
                 "b":{"count":3,"stay_range_eur":[1500,3000]},
                 "c":{"count":1,"stay_range_eur":[1500,1500]},
                 "d":{"count":0,"stay_range_eur":None},
                 "e":{"count":2,"stay_range_eur":[0,0]}}
        p={"housing_sensitivity":samples}
        before=deepcopy(p)
        html=housing_ranges_html(p,{"a":"<A>","b":"B","c":"C","d":"D","e":"E"},list(samples))
        self.assertEqual(p,before)
        self.assertIn("&lt;A&gt;",html)
        self.assertNotIn("<A>",html)
        self.assertIn("Sem faixa pesquisada · 0 anúncio(s)",html)
        self.assertIn("€ 1.500,00 · 1 anúncio(s)",html)
        self.assertIn("€ 0,00 · 2 anúncio(s)",html)
        self.assertIn("left:33.333333%;width:33.333333%",html)
        self.assertIn("left:50.000000%;width:50.000000%",html)
        self.assertIn("left:50.000000%;height:100%;width:3px",html)
        self.assertEqual(housing_range_text(samples["d"]),"Sem faixa pesquisada")
        self.assertEqual(housing_range_text(samples["c"]),"€ 1.500,00")
