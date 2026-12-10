"""UX138A presentation contracts: synthetic unit values, not research evidence."""
import unittest
from xml.etree import ElementTree as ET

from formatting import eur
from practical_trip_comparison_ui import highlights_html
from rail_reference_projection_model import format_minutes
from ux136d_summary_presentation import pair_summary_html, pending_summary_html
from ux44_finance_comparison_model import LABELS


class UX138APresentationTest(unittest.TestCase):
    @staticmethod
    def direction(dest, left, right, *, pair=("a","b"), role="outbound",
                  level="quantitative", semantics="minimum", right_semantics="minimum"):
        favored,peer=pair if left<right else pair[::-1]
        return {"destination_id":dest,"left":pair[0],"right":pair[1],
                "left_minutes":left,"right_minutes":right,"role":role,"level":level,
                "semantics":semantics,"right_semantics":right_semantics,
                "favored":favored,"peer":peer,"delta_minutes":right-left,"mandatory":True}

    @staticmethod
    def parse(cards,names,ids):
        destinations=[{"id":key,"name":key.title(),"priority":"must_visit",
                       "country":"FR" if key in ("paris","obernai") else "CH"} for key in ids]
        return ET.fromstring("<root>"+highlights_html(cards,names,destinations)+"</root>")

    @staticmethod
    def slot(root,dest,role,pair=("a","b")):
        return root.find(f'.//article[@data-destination="{dest}"]/'
                         f'div[@data-base-first="{pair[0]}"][@data-base-second="{pair[1]}"]/'
                         f'div[@class="ux138b-directions"]/div[@data-role="{role}"]')

    def test_regional_and_neutral_directions_keep_semantics_and_scale(self):
        names={"a":"Strasbourg","b":"Mulhouse"}
        w=self.direction("wengen",260,202)
        i=self.direction("interlaken",192,134)
        back=self.direction("interlaken",215,159,role="inbound",semantics="sample",right_semantics="sample")
        neutral=self.direction("paris",103,162,level="indicative",right_semantics="unknown")
        cards=[{"kind":"quantitative","region":True,"rows":[w,i,back],"shared":[w,i]},
               {"kind":"indicative","region":False,"rows":[neutral],"shared":[]}]
        root=self.parse(cards,names,("wengen","interlaken","paris"))
        panel=root.find('./div[@class="ux136a-highlights"]')
        self.assertEqual(panel.get("data-scale-minutes"),"260")
        regional=panel.find('./section[@data-region="true"]')
        summary=" ".join(regional.find('./div[@class="ux138b-region-header"]').itertext())
        self.assertIn("58 min a menos por destino",summary)
        self.assertIn("Wengen, Interlaken",summary)
        self.assertIn("Diferenças individuais, não somadas.",summary)
        self.assertEqual({e.get("data-destination") for e in regional.findall("./article")},{"wengen","interlaken"})
        wengen=self.slot(root,"wengen","outbound")
        self.assertEqual(wengen.get("data-level"),"quantitative")
        self.assertEqual([r.get("data-minutes") for r in wengen.findall('.//div[@class="ux138a-duration"]')],["260","202"])
        self.assertIn("width:77.69%",ET.tostring(wengen,encoding="unicode"))
        missing=self.slot(root,"wengen","inbound")
        self.assertEqual(missing.get("data-level"),"not_displayed")
        self.assertEqual("".join(missing.find('./div[@class="ux138b-not-displayed"]').itertext()),"Não exibido nos destaques")
        self.assertIsNone(missing.find('.//div[@class="ux138a-duration"]'))
        returned=self.slot(root,"interlaken","inbound")
        self.assertEqual([r.get("data-minutes") for r in returned.findall('.//div[@class="ux138a-duration"]')],["215","159"])
        self.assertIn(format_minutes(56),"".join(returned.find('./div[@class="ux138a-delta"]').itertext()))
        limited=self.slot(root,"paris","outbound")
        self.assertEqual(limited.get("data-level"),"indicative")
        self.assertIn("tipo incerto","".join(limited.itertext()))
        self.assertIn("Comparabilidade limitada","".join(limited.itertext()))
        self.assertIsNone(limited.find('./div[@class="ux138a-delta"]'))
        self.assertNotIn("#39846b",ET.tostring(limited,encoding="unicode"))
        self.assertEqual(self.slot(root,"paris","inbound").get("data-level"),"not_displayed")

    def test_reversed_pairs_keep_reference_identity_and_distinct_pair_slots(self):
        names={"a":"Strasbourg","b":"Mulhouse","c":"Metz","d":"Nancy","e":"Colmar"}
        outbound=self.direction("interlaken",192,134)
        reversed_return=self.direction("interlaken",159,215,pair=("b","a"),role="inbound",
                                       level="indicative",semantics="sample",right_semantics="unknown")
        other_return=self.direction("interlaken",180,240,pair=("c","a"),role="inbound")
        obernai=self.direction("obernai",29,107,role="inbound",semantics="sample",right_semantics="sample")
        cards=[{"kind":"quantitative","region":False,"rows":[outbound,reversed_return],"shared":[]},
               {"kind":"quantitative","region":False,"rows":[other_return],"shared":[]},
               {"kind":"quantitative","region":False,"rows":[obernai],"shared":[]}]
        root=self.parse(cards,names,("interlaken","obernai"))
        articles=root.findall('.//article[@data-destination="interlaken"]')
        self.assertEqual(len(articles),1)
        self.assertEqual(len(articles[0].findall('./div[@class="ux138b-pair"]')),2)
        returned=self.slot(root,"interlaken","inbound")
        rows=returned.findall('.//div[@class="ux138a-duration"]')
        self.assertEqual([(r.get("data-base"),r.get("data-minutes"),r.get("data-semantics")) for r in rows],
                         [("a","215","unknown"),("b","159","sample")])
        self.assertNotIn("#39846b",ET.tostring(returned,encoding="unicode"))
        self.assertEqual(self.slot(root,"interlaken","outbound",("a","c")).get("data-level"),"not_displayed")
        other=self.slot(root,"interlaken","inbound",("a","c"))
        self.assertEqual([(r.get("data-base"),r.get("data-minutes")) for r in other.findall('.//div[@class="ux138a-duration"]')],[("a","240"),("c","180")])
        self.assertEqual(self.slot(root,"obernai","outbound").get("data-level"),"not_displayed")
        self.assertEqual(self.slot(root,"obernai","inbound").get("data-level"),"quantitative")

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
