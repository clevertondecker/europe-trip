"""UX138A presentation contracts: synthetic unit values, not research evidence."""
import unittest

from formatting import eur
from practical_trip_comparison_ui import highlights_html
from rail_reference_projection_model import format_minutes
from ux136d_summary_presentation import pair_summary_html, pending_summary_html
from ux44_finance_comparison_model import LABELS


class UX138APresentationTest(unittest.TestCase):
    def test_regional_and_neutral_directions_keep_semantics_and_scale(self):
        names={"a":"Strasbourg","b":"Mulhouse"}
        def direction(dest, left, right, *, role="outbound", level="quantitative", semantics="minimum", right_semantics="minimum"):
            return {"destination_id":dest,"left":"a","right":"b","left_minutes":left,
                    "right_minutes":right,"role":role,"level":level,"semantics":semantics,
                    "right_semantics":right_semantics,"favored":"b","peer":"a",
                    "delta_minutes":right-left,"mandatory":True}
        w=direction("wengen",260,202)
        i=direction("interlaken",192,134)
        back=direction("interlaken",215,159,role="inbound",semantics="sample",right_semantics="sample")
        neutral=direction("paris",103,162,level="indicative",right_semantics="unknown")
        cards=[{"kind":"quantitative","region":True,"rows":[w,i,back],"shared":[w,i]},
               {"kind":"indicative","region":False,"rows":[neutral],"shared":[]}]
        destinations=[{"id":key,"name":key.title(),"priority":"must_visit","country":"CH" if key!="paris" else "FR"}
                      for key in ("wengen","interlaken","paris")]
        html=highlights_html(cards,names,destinations)
        self.assertEqual(html.count('class="ux136a-highlight"'),2)
        self.assertEqual(html.count('class="ux138a-direction"'),4)
        self.assertEqual(html.count('class="ux138a-duration"'),8)
        self.assertEqual(html.count("a menos por destino"),1)
        self.assertIn("Diferenças individuais, não somadas.",html)
        self.assertIn("Região de Jungfrau",html)
        self.assertIn('width:100.00%',html)
        self.assertIn('width:77.69%',html)
        self.assertIn('data-role="inbound"',html)
        self.assertIn("Imperdível",html)
        self.assertIn(format_minutes(159),html)
        limited=html.split('data-level="indicative"',1)[1]
        self.assertIn("tipo incerto",limited)
        self.assertIn("Comparabilidade limitada",html)
        self.assertNotIn("ux138a-delta",limited)
        self.assertNotIn("#39846b",limited)
        self.assertEqual(html.count('class="ux138a-delta"'),1)
        self.assertEqual(html.count('class="ux138b-destination-card"'),3)
        self.assertEqual(html.count('class="ux138b-base-name"'),8)
        self.assertEqual(html.count('class="ux138b-shared-local"'),2)
        self.assertEqual(html.count('data-region="true"'),1)
        self.assertEqual(html.count('data-region="false"'),1)
        self.assertEqual(html.count("Strasbourg</span>"),4)
        self.assertEqual(html.count("Mulhouse</span>"),4)
        self.assertNotIn("ux138b-shared-local",limited)

    def test_pair_partial_amounts_and_pending_rubrics_remain_visible(self):
        bases=["a","b","c"]
        names={"a":"Strasbourg","b":"Mulhouse","c":"Angers"}
        facts=dict.fromkeys(bases)
        categories=list(LABELS)
        shared=categories[:2]
        omitted=categories[2:]
        preview={"shared_categories":shared[:1],
                 "pairs":[{"base_ids":["a","b"],"difference_eur":54,
                           "shared_categories":shared,"omitted_categories":omitted,
                           "shared_subtotals_eur":{"a":2451.22,"b":2397.22},
                           "unmodeled_difference_can_reverse":True}],
                 "rows":{"a":{"missing_categories":omitted},"b":{"missing_categories":omitted},
                         "c":{"missing_categories":categories[1:]}}}
        html=pair_summary_html({"base_ids":["a","b"]},names,facts,preview,{}, {},[],None,{})
        self.assertIn("Mulhouse · "+eur(54,missing="Pendente")+" a menos que Strasbourg",html)
        self.assertIn(eur(2451.22,missing="Pendente"),html)
        self.assertIn(eur(2397.22,missing="Pendente"),html)
        self.assertIn("Despesas omitidas podem inverter a diferença.",html)
        self.assertIn("Escopo do par:",html)
        for key in categories:
            self.assertIn(LABELS[key],html)
        pending=pending_summary_html(bases,names,facts,preview,{})
        self.assertIn("Strasbourg, Mulhouse",pending)
        self.assertIn("Angers",pending)
        for key in categories[1:]:
            self.assertIn(LABELS[key],pending)
        self.assertIn("Horários e última milha",pending)
        self.assertIn("dois espaços de trabalho",pending)
