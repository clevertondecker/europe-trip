import unittest
from copy import deepcopy
from datetime import date,timedelta
from housing_assisted_model import (REQUIRED, window, search_url, listing_identity,
    compatibility, normalize, upsert, encode, decode, market_projection)
from housing_assisted_ui import reset_context
from rec08_economic_comparison_model import project_economics, planning_references
from base_research_expanded_model import load_research

BASES=["mulhouse","strasbourg","colmar"]
WINDOW=("2027-01-10","2027-03-10")


def sample(base="mulhouse",ident="123",total=1500,**extra):
    return {"base_id":base,"source_url":"https://www.airbnb.com/rooms/"+ident+"?tracking=private",
            "name":"Synthetic test accommodation","checkin":WINDOW[0],"checkout":WINDOW[1],
            "checked_at":"2026-11-01","travelers":2,"currency":"EUR","total":total,
            "mandatory_fees_included":True,**dict.fromkeys(REQUIRED,True),**extra}


class HousingAssistedTests(unittest.TestCase):
    def test_session_market_inputs_is_scoped_and_read_only(self):
        from unittest.mock import patch
        from housing_assisted_ui import session_market_inputs
        plan={"plan_id":"test-trip"}
        records=upsert([],sample(),BASES)
        state={"rec03a_identity":"owner:test","housing01_context":("owner:test","test-trip"),
               "housing01_records":records,"housing01_window":WINDOW,
               "housing01_restore_attempted":True,"housing01_dirty":True}
        before=deepcopy(state)
        with patch("housing_assisted_ui._restore_once") as restore, \
                patch("housing_assisted_ui._invalidate_adopted") as invalidate:
            snapshot=session_market_inputs(state,plan)
            self.assertEqual(snapshot["market_observations"],records)
            self.assertFalse(snapshot["can_restore"])
            snapshot["market_observations"][0]["name"]="local copy"
            self.assertEqual(session_market_inputs(state,{"plan_id":"other"})["market_observations"],[])
            self.assertEqual(session_market_inputs({**state,"rec03a_identity":"owner:other"},plan)["market_observations"],[])
            restore.assert_not_called()
            invalidate.assert_not_called()
        self.assertEqual(state,before)

    def test_explicit_recovery_failure_retry_and_context_are_safe(self):
        from unittest.mock import Mock,patch
        from housing_assisted_ui import recover_session_market,session_market_inputs
        from private_continuity_store import StorageUnavailable
        plan={"plan_id":"trip-test"}
        rows=upsert([],sample(),BASES)
        state={"rec03a_identity":"owner:a","housing01_context":("owner:a","other-trip"),
               "housing01_records":rows,"housing01_window":WINDOW}
        remote=Mock()
        remote.load.side_effect=[StorageUnavailable("offline"),(encode(rows,BASES,WINDOW),17)]
        with patch("housing_assisted_ui.st.session_state",state), \
                patch("housing_assisted_ui._store",return_value=remote), \
                patch("housing_assisted_ui._catalog",return_value=BASES), \
                patch("housing_assisted_ui._invalidate_adopted") as invalidate:
            before=deepcopy(state)
            recover_session_market(plan)
            self.assertEqual(session_market_inputs(state,plan)["restore_status"],"unavailable")
            self.assertTrue(session_market_inputs(state,plan)["can_restore"])
            self.assertEqual({k:v for k,v in state.items() if k!="housing01_restore_feedback"},before)
            invalidate.assert_not_called()
            self.assertEqual(session_market_inputs(state,{"plan_id":"unrelated"})["restore_status"],"not_loaded")
            recover_session_market(plan)
            self.assertEqual(session_market_inputs(state,plan)["restore_status"],"loaded")
            self.assertEqual(state["housing01_records"],rows)
            self.assertEqual(state["housing01_generation"],17)
            self.assertFalse(state["housing01_dirty"])
            self.assertEqual(remote.load.call_count,2)
            recover_session_market(plan)
            self.assertEqual(remote.load.call_count,2)
            remote.save.assert_not_called()

    def test_recovery_never_replaces_dirty_session_or_reads_without_owner(self):
        from unittest.mock import patch
        from housing_assisted_ui import recover_session_market,session_market_inputs
        plan={"plan_id":"trip-test"}
        rows=upsert([],sample(),BASES)
        state={"rec03a_identity":"owner:a","housing01_context":("owner:a","trip-test"),
               "housing01_records":rows,"housing01_dirty":True}
        before=deepcopy(state)
        with patch("housing_assisted_ui.st.session_state",state),patch("housing_assisted_ui._store") as store:
            recover_session_market(plan)
            recover_session_market({"plan_id":"other-trip"})
            self.assertEqual(state,before)
            state["rec03a_identity"]=None
            recover_session_market(plan)
            self.assertEqual(session_market_inputs(state,plan)["restore_status"],"unauthorized")
            self.assertEqual(session_market_inputs(state,plan)["market_observations"],[])
            store.assert_not_called()

    def test_discarded_session_allows_only_explicit_recovery(self):
        from unittest.mock import Mock,patch
        from housing_assisted_ui import _restore_once,recover_session_market,session_market_inputs
        context=("owner:a","trip-test")
        plan={"plan_id":"trip-test"}
        state={"rec03a_identity":context[0],"housing01_context":context,
               "housing01_records":[],"housing01_dirty":False,"housing01_loaded":False,
               "housing01_restore_attempted":True,"housing01_restore_feedback":(context,"discarded")}
        store=Mock()
        store.load.return_value=None
        with patch("housing_assisted_ui.st.session_state",state),patch("housing_assisted_ui._store",return_value=store):
            _restore_once(context,BASES)
            store.load.assert_not_called()
            self.assertEqual(session_market_inputs(state,plan)["restore_status"],"not_loaded")
            self.assertTrue(session_market_inputs(state,plan)["can_restore"])
            recover_session_market(plan)
            store.load.assert_called_once()
            self.assertEqual(session_market_inputs(state,plan)["restore_status"],"empty")

    def test_window(self):
        start=date(2027,12,1)
        for n in (56,60,64,75):
            self.assertEqual(window(start.isoformat(),(start+timedelta(days=n)).isoformat()),n)
        for a,b in (("2027-01-10","2027-01-10"),("2027-01-10","2026-12-10"),
                    ("2027-01-10","2027-10-10")):
            with self.assertRaises(ValueError): window(a,b)
        self.assertIn("B%C3%A2le--Suisse",search_url("Bâle","Suisse",*WINDOW))
        self.assertIn("adults=2",search_url("Colmar","France",*WINDOW))

    def test_identity_and_tri_state(self):
        self.assertEqual(listing_identity("https://www.airbnb.fr/rooms/123?token=abc"),
                         ("123","https://www.airbnb.com/rooms/123"))
        for url in ("https://www.airbnb.com.evil/rooms/123","http://airbnb.com/rooms/123",
                    "https://airbnb.com/rooms/123/extra","https://user@airbnb.com/rooms/123"):
            with self.assertRaises(ValueError): listing_identity(url)
        row=normalize(sample(separate_workspace=False),BASES)
        self.assertEqual(compatibility(row)["state"],"compatible")
        self.assertEqual(compatibility(normalize(sample(private_bathroom=None),BASES))["state"],"pending")
        self.assertEqual(compatibility(normalize(sample(private_entire_unit=False),BASES))["state"],"incompatible")

    def test_private_collection_and_market(self):
        rows=upsert([],sample(),BASES)
        with self.assertRaises(ValueError): upsert(rows,sample(currency="CHF"),BASES)
        self.assertEqual(decode(encode(rows,BASES),BASES),rows)
        for r in [sample(ident="124",total=1800),sample(ident="125",total=100,mandatory_fees_included=None),
                  sample(ident="126",total=200,wifi_advertised=False),
                  sample(ident="127",total=300,checkin="2027-05-01",checkout="2027-07-01"),
                  sample(base="colmar",ident="128",total=2000,currency="CHF",refundable_deposit=500)]:
            rows=upsert(rows,r,BASES)
        before=deepcopy(rows)
        p=market_projection(rows,BASES,WINDOW)
        self.assertEqual(p["mulhouse"]["range_brl"],[9450,11340])
        self.assertEqual(len(p["mulhouse"]["priced"]),2)
        self.assertEqual(p["mulhouse"]["other_window_count"],1)
        self.assertIsNone(p["strasbourg"]["range_brl"])
        self.assertEqual(p["colmar"]["range_brl"],[14200,14200])
        self.assertEqual(rows,before)
        for val in (True,-1,"NaN","Infinity"):
            with self.assertRaises(ValueError): normalize(sample(total=val),BASES)

    def test_rec08_does_not_promote_market_to_documented(self):
        research=load_research(include_candidates=True)
        args=dict(research=research)
        plain=project_economics(["mulhouse"],["colmar"],**args)
        market=project_economics(["mulhouse"],["colmar"],**args,
                                  market_observations=[sample()],market_window=WINDOW)
        a,b=plain["cities"]["mulhouse"],market["cities"]["mulhouse"]
        self.assertEqual(a["documented_ranges_brl"],b["documented_ranges_brl"])
        self.assertEqual(a["complete_cost_range_brl"],b["complete_cost_range_brl"])
        self.assertEqual(b["housing"]["assisted_market"]["range_brl"],[9450,9450])
        self.assertTrue(any(x.get("market_observation") for x in planning_references(b,market["basket"])))

    def test_identity_and_plan_reset(self):
        s={"rec03a_identity":"owner:a","advisor_plan":{"plan_id":"a"}}
        reset_context(s,s["advisor_plan"])
        s["housing01_records"]=[sample()]
        s["housing01_dirty"]=True
        s["housing01_widget"]="private"
        reset_context(s,{"plan_id":"b"})
        self.assertNotIn("housing01_records",s)
        self.assertNotIn("housing01_widget",s)
        s["housing01_records"]=[sample()]
        s["rec03a_identity"]="owner:b"
        reset_context(s,{"plan_id":"b"})
        self.assertNotIn("housing01_records",s)

    def test_archive_window_migration_and_stats(self):
        import json
        from housing_assisted_model import decode_archive,stable_id,pasted_listing
        rows=upsert([],sample(),BASES)
        rows=upsert(rows,sample(ident="124",total=1800),BASES)
        self.assertEqual(decode_archive(encode(rows,BASES,WINDOW),BASES),(rows,WINDOW))
        old=json.dumps({"schema_version":1,"observations":rows}).encode()
        self.assertEqual(decode_archive(old,BASES),(rows,WINDOW))
        other=upsert(rows,sample(ident="125",checkin="2027-05-01",checkout="2027-07-01"),BASES)
        legacy=json.dumps({"schema_version":1,"observations":other}).encode()
        self.assertIsNone(decode_archive(legacy,BASES)[1])
        p=market_projection(rows,BASES,WINDOW)["mulhouse"]
        self.assertEqual(p["total_stats_brl"],{"min":9450,"median":10395,"max":11340})
        self.assertEqual(p["researched"],2)
        self.assertEqual(stable_id(rows[0]),stable_id(list(reversed(rows))[1]))
        self.assertEqual(pasted_listing("Anúncio: https://www.airbnb.fr/rooms/123?private=1"),
                         "https://www.airbnb.com/rooms/123")
        self.assertIsNone(normalize(sample(internet_verified=True),BASES)["internet_verified"])

    def test_financial_reference_replacement_and_adjustment(self):
        from unittest.mock import patch
        from rec08_economic_comparison_ui import _adopt_market,_adopt,_save_city,_adjust_same_housing,clear_market_adoptions
        state={"rec08_hypotheses":{"mulhouse":{"deposit":900,"fees":{"amount":45,"basis":"manual_hypothesis"},
               "utilities_internet":{"amount":22,"basis":"manual_hypothesis"}}},
               "rec08_hypotheses_context":"ctx"}
        base="mulhouse";key="rec08_ctx"
        opt={"amount_eur":1500,"source_url":"https://www.airbnb.com/rooms/123",
             "limitations":"Market reference","observation_id":"stable","market_window":list(WINDOW),"deposit_eur":200}
        with patch("rec08_economic_comparison_ui.st.session_state",state):
            _adopt_market(base,opt,key)
            row=state["rec08_hypotheses"][base]
            self.assertEqual(row["fees"]["amount"],0)
            self.assertEqual(row["deposit"],200)
            self.assertNotIn("utilities_internet",row)
            state["adjust"]="1600"
            _adjust_same_housing(base,key,"adjust")
            self.assertEqual(state["rec08_hypotheses"][base]["housing"]["housing_origin"]["observation_id"],"stable")
            self.assertEqual(state["rec08_hypotheses"][base]["deposit"],200)
            state[key+"_"+base+"_housing"]="1900"
            _save_city(base,["housing","fees","utilities_internet"],key+"_"+base+"_deposit",key)
            row=state["rec08_hypotheses"][base]
            self.assertEqual(row["housing"]["basis"],"manual_hypothesis")
            self.assertIsNone(row["fees"])
            self.assertIsNone(row["deposit"])
            _adopt_market(base,opt,key)
            _adopt(base,"housing",1700,"https://example.org/offer","Historical reference",key)
            row=state["rec08_hypotheses"][base]
            self.assertNotIn("deposit",row)
            self.assertNotIn("fees",row)
            _adopt_market(base,opt,key)
            self.assertTrue(clear_market_adoptions(state))
            self.assertNotIn("housing",state["rec08_hypotheses"][base])

    def test_recovery_with_mocked_store(self):
        from unittest.mock import Mock,patch
        from housing_assisted_ui import _restore_once
        from private_continuity_store import StorageConflict
        rows=upsert([],sample(),BASES)
        remote=Mock()
        remote.load.return_value=(encode(rows,BASES,WINDOW),17)
        state={"rec03a_identity":"owner:a"}
        ctx=reset_context(state,{"plan_id":"trip-test"})
        with patch("housing_assisted_ui.st.session_state",state),patch("housing_assisted_ui._store",return_value=remote):
            _restore_once(ctx,BASES)
            self.assertEqual(state["housing01_window"],WINDOW)
            self.assertEqual(state["housing01_records"],rows)
            self.assertEqual(state["housing01_generation"],17)
            self.assertFalse(state["housing01_dirty"])
            _restore_once(ctx,BASES)
            remote.load.assert_called_once()
        state={}
        with patch("housing_assisted_ui.st.session_state",state),patch("housing_assisted_ui._store",return_value=remote):
            remote.load.side_effect=StorageConflict("conflict")
            _restore_once(ctx,BASES)
            self.assertNotIn("housing01_loaded",state)
            self.assertIn("housing01_notice",state)

    def test_apptest_research_register_edit_recover_compare(self):
        from streamlit.testing.v1 import AppTest
        from unittest.mock import patch
        from housing_assisted_model import decode_archive,stable_id
        from private_continuity_store import StorageConflict
        from datetime import date
        class Store:
            def __init__(self):
                self.data=None
                self.generation=None
            def load(self):
                return (self.data,self.generation) if self.data else None
            def save(self,raw,expected_generation):
                if expected_generation!=self.generation:
                    raise StorageConflict("conflict")
                self.generation=(self.generation or 0)+1
                self.data=raw
                return self.generation
        store=Store()
        script="""
import streamlit as st
from housing_assisted_ui import render_city_housing, market_inputs
from rec08_economic_comparison_model import project_economics
from rec08_economic_comparison_ui import render_manual_basket
from base_research_expanded_model import load_research
from trip_plan_model import new_plan
if "advisor_plan" not in st.session_state:
    st.session_state["advisor_plan"]=new_plan()
st.session_state["rec03a_identity"]="owner:test"
view=st.radio("Test view",["Pesquisa","Comparação"])
if view=="Pesquisa":
    render_city_housing({"id":"mulhouse","name":"Mulhouse","country":"France"})
else:
    plan=st.session_state["advisor_plan"]
    result=project_economics(["mulhouse"],["colmar"],research=load_research(include_candidates=True),
                             plan=plan,**market_inputs(plan))
    render_manual_basket(result)
"""
        def widget(app,kind,label):
            return next(x for x in getattr(app,kind) if x.label==label)
        def check(app):
            self.assertFalse(app.exception,str(app.exception))
        with patch("housing_assisted_ui._store",return_value=store):
            app=AppTest.from_string(script,default_timeout=90).run()
            check(app)
            widget(app,"date_input","Entrada da pesquisa (todas as bases)").set_value(date(2028,4,1))
            widget(app,"date_input","Saída da pesquisa").set_value(date(2028,6,5))
            widget(app,"button","Usar janela de pesquisa").click().run()
            check(app)
            widget(app,"text_input","Link individual do anúncio").set_value("https://www.airbnb.com/rooms/123")
            widget(app,"text_input","Nome do imóvel").set_value("Synthetic test accommodation")
            widget(app,"text_input","Total da estadia (não diária ou mensalidade)").set_value("1500")
            widget(app,"date_input","Data da consulta").set_value(date(2027,1,1))
            for label in ["Imóvel inteiro","Banheiro privativo","Wi-Fi",
                          "Espaço adequado para duas pessoas (pode ser compartilhado)","Capacidade para dois adultos",
                          "Total inclui todas as taxas e impostos obrigatórios"]:
                widget(app,"selectbox",label).select(True)
            widget(app,"button","Salvar anúncio nesta sessão").click().run()
            check(app)
            self.assertEqual(len(app.session_state["housing01_records"]),1)
            widget(app,"selectbox","Registrar ou editar anúncio").select_index(1).run()
            check(app)
            widget(app,"text_input","Total da estadia (não diária ou mensalidade)").set_value("1600")
            widget(app,"button","Salvar anúncio nesta sessão").click().run()
            check(app)
            self.assertEqual(app.session_state["housing01_records"][0]["total"],1600)
            widget(app,"button","Salvar pesquisa na nuvem privada").click().run()
            check(app)
            rows,selected=decode_archive(store.data,BASES)
            self.assertEqual(selected,("2028-04-01","2028-06-05"))
            self.assertEqual(rows[0]["total"],1600)
            # Reopen a session using the same plan identity.
            recovered=AppTest.from_string(script,default_timeout=90)
            recovered.session_state["advisor_plan"]=deepcopy(app.session_state["advisor_plan"])
            recovered.run()
            check(recovered)
            self.assertEqual(recovered.session_state["housing01_window"],selected)
            self.assertEqual(recovered.session_state["housing01_records"],rows)
            widget(recovered,"radio","Test view").set_value("Comparação").run()
            check(recovered)
            widget(recovered,"checkbox","Comparar estimativas próprias").check().run()
            check(recovered)
            ref=widget(recovered,"selectbox","Referência de imóvel (não é cotação)")
            ref.select(stable_id(rows[0])).run()
            check(recovered)
            widget(recovered,"button","Usar referência Airbnb nesta pesquisa").click().run()
            check(recovered)
            hypothesis=recovered.session_state["rec08_hypotheses"]["mulhouse"]
            self.assertEqual(hypothesis["housing"]["housing_origin"]["observation_id"],stable_id(rows[0]))
            self.assertEqual(hypothesis["fees"]["amount"],0)
            self.assertNotIn("deposit",hypothesis)
            with self.assertRaises(StorageConflict):
                store.save(store.data,0)

    def test_pasted_listing_url_boundaries(self):
        from housing_assisted_model import pasted_listing
        canonical="https://www.airbnb.com/rooms/123"
        for text in (
            canonical+"?source_impression_id=s123&guests=2",
            "antes "+canonical+"?source=s depois",
            "antes\n"+canonical+"?source=s\ndepois",
            'Texto "'+canonical+'", depois.',
            canonical+"\n"+canonical+"?source=other",
        ):
            with self.subTest(text=text):
                self.assertEqual(pasted_listing(text),canonical)
        for text in (
            canonical+" https://www.airbnb.com/rooms/124",
            "https://www.airbnb.com.evil/rooms/123",
            "https://airbnb.com@evil.example/rooms/123",
            "https://evil.example/rooms/123",
            "https://www.airbnb.com/search",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError): pasted_listing(text)

    def test_market_brl_and_deposit(self):
        from housing_assisted_model import market_amount_brl
        from rec08_economic_comparison_model import planning_references
        from official_budget_model import REFERENCE_EUR_BRL
        rows=upsert([],sample(total=9450,currency="BRL",refundable_deposit=630),BASES)
        rows=upsert(rows,sample(ident="124",total=1800),BASES)
        rows=upsert(rows,sample(ident="125",total=1200,currency="USD"),BASES)
        rows=upsert(rows,sample(ident="126",total=1200,currency="GBP"),BASES)
        p=market_projection(rows,BASES,WINDOW)["mulhouse"]
        self.assertEqual(p["researched"],4)
        self.assertEqual(len(p["priced"]),2)
        self.assertEqual(p["total_stats_brl"],{"min":9450,"median":10395,"max":11340})
        brl=next(r for r in p["priced"] if r["currency"]=="BRL")
        self.assertEqual(brl["total"],9450)
        self.assertEqual(brl["total_eur"],round(9450/REFERENCE_EUR_BRL,2))
        self.assertEqual(market_amount_brl(0,"BRL"),0)
        self.assertIsNone(market_amount_brl(100,"GBP"))
        options=planning_references({"housing":{"rec06_listings":[],"historical_offers":[],"assisted_market":p}},{"nights":brl["nights"]})
        self.assertEqual(next(o for o in options if o["deposit_eur"] is not None)["deposit_eur"],round(630/REFERENCE_EUR_BRL,2))

    def test_selective_market_invalidation(self):
        from housing_assisted_ui import _set_archive
        from housing_assisted_model import stable_id
        from copy import deepcopy
        a=sample(base="mulhouse",ident="123")
        b=sample(base="strasbourg",ident="124")
        c=sample(base="colmar",ident="125")
        rows=upsert(upsert([],a,BASES),b,BASES)
        def adopted(r):
            return {"housing":{"amount":1500,"basis":"planning_estimate",
                    "housing_origin":{"kind":"market","observation_id":stable_id(r)}},
                    "fees":{"amount":0},"deposit":100,"groceries":{"amount":200}}
        state={"housing01_records":rows,"housing01_window":WINDOW,
               "rec08_hypotheses":{r["base_id"]:adopted(r) for r in rows}}
        before=deepcopy(state["rec08_hypotheses"])
        updated=upsert(rows,c,BASES)
        _set_archive(state,updated,WINDOW)
        self.assertEqual(state["rec08_hypotheses"],before)
        _set_archive(state,list(reversed(updated)),WINDOW)
        self.assertEqual(state["rec08_hypotheses"],before)
        updated=upsert(updated,{**a,"total":1600},BASES,replace=True)
        _set_archive(state,updated,WINDOW)
        self.assertEqual(state["rec08_hypotheses"]["strasbourg"],before["strasbourg"])
        self.assertEqual(state["rec08_hypotheses"]["mulhouse"],{"groceries":{"amount":200}})
        state["rec08_hypotheses"]["mulhouse"]=adopted(updated[-1])
        _set_archive(state,[r for r in updated if r["base_id"]!="mulhouse"],WINDOW)
        self.assertNotIn("housing",state["rec08_hypotheses"]["mulhouse"])
        _set_archive(state,updated,("2027-05-01","2027-07-01"))
        self.assertNotIn("housing",state["rec08_hypotheses"]["strasbourg"])
