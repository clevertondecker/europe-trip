import unittest
from copy import deepcopy
from log01d_fare_planning_model import _direction, project_fare_planning, regional_price_options
from tools.log01d_fare_audit import measure


def fare(amount):
    return {"status":"observed_calendar","currency":"EUR","passengers":1,"direction":"oneway",
            "kind":"advertised_from","transport_mode":"rail_label","fare_class":"second",
            "amount_minor":amount,"source_url":"https://www.sncf-connect.com/train/trajet/lille/paris",
            "travel_date":"2026-12-05","researched_at":"2026-11-28"}


def visit(dest,out=(),back=(),local=False,kind="hypothetical_one_visit"):
    return {"destination_id":dest,"local":local,"visit":{"kind":kind},
            "outbound_references":list(out),"inbound_references":list(back),
            "legacy_outbound":[],"legacy_inbound":[]}


def projection(rows):
    return {"base_ids":list(rows),"cities":{b:{"name":b,"intercity":{"visits":v}} for b,v in rows.items()}}


class FarePlanningTests(unittest.TestCase):
    def test_inventory(self):
        m=measure()
        print("LOG01D_INVENTORY",m)
        self.assertEqual(m["union_pairs"],m["overlap_primary"]+m["additional_pairs"])
        self.assertLessEqual(m["calendar_pairs"],m["calendar_rows"]+m["return_rows"]+m["additional_directional_rows"])
        self.assertLessEqual(m["legacy_qualified_references"]+m["legacy_rejected_rows"],m["legacy_raw_rows"])
        self.assertLessEqual(m["complete_roundtrip"],m["quotes"])
        self.assertLessEqual(m["priced_couple_products"],m["products"])
        self.assertLessEqual(m["bidirectional_relationships"]*2,m["union_pairs"])

    def test_core_coverage(self):
        from tools.log01d_fare_audit import measure_core
        m=measure_core()
        print("LOG01D_CORE",m)
        self.assertEqual(m["pairs"],m["bases"]*m["destinations"])
        self.assertEqual(m["pairs"],sum(m.get(k,0) for k in
            ("local_intercity_only","two_direction_indicative","one_direction_only","pending","grouping_unresolved")))
        self.assertEqual(m.get("outbound_priced",0)+m.get("inbound_priced",0),
                         2*m.get("two_direction_indicative",0)+m.get("one_direction_only",0))

    def test_direction_and_precedence(self):
        legacy={"mode":"rail","fare_from_eur_person_oneway":9,"fare_conditions":"advertised_from_conditional",
                "source_url":"https://www.bahn.de/test","fare_source_url":"https://www.bahn.de/price",
                "fare_original_notes":"Tarifa anunciada desde, não normal comprovada.",
                "fare_source_scope":"explicit_fare_page","evidence_date":"2026-11-28"}
        self.assertEqual(_direction([fare(1600),fare(1900),fare(1600)],[legacy])["range_eur"],[32,38])
        self.assertEqual(_direction([], [legacy])["range_eur"],[18,18])
        self.assertEqual(_direction([], [legacy])["references"][0]["source_url"],legacy["fare_source_url"])
        restricted=dict(legacy,fare_original_notes="Exige Carte Fluo")
        self.assertIsNone(_direction([], [restricted,legacy])["range_eur"])
        self.assertEqual(len(_direction([], [restricted,legacy])["rejected"]),2)
        self.assertIsNone(_direction([], [dict(legacy,fare_original_notes="Preço de revendedor")])["range_eur"])
        self.assertIsNone(_direction([], [dict(legacy,fare_original_notes="")])["range_eur"])
        self.assertIsNone(_direction([dict(fare(1600),status="divergent_price")],
                     [dict(legacy,fare_conditions="discount_carte_fluo")])["range_eur"])

    def test_pair_partial_local_and_grouping(self):
        p=projection({"a":[visit("paris",[fare(1600)],[fare(3000)]),visit("x",[fare(1000)]),
                           visit("y",[fare(1000)],[fare(1000)],kind="grouping_unresolved")],
                      "b":[visit("paris",local=True),visit("x",[fare(500)],[fare(600)]),
                           visit("y",[fare(1000)],[fare(1000)],kind="grouping_unresolved")]})
        before=deepcopy(p)
        result=project_fare_planning(p)
        a=result["cities"]["a"]
        self.assertEqual(a["observed_legs_eur"],[112,112])
        self.assertEqual(a["two_direction_subtotal_eur"],[92,92])
        self.assertIsNone(a["visits"]["x"]["two_direction_eur"])
        self.assertIsNone(a["visits"]["y"]["observed_legs_eur"])
        self.assertEqual(result["pairs"][0]["destination_ids"],["paris"])
        self.assertEqual(result["pairs"][0]["difference_range_eur"],[92,92])
        self.assertEqual(result["pairs"][0]["omitted_destination_ids"],["x","y"])
        self.assertFalse(result["applied_to_official_budget"])
        self.assertEqual(p,before)

    def test_real_projection_and_render(self):
        from base_research_expanded_model import load_research
        from rec08_economic_comparison_model import project_economics
        p=project_economics(["lille","strasbourg"],["paris","colmar"],research=load_research(include_candidates=True))
        result=project_fare_planning(p)
        self.assertEqual(result["cities"]["lille"]["visits"]["paris"]["two_direction_eur"],[64,70])
        self.assertEqual(result["cities"]["strasbourg"]["visits"]["paris"]["two_direction_eur"],[152,152])
        self.assertIsNone(result["cities"]["lille"]["visits"]["colmar"]["two_direction_eur"])
        self.assertIsNone(p["cities"]["lille"]["intercity"]["documented_expense_range_brl"])
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_string("""
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import project_economics
from log01d_fare_planning_ui import render_fare_planning
render_fare_planning(project_economics(["lille","strasbourg"],["paris","colmar"],research=load_research(include_candidates=True)))
""",default_timeout=90).run()
        self.assertFalse(app.exception,str(app.exception))
        self.assertTrue(any("Trechos com preço (subtotal)" in t.value.columns for t in app.dataframe))
        app.checkbox(key="fin06c2_common_fares").check().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        table=next(t.value for t in app.dataframe if "Escopo comum" in t.value.columns)
        self.assertEqual(set(table["Destino"]),{"paris","colmar"})
        self.assertEqual(table.loc[table["Destino"]=="paris","Escopo comum"].iloc[0],"Incluído")
        self.assertEqual(table.loc[table["Destino"]=="colmar","Escopo comum"].iloc[0],"Omitido")

    def test_products_are_alternatives(self):
        from data26b1_fare_reference_model import load_fare_references
        from log01d_fare_planning_model import corridor_candidates
        products=regional_price_options(load_fare_references()["regional_products"])
        by_id={p["id"]:p for p in products}
        self.assertEqual(by_id["dual_1"]["couple_amount"],29.60)
        self.assertEqual(by_id["fluo_group_weekend"]["couple_amount"],40)
        self.assertNotIn("dual_2_family",by_id)
        self.assertEqual(set(corridor_candidates("freiburg","mulhouse",products)),{"dual_1","dual_2_rvf","dual_2_combi_rvf"})
        self.assertEqual(by_id["dual_2_rvf"]["couple_amount"],28.10)
        self.assertEqual(by_id["dual_2_combi_rvf"]["couple_amount"],35.10)
        self.assertFalse(corridor_candidates("luxembourg","trier",products))


    def test_actual_restricted_legacy_without_calendar(self):
        from rail_evidence_unified_model import load_rail_evidence
        old=load_rail_evidence()
        data=load_rail_evidence(include_fare_provenance=True)
        self.assertEqual(old["observations"],[
            {k:v for k,v in r.items() if k not in ("fare_source_url","fare_source_scope","fare_original_notes")}
            for r in data["observations"]])
        for pair in (("mulhouse","colmar"),("mulhouse","basel"),("strasbourg","colmar"),("lille","ghent")):
            rows=[r for r in data["by_pair"][pair] if r["mode"]=="rail"
                  and r["fare_from_eur_person_oneway"] is not None]
            self.assertTrue(rows)
            self.assertIsNone(_direction([],rows)["range_eur"],pair)
        rows=data["by_pair"]["offenburg","strasbourg"]
        refs=_direction([], [r for r in rows if r["fare_from_eur_person_oneway"] is not None])["references"]
        self.assertTrue(any(r["source_url"]=="https://www.sncf-connect.com/en-en/train/route/offenburg/strasbourg"
                            for r in refs))


    def test_data47e_and_log01d_coexist_in_comparison(self):
        from streamlit.testing.v1 import AppTest
        script="""
import streamlit as st
from trip_plan_model import new_plan
from base_research_expanded_model import load_research
from rec08_economic_comparison_model import project_economics
from rec08_economic_comparison_ui import render_from_comparison
research=load_research(include_candidates=True)
if "advisor_plan" not in st.session_state:
    st.session_state["advisor_plan"]=new_plan()
plan=st.session_state["advisor_plan"]
result=project_economics(["colmar","strasbourg"],["paris","basel"],research=research,plan=plan)
projection={"destinations":[{"id":"paris","name":"Paris"},{"id":"basel","name":"Basel"}]}
preview=render_from_comparison(projection,research,plan,result=result)
st.write("Prévia integrada: "+str(preview is not None))
"""
        app=AppTest.from_string(script,default_timeout=120).run()
        self.assertFalse(app.exception,str(app.exception))
        self.assertTrue(any("Comparar o custo da estadia" in x.value for x in app.markdown))
        self.assertTrue(any("Deslocamentos interurbanos" in x.value for x in app.markdown))
        self.assertTrue(any("Prévia integrada: True" in x.value for x in app.markdown))
        self.assertEqual(app.session_state["advisor_plan"]["revision"],0)
        self.assertTrue(any(w.key=="data47e_documentary_details" for w in app.checkbox))
