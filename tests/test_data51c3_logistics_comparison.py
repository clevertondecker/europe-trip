"""DATA51C3: common scope, shared model, and live producer integration."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock

from practical_trip_comparison_model import common_baskets, outing, project_selected_logistics
from rec12c_grouped_outings_model import project_independent_references, outside_matrix_pairs, _index
from tools.audit_data51a_decision_readiness import public_scope
from recommendation_scope_model import confirm_scope
from base_research_expanded_model import load_research
from trip01_supplemental_discovery import build_exploration_discovery
from base_recommendation_model import recommend_bases
from rec06_base_research_model import load_rec06
from practical_trip_comparison_ui import (practical_matrix_html, distribution, distribution_html,
    contrast_rows, grouped_contrasts, balanced_groups, indicative_examples, mandatory_pending, overnight_candidates)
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
            with self.assertRaises(ValueError):
                project_selected_logistics(result,{**scope,"destination_ids":[]},bases,
                    result["destinations"],rec06_overlay=self.overlay)
