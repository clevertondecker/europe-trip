"""DATA51C3: common scope, shared model, and live producer integration."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock

from practical_trip_comparison_model import (common_baskets, outing, project_selected_logistics,
    comparison, comparison_summary)
from rec12c_grouped_outings_model import project_independent_references, outside_matrix_pairs, _index
from tools.audit_data51a_decision_readiness import public_scope
from recommendation_scope_model import confirm_scope
from base_research_expanded_model import load_research
from trip01_supplemental_discovery import build_exploration_discovery
from base_recommendation_model import recommend_bases
from rec06_base_research_model import load_rec06
from practical_trip_comparison_ui import (practical_matrix_html, distribution, distribution_html,
    contrast_rows, grouped_contrasts, balanced_groups, indicative_examples, mandatory_pending, overnight_candidates,
    highlight_cards, highlights_html)
from ux87_inline_base_comparison_ui import project_inline_comparison


def reference(a,b,minutes=90,kind="published_route_minimum",**extra):
    return {"origin_id":a,"destination_id":b,"status":"indicative",
        "minutes":minutes,"source_url":"https://example.org/route","origin_station":a,
        "destination_station":b,"mode":"rail","scope":"station_named_in_route_page",
        "duration_kind":kind,"service_date":"2026-12-08",**extra}


def make_cell(base,dest,minutes=90,kind="published_route_minimum",missing=False,local=False,mandatory=False):
    go,back=reference(base,dest,minutes,kind),reference(dest,base,minutes,kind)
    if missing:
        back["status"]="unknown"
        back["minutes"]=None
    return outing({"destination_id":dest,"mandatory":mandatory,"local":local,
                   "outbound":go,"inbound":back,"bilateral":not missing and not local,
                   "semantic_blockers":[]},{},{})


class CommonBasketTest(TestCase):
    def test_third_base_missing_return_and_local_excluded(self):
        rows=[]
        for base in ("a","b","c"):
            rows.append({"base_id":base,"destinations":[
                make_cell(base,"x",90,mandatory=True),
                make_cell(base,"y",100,missing=base=="c",mandatory=True),
                make_cell(base,"a",80,local=base=="a"),
                make_cell(base,"z",120,kind="service_duration")]})
        baskets=common_baskets(rows)
        trip=next(x for x in baskets if x["role"]=="roundtrip" and x["semantics"]=="minimum")
        self.assertEqual(trip["destination_ids"],["x"])
        self.assertFalse(trip["display_total"])
        self.assertEqual(trip["omitted"]["y"],"missing_direction")
        self.assertEqual(trip["omitted"]["a"],"local_access")
        self.assertEqual(trip["omitted"]["z"],"different_semantic_stratum")
        self.assertEqual(trip["mandatory_omitted"],["y"])
        ida=next(x for x in baskets if x["role"]=="outbound" and x["semantics"]=="minimum")
        self.assertEqual(ida["destination_ids"],["x","y"])
        self.assertTrue(ida["display_total"])
        self.assertEqual(ida["totals"],{"a":190,"b":190,"c":190})

    def test_incompatible_destination_station_and_mixed_kinds(self):
        a=make_cell("a","x")
        b=make_cell("b","x",kind="service_duration")
        self.assertEqual(common_baskets([{"base_id":"a","destinations":[a]},
                                        {"base_id":"b","destinations":[b]}]),[])
        b=make_cell("b","x")
        b["outbound"]["reference"]["destination_station"]="other station"
        self.assertEqual(common_baskets([{"base_id":"a","destinations":[a]},
                                        {"base_id":"b","destinations":[b]}]),[])


class CompactPresentationTest(TestCase):
    def test_balanced_groups_and_no_cross_priority_grouping(self):
        def row(base,peer,dest,delta,mandatory=True):
            return {"favored":base,"peer":peer,"destination_id":dest,"role":"outbound",
                    "delta_minutes":delta,"semantics":"minimum","mandatory":mandatory}
        rows=[row("a","b","wengen",90),row("a","b","interlaken",90),
              row("a","b","z",80),row("a","b","y",70),row("b","a","paris",30),
              row("a","b","lauterbrunnen",90,False)]
        groups=grouped_contrasts(rows)
        self.assertEqual(len(groups[0]),2)
        self.assertEqual(len(groups),5)
        shown=balanced_groups(groups)
        self.assertEqual([g[0]["favored"] for g in shown],["a","b","a"])
        self.assertEqual(len(shown),3)
        optional=[row("b","a","other",200,False)]
        mandatory=[row("a","b",d,80) for d in ("x","y","z")]
        self.assertTrue(all(g[0]["mandatory"] for g in balanced_groups(grouped_contrasts(mandatory+optional))))

    def test_indicative_examples_never_fabricate_delta_or_use_divergent_refs(self):
        a=make_cell("a","paris",80,mandatory=True)
        b=make_cell("b","paris",180,kind="service_duration",mandatory=True)
        projection={"rows":[{"base_id":"a","destinations":[a]},
                            {"base_id":"b","destinations":[b]}]}
        before=deepcopy(projection)
        rows=indicative_examples(projection)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["level"],"descriptive_only")
        self.assertIsNone(rows[0]["delta_minutes"])
        self.assertEqual((rows[0]["left_minutes"],rows[0]["right_minutes"]),(80,180))
        self.assertEqual(projection,before)
        for role in ("outbound","inbound"):
            b[role]["alerts"].append("material_context_divergence")
        self.assertEqual(indicative_examples(projection),[])

    def test_mandatory_pending_excludes_local_and_optional(self):
        row={"destinations":[make_cell("a","x",missing=True,mandatory=True),
             make_cell("a","y",missing=True),make_cell("a","a",local=True,mandatory=True),
             make_cell("a","z",mandatory=True)]}
        self.assertEqual(mandatory_pending(row),["x"])

    def test_overnight_candidates_are_not_inferred_from_divergence(self):
        long=make_cell("a","x",230)
        disputed=make_cell("a","y",240)
        for role in ("outbound","inbound"):
            disputed[role]["alerts"].append("material_context_divergence")
        row={"destinations":[long,disputed,make_cell("a","z",90),make_cell("a","a",local=True)]}
        self.assertEqual(overnight_candidates(row),["x"])

    def test_compact_matrix_preserves_accessible_caveats(self):
        a=make_cell("a","x",mandatory=True)
        b=make_cell("b","x",mandatory=True)
        a["outbound"]["alerts"].append("material_context_divergence")
        a["outbound"]["semantics"]="unknown"
        projection={"base_ids":["a","b"],"destinations":[{"id":"x","name":"<X>",
            "priority":"must_visit","country":"França"}],"rows":[
            {"base_id":"a","destinations":[a]},{"base_id":"b","destinations":[b]}]}
        html=practical_matrix_html(projection,{"a":"A","b":"B"})
        self.assertIn("⚠",html)
        self.assertIn("ux97-sr-only",html)
        self.assertIn("Referências divergentes",html)
        self.assertIn("Tipo de referência não identificado",html)
        self.assertIn("tipo incerto · divergente",html)
        self.assertIn(">mín.</small>",html)
        self.assertNotIn("<X>",html)
        self.assertIn("aria-label=\"Imperdível\"",html)


class VisualHighlightsTest(TestCase):
    @staticmethod
    def projection(bases, cells, priorities):
        from itertools import combinations
        rows=[{"base_id":b,"destinations":cells[b]} for b in bases]
        return {"base_ids":bases,"rows":rows,"destinations":[
            {"id":d,"name":d.title(),"country":"Suíça" if d!="paris" else "França",
             "priority":"must_visit" if priority else "desired"}
            for d,priority in priorities.items()],
            "comparisons":[comparison_summary(comparison(a,b)) for a,b in combinations(rows,2)]}

    @staticmethod
    def route(base,dest,go,back,*,mandatory=False,back_kind="published_route_minimum",go_kind="published_route_minimum"):
        outgoing=reference(base,dest,go,go_kind)
        incoming=reference(dest,base,back or go,back_kind)
        if back is None:
            incoming.update(status="unknown",minutes=None)
        return outing({"destination_id":dest,"mandatory":mandatory,"local":False,
                       "outbound":outgoing,"inbound":incoming,"bilateral":back is not None,
                       "semantic_blockers":[]},{},{})

    def test_regional_group_survives_larger_return_and_mixed_priority(self):
        p=self.projection(["a","b"],{
            "a":[self.route("a","interlaken",192,240,mandatory=True),
                 self.route("a","wengen",260,None),
                 self.route("a","paris",103,None,mandatory=True)],
            "b":[self.route("b","interlaken",134,150,mandatory=True),
                 self.route("b","wengen",202,None),
                 self.route("b","paris",162,None,mandatory=True,go_kind="service_duration")]},
            {"interlaken":True,"wengen":False,"paris":True})
        before=deepcopy(p)
        cards=highlight_cards(p)
        self.assertEqual(p,before)
        self.assertEqual(len(cards),2)
        region=next(c for c in cards if c["region"])
        self.assertEqual({d["destination_id"] for d in region["shared"]},{"interlaken","wengen"})
        self.assertEqual({abs(d["delta_minutes"]) for d in region["shared"]},{58})
        self.assertEqual({d["role"] for d in region["shared"]},{"outbound"})
        self.assertEqual(len(region["rows"]),3)
        html=highlights_html(cards,{"a":"Strasbourg","b":"Mulhouse"},p["destinations"])
        self.assertIn("Região de Jungfrau",html)
        self.assertIn("58 min a menos por destino",html)
        self.assertIn("Diferenças individuais, não somadas.",html)
        self.assertIn("Retorno",html)
        neutral=next(c for c in cards if c["kind"]=="indicative")
        neutral_html=highlights_html([neutral],{"a":"Strasbourg","b":"Mulhouse"},p["destinations"])
        self.assertNotIn("background:#39846b",neutral_html)
        self.assertNotIn("a menos",neutral_html)
        self.assertIn("sem delta validado",neutral_html)
        self.assertIn("1h43",neutral_html)
        self.assertIn("2h42",neutral_html)

    def test_mixed_directions_share_card_without_neutral_delta(self):
        p=self.projection(["a","b"],{
            "a":[self.route("a","paris",80,100,mandatory=True)],
            "b":[self.route("b","paris",150,200,mandatory=True,back_kind="service_duration")]},
            {"paris":True})
        cards=highlight_cards(p)
        self.assertEqual(len(cards),1)
        self.assertEqual({d["role"] for d in cards[0]["rows"]},{"outbound","inbound"})
        self.assertEqual({d["level"] for d in cards[0]["rows"]},{"quantitative","descriptive_only"})
        html=highlights_html(cards,{"a":"A <script>","b":"B"},p["destinations"])
        self.assertIn("Retorno · comparação limitada",html)
        self.assertEqual(html.count("background:#39846b"),1)
        self.assertEqual(html.count("a menos"),1)
        self.assertNotIn("<script>",html)
        self.assertIn("&lt;script&gt;",html)

    def test_five_bases_limit_and_unique_claims(self):
        bases=["a","b","c","d","e"]
        priorities={"paris":True,"wengen":True,"interlaken":False,"x":False,"y":False}
        cells={b:[self.route(b,d,60+i*40,80+i*40,mandatory=required)
                  for d,required in priorities.items()] for i,b in enumerate(bases)}
        p=self.projection(bases,cells,priorities)
        for limit in range(1,5):
            cards=highlight_cards(p,limit=limit)
            self.assertLessEqual(len(cards),limit)
            claims=[(frozenset((d["left"],d["right"])),d["destination_id"],d["role"])
                    for c in cards for d in c["rows"]]
            self.assertEqual(len(claims),len(set(claims)))
            self.assertTrue(all(set(pair)<=set(bases) for pair,_,_ in claims))
            self.assertIn("ux136a-highlights",highlights_html(cards,{b:b for b in bases},p["destinations"]))

    def test_no_material_difference_no_cards(self):
        p=self.projection(["a","b"],{b:[self.route(b,"paris",80,None,mandatory=True)]
                                      for b in ("a","b")},{"paris":True})
        self.assertEqual(highlight_cards(p),[])
        self.assertEqual(highlights_html([],{},[]),"")


class LiveScopeTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.discovery=build_exploration_discovery()
        cls.research=load_research(include_candidates=True)
        cls.overlay=load_rec06()

    def result(self, *, reduced=False):
        interests,scope=public_scope(self.discovery,False)
        if reduced:
            scope=confirm_scope(interests,["obernai","strasbourg"],self.discovery)
        recommendation=recommend_bases(interests,scope,discovery=self.discovery,
            research=self.research,projection_options={"rec06_overlay":self.overlay})
        return interests,scope,recommendation

    def test_exact_outside_matrix_and_no_rejected_bypass(self):
        _,scope,result=self.result(reduced=True)
        bases=["colmar","strasbourg"]
        lookup=Mock(return_value={})
        refs=project_independent_references(result,bases,lookup=lookup)
        expected={(a,z) for b in bases for d in scope["destination_ids"] for a,z in ((b,d),(d,b))}
        self.assertEqual(set(refs),expected)
        outside=outside_matrix_pairs(expected,_index(result["candidates"],"base_id"),_index(result["destinations"],"id"))
        if outside:
            lookup.assert_called_once_with(outside)
        else:
            lookup.assert_not_called()
        self.assertTrue(all(not v["internal_context_allowed"] for v in refs.values()))
        self.assertEqual(refs["strasbourg","strasbourg"]["status"],"local")

    def test_variable_scope_two_and_five_bases(self):
        for reduced,bases in ((True,["colmar","strasbourg"]),
                              (False,["colmar","metz","mulhouse","strasbourg","freiburg"])):
            interests,scope,result=self.result(reduced=reduced)
            original=deepcopy(result)
            ui_projection=project_inline_comparison(interests,scope,bases,discovery=self.discovery,
                research=self.research,rec06_overlay=self.overlay)
            projected=project_selected_logistics(result,scope,bases,ui_projection["destinations"],
                                                rec06_overlay=self.overlay)
            self.assertEqual(projected["base_ids"],bases)
            self.assertEqual(result,original)
            self.assertEqual([r["base_id"] for r in projected["rows"]],bases)
            self.assertEqual({d["id"] for d in projected["destinations"]},set(scope["destination_ids"]))
            self.assertTrue(all(len(r["destinations"])==len(scope["destination_ids"]) for r in projected["rows"]))
            self.assertFalse(projected["official_plan_modified"])
            self.assertFalse(projected["ranking_available"])
            self.assertFalse(projected["valid_for_2027"])
            if reduced:
                self.assertNotIn("paris",scope["destination_ids"])
            html=practical_matrix_html(projected,{b:b for b in bases})
            self.assertIn("Matriz de esforço por sentido",html)
            self.assertIn("Ida",html)
            self.assertIn("Retorno",html)
            before=deepcopy(projected)
            filtered=practical_matrix_html(projected,{b:b for b in bases},only_must=True,show_return=False)
            self.assertNotIn("Retorno",filtered)
            self.assertEqual(filtered.count('aria-label="Imperdível"'),sum(d["priority"]=="must_visit" for d in projected["destinations"]))
            self.assertEqual(projected,before)
            for row in projected["rows"]:
                self.assertEqual(sum(distribution(row).values()),len(projected["destinations"]))
            self.assertIn("ux136-distribution",distribution_html(projected["rows"],{b:b for b in bases}))
            keys=[(frozenset((d["favored"],d["peer"])),d["destination_id"],d["role"]) for d in contrast_rows(projected)]
            self.assertEqual(len(keys),len(set(keys)))
            cards=highlight_cards(projected)
            self.assertLessEqual(len(cards),4)
            highlights_html(cards,{b:b for b in bases},projected["destinations"])
            self.assertEqual(projected,before)
            with self.assertRaises(ValueError):
                project_selected_logistics(result,{**scope,"destination_ids":[]},bases,
                    result["destinations"],rec06_overlay=self.overlay)


class SelectedCompositionPresentationTest(TestCase):
    def test_selection_gate_and_return_clock(self):
        from practical_trip_comparison_model import direction
        from rec06_composed_rail import COMPOSED_KIND
        from unittest.mock import patch
        row = {"base_id":"a","destination_id":"b","kind":COMPOSED_KIND,
               "composition_id":"data63-example","source_url":"https://example.org/route",
               "duration_min":90,"duration_kind":"composed_schedule_elapsed",
               "origin_station":"a","destination_station":"b","service_date":"2026-12-08",
               "service_sample":{"departure_local":"11:59:59","arrival_local":"13:29:59"}}
        ref={**reference("a","b",90,"composed_schedule_elapsed"),
             "family":"rec06_rail","kind":COMPOSED_KIND}
        with patch("practical_trip_comparison_model.composed_rail_detail",return_value={"legs":[]}) as detail:
            inbound=direction(ref,row,role="inbound")
            self.assertIn("rail_composition",inbound["details"])
            self.assertIn("morning_return_sample",inbound["alerts"])
            self.assertNotIn("morning_return_sample",direction(ref,row,role="outbound")["alerts"])
            noon={**row,"service_sample":{"departure_local":"12:00:00","arrival_local":"13:30:00"}}
            self.assertNotIn("morning_return_sample",direction(ref,noon,role="inbound")["alerts"])
            recovered={**ref,"status":"recovered_reference","projection_qualified":True,
                       "provenance":"rec06_rail_reference"}
            self.assertIn("rail_composition",direction(recovered,row,role="inbound")["details"])
            for invalid in ({**ref,"family":"other_rail_projection"},
                            {**ref,"kind":"historical"},
                            {**ref,"service_date":"2026-12-09"},
                            {**ref,"origin_station":"other"},
                            {**ref,"destination_station":None},
                            {**ref,"source_url":"https://example.org/other"},
                            {**recovered,"provenance":"legacy_historical"},
                            {**recovered,"projection_qualified":False}):
                d=direction(invalid,row,role="inbound")
                self.assertNotIn("rail_composition",d["details"])
                self.assertNotIn("morning_return_sample",d["alerts"])
            self.assertEqual(detail.call_count,4)

    def test_public_scope_enriches_confirmed_occurrences(self):
        from rec06_base_research_model import current_projection_options
        from rec06_composed_rail import COMPOSED_KIND
        from directed_outing_evidence_model import pair
        discovery=build_exploration_discovery()
        research=load_research(include_candidates=True)
        options=current_projection_options()
        catalog=options["rec06_overlay"]["by_pair"]
        by_pair={pair(*k):v for k,v in catalog.items()}
        interests,scope=public_scope(discovery,False)
        result=recommend_bases(interests,scope,discovery=discovery,research=research,
                               projection_options=options)
        from unittest.mock import patch
        from practical_trip_comparison_model import direction
        original=deepcopy(result)
        # Compare the full projection with rail presentation disabled,
        # retaining all source metadata in the returned reference. This
        # tests isolation of presentation, not a second selection policy.
        def without_rail_detail(ref, selected=None, contexts=(), limits=(90,150,210), *, role=None):
            if selected and selected.get("kind")==COMPOSED_KIND:
                d=direction({**ref,"family":None,"provenance":None},selected,contexts,limits,role=role)
                d["reference"]=dict(ref)
                return d
            return direction(ref,selected,contexts,limits,role=role)

        def strip_presentation(projection):
            value=deepcopy(projection)
            for row in value["rows"]:
                for cell in row["destinations"]:
                    cell["alerts"]=[a for a in cell["alerts"] if a!="morning_return_sample"]
                    if cell["state"]=="local":
                        continue
                    for role in ("outbound","inbound"):
                        d=cell[role]
                        d["alerts"]=[a for a in d["alerts"] if a!="morning_return_sample"]
                        for field in ("rail_composition","sample_departure","sample_arrival"):
                            d["details"].pop(field,None)
            return value

        found={}
        for bases in (["colmar","selestat","strasbourg","mulhouse","saint_louis"],
                      ["colmar","saverne","metz"]):
            projection=project_selected_logistics(result,scope,bases,result["destinations"],
                                                   rec06_overlay=options["rec06_overlay"])
            with patch("practical_trip_comparison_model.direction",side_effect=without_rail_detail):
                without=project_selected_logistics(result,scope,bases,result["destinations"],
                                                     rec06_overlay=options["rec06_overlay"])
            self.assertEqual(strip_presentation(projection),without)
            self.assertEqual(result,original)
            for row in projection["rows"]:
                for cell in row["destinations"]:
                    if cell["state"]=="local":
                        continue
                    for role in ("outbound","inbound"):
                        d=cell[role]
                        ref=d["reference"]
                        record=by_pair.get(pair(ref["origin_id"],ref["destination_id"]))
                        if not record or record["kind"]!=COMPOSED_KIND or record["composition_id"].startswith("data53-gtfs-"):
                            continue
                        if d["state"]!="classified" or any(record.get(a)!=ref.get(b) for a,b in (
                            ("source_url","source_url"),("duration_min","minutes"),("duration_kind","duration_kind"))):
                            continue
                        self.assertIn("rail_composition",d["details"],record["composition_id"])
                        self.assertFalse(d["valid_for_2027"])
                        found[row["base_id"],cell["destination_id"],role]=(
                            record["composition_id"],"morning_return_sample" in d["alerts"])
        self.assertEqual(len(found),36)
        self.assertEqual(sum(k[2]=="inbound" for k in found),31)
        self.assertEqual(sum(v[1] for v in found.values()),5)
        self.assertTrue(all(k[2]=="inbound" for k,v in found.items() if v[1]))


class REC14BProximityTest(TestCase):
    def test_inclusive_counts_and_scope_conservation(self):
        from practical_trip_comparison_ui import proximity_counts, proximity_html, cumulative_counts
        cells=[make_cell("a",str(m),m) for m in (60,61,90,91,120,121,180,181)]
        cells += [make_cell("a","local",local=True),make_cell("a","one",60,missing=True)]
        divergent=make_cell("a","divergent",90)
        divergent["inbound"]["alerts"].append("material_context_divergence")
        cells.append(divergent)
        incompatible=make_cell("a","different",90)
        incompatible["state"]="two_directions_incompatible"
        incompatible["effort"]=None
        cells.append(incompatible)
        unknown=make_cell("a","missing",60)
        unknown["outbound"]["state"]="unknown"
        unknown["outbound"]["minutes"]=None
        cells.append(unknown)
        row={"base_id":"a","destinations":cells}
        before=deepcopy(row)
        result=proximity_counts(row)
        self.assertEqual(cumulative_counts([60,90,120,180]),(1,2,3,4))
        self.assertEqual(result["outbound"]["counts"],(2,6,8,10))
        self.assertEqual(result["both"]["counts"],(1,4,6,8))
        self.assertEqual(result["both"]["classified_counts"],(1,5,7,9))
        self.assertEqual(result["both"]["unknown"],2)
        self.assertEqual(result["both"]["divergent"],1)
        self.assertEqual(result["both_with_caveats"],(0,1,1,1))
        for role in ("outbound","both"):
            r=result[role]
            self.assertEqual(r["counts"][-1]+r["over_180"]+r["unknown"]+r["divergent"],
                             result["nonlocal"])
            self.assertEqual(tuple(sorted(r["counts"])),r["counts"])
        self.assertEqual(result["local"],1)
        self.assertEqual(row,before)
        html=proximity_html(result)
        self.assertIn('data-field="proximity_both_90"',html)
        self.assertIn("1 divergentes excluídos por faixa de esforço",html)
        self.assertIn("acima de 3h em pelo menos um sentido",html)
        self.assertIn("não bate-volta confirmado",html)
        self.assertEqual(proximity_html(proximity_counts({"destinations":[cells[8]]})),"")

    def test_context_threshold_caveats_and_equivalence_subsets(self):
        from practical_trip_comparison_ui import proximity_counts, proximity_html
        from practical_trip_comparison_model import context_crosses_limit
        from xml.etree import ElementTree as ET
        inside=make_cell("a","inside",59)
        inside["outbound"]["context"]=[{"observation":{"duration_min":61}}]
        outside=make_cell("a","outside",121)
        outside["inbound"]["context"]=[{"observation":{"duration_min":122},
                                       "original":{"duration_min":119}}]
        both=make_cell("a","both",119)
        both["inbound"]["context"]=[{"observation":{"duration_min":118},
                                    "original":{"duration_min":121}}]
        both["state"]="two_directions_incompatible"
        both["effort"]=None
        row={"destinations":[inside,outside,both]}
        original=deepcopy(row)
        p=proximity_counts(row)
        self.assertTrue(context_crosses_limit(inside["outbound"],60))
        self.assertTrue(context_crosses_limit(outside["inbound"],120))
        self.assertTrue(context_crosses_limit(both["inbound"],120))
        self.assertFalse(context_crosses_limit(inside["outbound"],90))
        for role in ("outbound","both"):
            self.assertEqual(p[role]["counts"],(1,1,2,3))
            self.assertEqual(p[role]["divergent"],0)
        self.assertEqual(p["outbound"]["with_caveats"],(1,0,0,0))
        self.assertEqual(p["both"]["with_caveats"],(1,0,1,1))
        self.assertEqual(p["both"]["outside_limit_disputed"],(0,0,1,0))
        self.assertEqual(p["outbound"]["outside_limit_disputed"],(0,0,0,0))
        self.assertEqual(p["both_with_caveats"],(0,0,1,1))
        root=ET.fromstring(proximity_html(p))
        self.assertEqual(root.find('.//span[@data-field="proximity_both_60"]').text,"1")
        self.assertEqual(root.find('.//span[@data-field="proximity_both_120"]/../small').text,"(1)")
        self.assertIn("Entre parênteses: dos contados",proximity_html(p))
        self.assertIn("Ida e retorno: 2h: 1",proximity_html(p))
        self.assertEqual(row,original)

    def test_public_colmar_selestat_and_existing_projection(self):
        from rec06_base_research_model import current_projection_options
        from rec13a_discovery_model import project_discovery
        from practical_trip_comparison_ui import proximity_counts
        from ux136d_summary_presentation import logistics_facts
        discovery=build_exploration_discovery()
        interests,scope=public_scope(discovery,False)
        options=current_projection_options()
        result=recommend_bases(interests,scope,discovery=discovery,
            research=load_research(include_candidates=True),projection_options=options)
        original=deepcopy(result)
        groups=project_discovery(result)
        expected={"colmar":(3,4,5,7),"selestat":(5,7,7,9)}
        for bases in (["colmar","selestat"],["colmar","selestat","metz","strasbourg","mulhouse"]):
            projected=project_selected_logistics(result,scope,bases,result["destinations"],
                rec06_overlay=options["rec06_overlay"])
            before=deepcopy(projected)
            for row in projected["rows"]:
                p=proximity_counts(row)
                self.assertEqual(logistics_facts(row)["proximity"],p)
                self.assertEqual(p["nonlocal"],row["coverage"]["nonlocal"])
                self.assertEqual(p["outbound"]["counts"][1],distribution(row)["near"])
                for role in ("outbound","both"):
                    r=p[role]
                    self.assertEqual(r["counts"][-1]+r["over_180"]+r["unknown"]+r["divergent"],
                                     p["nonlocal"])
                    self.assertTrue(all(0<=c<=n for c,n in zip(r["with_caveats"],r["counts"])))
                    self.assertTrue(all(0<=c<=p["nonlocal"]-n for c,n in
                                        zip(r["outside_limit_disputed"],r["counts"])))
                if row["base_id"] in expected:
                    self.assertEqual(p["both"]["classified_counts"],expected[row["base_id"]])
            self.assertEqual(projected,before)
        self.assertEqual(result,original)
        self.assertEqual(project_discovery(result),groups)
