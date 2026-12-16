"""UX3.8 researched-quotation invariants, no payments or baseline writes."""
import unittest
from copy import deepcopy
from datetime import date,timedelta
from decimal import Decimal
from unittest.mock import Mock

from quote_research_model import (
    new_quote,validate_quote,empty_collection,upsert_quote,remove_quote,
    encode_collection,decode_collection,comparable_quotes,quote_difference,
    housing_budget_whatif,cloud_load,cloud_save,normalize_input_amount
)
from private_continuity_store import StorageConflict
from trip_plan_model import new_plan
from rec08_economic_comparison_model import housing_window


class QuoteResearchTests(unittest.TestCase):
    def setUp(self):
        self.plan=new_plan()
        self.before=deepcopy(self.plan)
        window=housing_window(self.plan)
        self.start,self.end=window["checkin"],window["checkout"]

    def quote(self,**changes):
        kw=dict(plan_id=self.plan["plan_id"],name="Apartamento mobiliado",category="housing",
                amount="2850.00",currency="EUR",unit="stay",city_id=self.plan["base_city"],
                quantity=1,travelers=2,start_date=self.start,end_date=self.end,
                researched_at="2026-11-16")
        kw.update(changes)
        return new_quote(**kw)

    def test_crud_independent_and_exportable(self):
        a=self.quote()
        b=self.quote(name="Outra opção",amount="3100.00")
        source=empty_collection()
        after=upsert_quote(upsert_quote(source,a),b)
        self.assertEqual(len(source["quotes"]),0)
        self.assertEqual(after["revision"],2)
        self.assertEqual(len(decode_collection(encode_collection(after))["quotes"]),2)
        revised=deepcopy(a);revised["favorite"]=True
        after=upsert_quote(after,revised)
        self.assertEqual(after["revision"],3)
        self.assertTrue(after["quotes"][0]["favorite"])
        result=remove_quote(after,a["id"])
        self.assertEqual(len(result["quotes"]),1)
        self.assertEqual(self.plan,self.before)

    def test_only_exact_scope_is_comparable(self):
        a=self.quote()
        b=self.quote(amount="2650.00")
        self.assertTrue(comparable_quotes(a,b))
        self.assertEqual(quote_difference(a,b),Decimal("-200.00"))
        self.assertIsNone(quote_difference(a,self.quote(currency="CHF")))
        self.assertIsNone(quote_difference(a,self.quote(unit="month")))
        self.assertIsNone(quote_difference(a,self.quote(start_date="2027-10-01")))
        self.assertEqual(quote_difference(a,self.quote(city_id="strasbourg",amount="3100")),Decimal("250"))
        self.assertIsNone(quote_difference(a,self.quote(city_id=None)))
        self.assertIsNone(quote_difference(self.quote(category="ticket"),self.quote(category="ticket",city_id="strasbourg")))
        # Same city/period/unit is not sufficient to identify the service.
        for category in ("ticket","intercity_train","flight","local_transport","outing"):
            a=self.quote(category=category,name="Serviço A")
            b=self.quote(category=category,name="Serviço B",amount="3100")
            self.assertFalse(comparable_quotes(a,b))
            self.assertIsNone(quote_difference(a,b))
            self.assertEqual(validate_quote(a),a)

    def test_housing_replaces_not_adds_allowance(self):
        quote=self.quote(amount="2850.00")
        result=housing_budget_whatif(quote,self.plan,Decimal("20000.00"),
                                     fx_brl_per_unit="6.30")
        self.assertEqual(result["delta_brl"],"-2045.00")
        self.assertIn("Substituição",result["reason"])
        self.assertEqual(self.plan,self.before)

    def test_housing_rejects_ambiguous_scope(self):
        for change in (dict(city_id=None),dict(travelers=1),
                       dict(quantity=2),dict(category="flight"),
                       dict(unit="night",quantity=2)):
            with self.subTest(change=change):
                r=housing_budget_whatif(self.quote(**change),self.plan,20000,
                                        fx_brl_per_unit="6.30")
                self.assertIsNone(r["delta_brl"])

    def test_alternative_base_and_nonidentical_window(self):
        r=housing_budget_whatif(self.quote(city_id="metz"),self.plan,20000,fx_brl_per_unit="6.30")
        self.assertTrue(r["alternative_base"])
        self.assertEqual(r["delta_brl"],"-2045.00")
        r=housing_budget_whatif(self.quote(start_date="2027-09-29",end_date="2027-11-27"),self.plan,20000,fx_brl_per_unit="6.30")
        self.assertFalse(r["same_plan_window"])
        self.assertEqual(r["estimated_cost_brl"],"17955.00")
        self.assertIsNone(r["delta_brl"])
        self.assertEqual(self.plan,self.before)

    def test_dated_nightly_and_monthly_estimates(self):
        nights=housing_window(self.plan)["nights"]
        self.assertEqual(nights,59)
        for unit,amount,qty,expected in (
            ("night","100",1,"5900.00"),("night","100",59,"5900.00"),
            ("month","1500",1,"2950.00"),("month","1500",2,"3000.00")):
            with self.subTest(unit=unit,qty=qty):
                r=housing_budget_whatif(self.quote(unit=unit,amount=amount,quantity=qty,currency="BRL"),self.plan,20000)
                self.assertEqual(r["estimated_cost_brl"],expected)
                self.assertIsNotNone(r["delta_brl"])

    def test_monthly_comparison_uses_the_same_full_stay_normalization(self):
        a=self.quote(unit="month",amount="1000",quantity=1)
        b=self.quote(unit="month",amount="1100",quantity=1,city_id="metz")
        self.assertEqual(quote_difference(a,b),Decimal("196.67"))
        a=self.quote(unit="month",amount="1000",quantity=2)
        b=self.quote(unit="month",amount="1100",quantity=2,city_id="metz")
        self.assertEqual(quote_difference(a,b),Decimal("200.00"))

    def test_localized_form_amount(self):
        for value in ("2.850,00","2850,00","2850.00"):
            self.assertEqual(normalize_input_amount(value),"2850.00")
        for value in ("2,850.00","2.85,00","NaN","-1","0","1e2"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):normalize_input_amount(value)

    def test_unknown_fx_never_becomes_zero(self):
        self.assertIsNone(housing_budget_whatif(
            self.quote(),self.plan,20000)["delta_brl"])
        self.assertIsNone(housing_budget_whatif(
            self.quote(currency="CHF"),self.plan,20000)["delta_brl"])

    def test_rejects_invalid_amounts_and_untrusted_inputs(self):
        for value in ("NaN","Infinity","-1","0","none","1e999"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):self.quote(amount=value)
        with self.assertRaises(ValueError):self.quote(source_url="javascript:evil")
        with self.assertRaises(ValueError):self.quote(start_date="2027-12-01")
        with self.assertRaises(ValueError):self.quote(travelers=0)
        with self.assertRaises(ValueError):decode_collection(b'{"schema_version":100}')
        with self.assertRaises(ValueError):decode_collection(b"x"*350001)

    def test_cas_uses_generation_without_mutating_local(self):
        store=Mock()
        coll=upsert_quote(empty_collection(),self.quote())
        before=deepcopy(coll)
        store.save.side_effect=StorageConflict("old")
        with self.assertRaises(StorageConflict):cloud_save(store,coll,123)
        self.assertEqual(store.save.call_args.args[1],123)
        self.assertEqual(coll,before)
        store.load.return_value=(encode_collection(coll),15)
        self.assertEqual(cloud_load(store),(coll,15))

    def test_no_auto_payment_or_reservation_status(self):
        quote=self.quote()
        self.assertNotIn("paid",quote)
        self.assertNotIn("reserved",quote)
        self.assertNotIn("payment",quote)
        self.assertEqual(self.plan,self.before)


class QuoteUIStateTests(unittest.TestCase):
    def test_quote_context_clears_only_private_quote_widgets(self):
        from unittest.mock import patch
        import quote_research_ui as ui
        state={"rec03a_identity":"new","ux38_context":("old","old-key"),
               "ux38_quotes":{"private":True},"ux38_generation":1,
               "ux38_new_name":"private","ux38_delete_ack":True,"advisor_plan":{"keep":True}}
        with patch.object(ui.st,"session_state",state):
            ui._quote_context(Mock(key="new-key"))
            self.assertEqual(state,{"rec03a_identity":"new","ux38_context":("new","new-key"),
                                    "advisor_plan":{"keep":True}})
            state["ux38_new_name"]="new draft"
            ui._quote_context(Mock(key="new-key"))
            self.assertEqual(state["ux38_new_name"],"new draft")

    def test_stale_or_empty_quote_selection(self):
        from unittest.mock import patch
        import quote_research_ui as ui
        state={"selection":"deleted","other":"keep"}
        with patch.object(ui.st,"session_state",state), patch.object(ui.st,"selectbox",return_value=None):
            self.assertIsNone(ui._select_quote("Gerenciar",{"valid":{"name":"V"}},"selection"))
            self.assertNotIn("selection",state)
            self.assertEqual(state["other"],"keep")

    def test_new_form_is_scoped_by_plan_and_full_catalog(self):
        import quote_research_ui as ui
        from trip_plan_model import BASES
        self.assertNotEqual(ui._form_namespace(plan={"plan_id":"trip-a"}),
                            ui._form_namespace(plan={"plan_id":"trip-b"}))
        self.assertTrue(BASES <= set(ui._location_choices()))

    def test_missing_budget_reference_preserves_quotes(self):
        from unittest.mock import patch
        import quote_research_ui as ui
        plan=new_plan()
        quote=new_quote(plan["plan_id"],"Apto","housing","50","EUR","night")
        collection=upsert_quote(empty_collection(),quote)
        before=deepcopy(collection)
        with patch.object(ui,"_availability",return_value=(Mock(),collection)), \
             patch("data_model.get_scenario",side_effect=KeyError("missing")), \
             patch.object(ui.st,"warning") as warning, patch.object(ui.st,"number_input") as widget:
            ui.render_quotes_summary({},plan,True)
            warning.assert_called_once()
            widget.assert_not_called()
        self.assertEqual(collection,before)


class QuoteUIAppTest(unittest.TestCase):
    def test_private_quote_selection_and_delete_confirmation(self):
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        import quote_research_ui as ui
        plan=new_plan()
        window=housing_window(plan)
        args=dict(plan_id=plan["plan_id"],category="housing",currency="EUR",unit="stay",
                  city_id=plan["base_city"],start_date=window["checkin"],end_date=window["checkout"])
        a=new_quote(name="Apto A",amount="1000",**args)
        b=new_quote(name="Apto B",amount="1200",**args)
        c=new_quote(name="Apto C",amount="1400",**args)
        collection=upsert_quote(upsert_quote(upsert_quote(empty_collection(),a),b),c)
        store=Mock(key="simulated-account/ux38_quotes.json")
        store.load.return_value=(encode_collection(collection),10)
        store.save.return_value=11
        app=AppTest.from_string("""
import streamlit as st
from quote_research_ui import render_quotes_details
render_quotes_details(st.session_state["test_plan"])
""",default_timeout=90)
        app.session_state["test_plan"]=plan
        app.session_state["rec03a_identity"]="mock-owner"
        def clean():
            self.assertFalse(app.exception,[e.message for e in app.exception])
        def manager():
            return next(w for w in app.selectbox if w.label=="Gerenciar cotação")
        with patch.object(ui,"_store",return_value=store):
            app.run()
            clean()
            self.assertEqual(app.button(key="ux38_load").label,"Acessar minhas cotações")
            store.load.assert_not_called()
            self.assertFalse(any("Ainda não há cotações" in x.value for x in app.info))
            app.button(key="ux38_load").click().run()
            clean()
            self.assertEqual(manager().value,a["id"])
            self.assertEqual(app.button(key="ux38_load").label,"Atualizar cotações")
            self.assertEqual(store.load.call_count,1)
            edit_name="ux38_"+ui._form_namespace(a,plan=plan)+"_name"
            app.text_input(key=edit_name).set_value("Apto A · rascunho")
            next(w for w in app.button if w.label=="Guardar rascunho nesta sessão").click().run()
            clean()
            manager().set_value(b["id"]).run()
            clean()
            manager().set_value(a["id"]).run()
            clean()
            self.assertEqual(app.text_input(key=edit_name).value,"Apto A · rascunho")
            store.save.assert_not_called()
            store.load.side_effect=StorageConflict("refresh failed")
            app.button(key="ux38_load").click().run()
            clean()
            self.assertTrue(app.session_state["ux38_refresh_failed"])
            self.assertEqual(manager().value,a["id"])
            self.assertEqual(app.button(key="ux38_load").label,"Tentar atualizar novamente")
            self.assertTrue(app.button(key="ux38_delete").disabled)
            self.assertTrue(next(w for w in app.button if w.label=="Atualizar cotação").disabled)
            self.assertTrue(next(w for w in app.button if w.label=="Adicionar cotação privada").disabled)
            self.assertFalse(next(w for w in app.button if w.label=="Guardar rascunho nesta sessão").disabled)
            store.save.assert_not_called()
            store.load.side_effect=None
            app.button(key="ux38_load").click().run()
            clean()
            self.assertNotIn("ux38_refresh_failed",app.session_state)
            self.assertFalse(next(w for w in app.button if w.label=="Atualizar cotação").disabled)
            app.checkbox(key="ux38_delete_ack").check().run()
            clean()
            self.assertFalse(app.button(key="ux38_delete").disabled)
            manager().set_value(b["id"]).run()
            clean()
            self.assertFalse(app.checkbox(key="ux38_delete_ack").value)
            self.assertTrue(app.button(key="ux38_delete").disabled)
            self.assertTrue(any(w.label=="Comparar com" for w in app.selectbox))
            # Reload a collection with the previously selected item removed.
            updated=remove_quote(collection,b["id"])
            store.load.return_value=(encode_collection(updated),11)
            app.button(key="ux38_load").click().run()
            clean()
            self.assertIn(manager().value,{a["id"],c["id"]})
            self.assertTrue(app.button(key="ux38_delete").disabled)
            self.assertEqual(app.session_state["test_plan"],plan)
            store.save.assert_not_called()
            # Switching identity resets the collection and all private forms.
            app.session_state["rec03a_identity"]="another-owner"
            app.run()
            clean()
            self.assertFalse(any(w.label=="Gerenciar cotação" for w in app.selectbox))
            self.assertNotIn("ux38_quotes",app.session_state)
            store.save.assert_not_called()

    def test_historical_preview_does_not_report_delta_for_changed_duration(self):
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        plan = new_plan()
        plan.update(total_days=65, italy_days=15)
        window = housing_window(plan)
        quote = new_quote(plan["plan_id"], "Apto", "housing", "2800", "EUR", "stay",
                          city_id=plan["base_city"], travelers=2, start_date=window["checkin"],
                          end_date=window["checkout"], researched_at="2026-11-16")
        collection = upsert_quote(empty_collection(), quote)
        app = AppTest.from_string("""
import streamlit as st
from quote_research_ui import render_quotes_summary
from data_model import load_data
render_quotes_summary(load_data(), st.session_state["test_plan"], False)
""", default_timeout=90)
        app.session_state["test_plan"] = plan
        with patch("quote_research_ui._availability", return_value=(Mock(), collection)):
            app.run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        captions = [x.value for x in app.caption]
        self.assertTrue(any("Provisão histórica de moradia" in x for x in captions))
        self.assertTrue(any("Diferença não exibida" in x for x in captions))
        self.assertFalse(any("Diferença hipotética frente" in x for x in captions))

    def test_budget_sections_render_without_cloud_and_preserve_plan(self):
        from pathlib import Path
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),
                              default_timeout=110).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        previous=deepcopy(app.session_state["advisor_plan"])
        app.button(key="ux_sidebar_nav_"+str(("Minha viagem", "Explorar", "Meu roteiro", "Orçamento").index("Orçamento"))).click().run()
        app.segmented_control(key="ux_section").set_value("Detalhamento").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"],previous)
        app.segmented_control(key="ux_section").set_value("Resumo financeiro").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state["advisor_plan"],previous)


if __name__=="__main__":
    unittest.main()
