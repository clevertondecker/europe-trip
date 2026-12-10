"""UX138C: selection vs display, using the same live directional projection."""
from copy import deepcopy
from unittest import TestCase
from xml.etree import ElementTree as ET
from practical_trip_comparison_ui import highlight_cards, highlights_html
from practical_trip_comparison_model import outing, comparison, comparison_summary
from itertools import combinations
from rec06_base_research_model import load_rec06


class VisualHighlightsTest:
    @staticmethod
    def projection(bases,cells,priorities):
        rows=[{"base_id":b,"destinations":cells[b]} for b in bases]
        return {"rows":rows,"base_ids":bases,"destinations":[{"id":d,"name":d,"country":"CH","priority":"must_visit" if priority else "desired"} for d,priority in priorities.items()],"comparisons":[comparison_summary(comparison(a,b)) for a,b in combinations(rows,2)]}

    @staticmethod
    def route(base,dest,go,back,*,mandatory=False,back_kind="published_route_minimum"):
        def ref(a,b,minutes,kind):
            return {"origin_id":a,"destination_id":b,"status":"indicative" if minutes is not None else "unknown","minutes":minutes,"source_url":"https://example.org/route","origin_station":a,"destination_station":b,"mode":"rail","scope":"station_named_in_route_page","duration_kind":kind,"service_date":"2026-12-20"}
        return outing({"destination_id":dest,"mandatory":mandatory,"local":False,"outbound":ref(base,dest,go,"published_route_minimum"),"inbound":ref(dest,base,back,back_kind),"bilateral":back is not None,"semantic_blockers":[]},{},{})


class CompleteHighlightsTest(TestCase):
    def projection(self, left, right, dest="oeschinen"):
        return VisualHighlightsTest.projection(["a","b"],{"a":[left],"b":[right]},{dest:True})

    def route(self, base, go, back, dest="oeschinen", **kw):
        return VisualHighlightsTest.route(base,dest,go,back,mandatory=True,**kw)

    def render(self,p):
        original=deepcopy(p)
        cards=highlight_cards(p)
        self.assertEqual(p,original)
        self.assertEqual(len(cards),1)
        root=ET.fromstring("<root>"+highlights_html(cards,{"a":"Mulhouse","b":"Colmar"},p["destinations"])+"</root>")
        self.assertEqual(p,original)
        return cards,root

    def slot(self,root,role):
        return root.find(f'.//div[@data-role="{role}"]')

    def test_small_difference_is_context_not_new_claim(self):
        p=self.projection(self.route("a",150,209,back_kind="service_duration"),
                          self.route("b",197,230,back_kind="service_duration"))
        cards,root=self.render(p)
        self.assertEqual([d["role"] for d in cards[0]["rows"]],["outbound"])
        back=self.slot(root,"inbound")
        self.assertEqual(back.get("data-level"),"small_difference")
        self.assertEqual([r.get("data-minutes") for r in back.findall('.//div[@class="ux138a-duration"]')],["209","230"])
        self.assertIn("21 min","".join(back.itertext()))
        self.assertNotIn("#39846b",ET.tostring(back,encoding="unicode"))
        self.assertEqual(root.find('./div[@class="ux136a-highlights"]').get("data-scale-minutes"),"230")

    def test_one_and_zero_references_are_not_zero_duration(self):
        for left,right,level in ((209,None,"partial"),(None,None,"unavailable")):
            p=self.projection(self.route("a",150,left),self.route("b",197,right))
            _,root=self.render(p)
            slot=self.slot(root,"inbound")
            self.assertEqual(slot.get("data-level"),level)
            self.assertEqual(len(slot.findall('.//div[@class="ux138a-duration"]')),int(left is not None))
            self.assertEqual(len(slot.findall('.//div[@data-missing-base]')),2-int(left is not None))
            self.assertIn("Sem referência pesquisada","".join(slot.itertext()))
            self.assertNotIn("#39846b",ET.tostring(slot,encoding="unicode"))

    def test_incompatible_and_different_semantics_never_get_delta(self):
        a=self.route("a",150,209,back_kind="service_duration")
        b=self.route("b",197,230)
        for incompatible in (False,True):
            if incompatible:
                b["inbound"]["reference"]["origin_station"]="other station"
            _,root=self.render(self.projection(a,b))
            slot=self.slot(root,"inbound")
            self.assertEqual(slot.get("data-level"),"incompatible" if incompatible else "descriptive_only")
            self.assertEqual(len(slot.findall('.//div[@class="ux138a-duration"]')),2)
            self.assertIsNone(slot.find('./div[@class="ux138a-delta"]'))
            self.assertNotIn("#39846b",ET.tostring(slot,encoding="unicode"))

    def test_equal_times_and_context_insufficient(self):
        a=self.route("a",150,209)
        b=self.route("b",197,209)
        _,root=self.render(self.projection(a,b))
        self.assertIn("Tempos iguais nesta referência","".join(self.slot(root,"inbound").itertext()))
        b["inbound"].update(state="context_insufficient",minutes=None)
        _,root=self.render(self.projection(a,b))
        self.assertIn("Contexto insuficiente","".join(self.slot(root,"inbound").itertext()))
        self.assertNotIn("Sem referência pesquisada","".join(self.slot(root,"inbound").itertext()))

    def test_actual_data53_kandersteg_retained_in_display(self):
        # Use the actual live producer path, not references reconstructed
        # from REC06. This catches precedence and directional projection bugs.
        from tools.audit_rec13a_discovery import explicit_scope
        from trip01_supplemental_discovery import build_exploration_discovery
        from base_research_expanded_model import load_research
        from base_recommendation_model import recommend_bases
        from practical_trip_comparison_model import project_selected_logistics
        discovery=build_exploration_discovery()
        research=load_research(include_candidates=True)
        overlay=load_rec06()
        interests,scope=explicit_scope([{"destination_id":"oeschinen","priority":"must_visit"}],discovery)
        recommendation=recommend_bases(interests,scope,discovery=discovery,research=research,
                                       projection_options={"rec06_overlay":overlay})
        bases=["mulhouse","colmar"]
        p=project_selected_logistics(recommendation,scope,bases,recommendation["destinations"],
                                     rec06_overlay=overlay)
        before=deepcopy(p)
        for row,expected in zip(p["rows"],((150,209),(197,230))):
            c=row["destinations"][0]
            self.assertEqual((c["outbound"]["minutes"],c["inbound"]["minutes"]),expected)
            self.assertFalse(c["inbound"]["operational_return_verified"])
        cards=highlight_cards(p)
        self.assertEqual(len(cards),1)
        self.assertEqual([d["role"] for d in cards[0]["rows"]],["outbound"])
        html=highlights_html(cards,{"mulhouse":"Mulhouse","colmar":"Colmar"},p["destinations"])
        for value in (150,197,209,230):
            self.assertIn(f'data-minutes="{value}"',html)
        self.assertIn("não o lago",html)
        self.assertIn("21 min",html)
        self.assertNotIn("Não exibido nos destaques",html)
        self.assertEqual(p,before)
