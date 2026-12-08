"""UX136D contracts: static visible fields, honest denominators and pair scope."""
from unittest import TestCase
from ux136d_summary_presentation import summary_cards_html,pair_summary_html,logistics_facts
from tools.benchmark_ux135_comparison import ux136d_cards,assert_ux136d_cards

class UX136DPresentationTests(TestCase):
    def fixture(self):
        def cell(dest,effort,state="classified",alerts=(),local=False):
            direction={"state":state,"effort":effort,"alerts":list(alerts)}
            return {"destination_id":dest,"state":"local" if local else "outbound_only",
                    "mandatory":True,"outbound":direction,"inbound":direction}
        a={"base_id":"a","coverage":{"nonlocal":2},"destinations":[cell("d","low"),cell("e","low",local=True),cell("f","low","missing")]}
        b={"base_id":"b","coverage":{"nonlocal":3},"destinations":[cell("d","low"),cell("e","consider_overnight"),cell("f","low",alerts=["material_context_divergence"])]}
        samples={"a":{"count":1,"stay_range_eur":[1500,1500]},"b":{"count":2,"stay_range_eur":[1000,3000]}}
        preview={"rows":{"a":{"shared_eur":0,"housing_eur":None},"b":{"shared_eur":100,"housing_eur":None}},
            "housing_sensitivity":samples,"shared_categories":["groceries"],"all_baskets_complete":False,
            "excluded_non_equivalent":[],"label":"Intermediário","dinners":16,
            "pairs":[{"base_ids":["b","a"],"difference_eur":-50,"shared_categories":["housing"],
                "shared_subtotals_eur":{"a":200,"b":150},"omitted_categories":["groceries"],
                "unmodeled_difference_can_reverse":True}]}
        return ["a","b"],{"a":"A <city>","b":"B"},[a,b],preview,samples

    def test_cards_validate_visible_values_geometry_and_city_association(self):
        bases,names,rows,preview,samples=self.fixture()
        facts={r["base_id"]:logistics_facts(r) for r in rows}
        html=summary_cards_html(bases,names,facts,preview,samples,None,{})
        self.assertIn("A &lt;city&gt;",html)
        assert_ux136d_cards([html],names,preview,{"rows":rows})
        cards=ux136d_cards([html])
        self.assertEqual(cards["a"]["fields"]["near_pct"],"50%")
        self.assertEqual(cards["b"]["fields"]["near_pct"],"33%")
        self.assertNotIn("local",cards["a"]["segments"])
        self.assertIn("left:50.000000%",cards["a"]["range"][0])
        with self.assertRaisesRegex(RuntimeError,"city-linked"):
            assert_ux136d_cards([html.replace(">€ 0,00</div>",">€ 100,00</div>",1)],names,preview,{"rows":rows})
        with self.assertRaisesRegex(RuntimeError,"geometry"):
            assert_ux136d_cards([html.replace("left:50.000000%","left:40.000000%",1)],names,preview,{"rows":rows})

    def test_all_local_and_failed_preview_remain_distinct(self):
        bases,names,rows,preview,samples=self.fixture()
        row={"base_id":"a","coverage":{"nonlocal":0},"destinations":[rows[0]["destinations"][1]]}
        html=summary_cards_html(bases,names,{"a":logistics_facts(row),"b":None},None,samples,None,{},work_available=False)
        cards=ux136d_cards([html])
        self.assertEqual(cards["a"]["fields"]["near_pct"],"Não se aplica")
        self.assertEqual(cards["a"]["fields"]["near"],"Somente destinos locais")
        self.assertFalse(cards["a"]["segments"])
        self.assertEqual(cards["a"]["fields"]["subtotal"],"Pendente")
        self.assertEqual(cards["a"]["fields"]["housing_range"],"€ 1.500,00")
        self.assertEqual(cards["b"]["fields"]["logistics_state"],"Indicadores logísticos indisponíveis")
        self.assertEqual(cards["b"]["fields"]["work_status"],"Informação indisponível")

    def test_pair_scope_uses_its_own_values_and_orientation(self):
        bases,names,rows,preview,samples=self.fixture()
        facts={r["base_id"]:logistics_facts(r) for r in rows}
        html=pair_summary_html({"base_ids":bases},names,facts,preview,samples,{},[],None,{})
        self.assertIn("B · € 50,00 a menos que A &lt;city&gt;",html)
        self.assertIn("Escopo do par:",html)
        self.assertIn("€ 200,00",html)
        self.assertIn("€ 150,00",html)
        self.assertIn("Faixas amostrais sobrepostas",html)
        self.assertIn("não comprovam menor esforço",html)


    def test_selected_highlights_consolidate_without_generalizing_return(self):
        from ux136d_summary_presentation import _highlights_html
        dests={d:{"name":d.title(),"priority":"must_visit" if d=="wengen" else "interested"}
               for d in ("wengen","interlaken")}
        def claim(dest,role,delta,semantics):
            return {"destination_id":dest,"mandatory":dest=="wengen","role":role,
                    "delta_minutes":delta,"semantics":semantics,"favored":"a","peer":"b"}
        # Keep semantically distinct lines, not an aggregate delta.
        selected=[[claim("wengen","outbound",58,"minimum"),claim("interlaken","outbound",58,"minimum")],
                  [claim("interlaken","inbound",56,"sample")]]
        html=_highlights_html(selected,None,{"a":"A","b":"B"},dests)
        self.assertEqual(html.count('class="ux136d-evidence"'),1)
        self.assertIn("★ Wengen, Interlaken",html)
        self.assertIn("58 min a menos",html)
        self.assertIn("Interlaken</strong> · Retorno",html)
        self.assertIn("56 min a menos",html)
        self.assertNotIn("Wengen, Interlaken</strong> · Retorno",html)
