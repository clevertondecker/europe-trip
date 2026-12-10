"""UX124B visual contracts: evidence-preserving compact presentation."""
import unittest
from copy import deepcopy
from streamlit.testing.v1 import AppTest
from base_research_expanded_model import load_research
from city_profiles_model import load_profiles
from ux124_city_profile_model import city_profile,personalize_routes
from ux124b_profile_presentation import city_intro,practical_facts,compact_money,route_preview,route_display,route_list_html,ticket_text,typical_time_label,simulation_note,destination_name,logistics_table,editorial_risk_text

class ProfilePolishTests(unittest.TestCase):
    def test_intro_and_fact_dedup_without_mutating_any_profile(self):
        rows=load_profiles(canonical=load_research(include_candidates=True))["cities"]
        original=deepcopy(rows)
        for profile in rows:
            intro=city_intro(profile)
            self.assertNotIn("Cidade cadastrada no corredor",intro)
            self.assertTrue(intro)
            self.assertLessEqual(len(practical_facts(profile)),2)
            self.assertNotIn(intro,practical_facts(profile))
        self.assertEqual(rows,original)

    def test_repeated_city_narrative_is_not_a_second_strength(self):
        rows=load_profiles(canonical=load_research(include_candidates=True))["cities"]
        for profile in rows:
            if profile["city_id"] in ("mulhouse","metz","strasbourg"):
                self.assertEqual(practical_facts(profile),[])

    def test_canonical_reconsulted_average_is_not_overwritten(self):
        label="1h20 · média reconsultada; 1h10 no snapshot"
        route={"cell":{"typical_label":label,"average_min":None,
                        "rechecked_average_min":80,"original_snapshot_average_min":70,
                        "average_provenance":"disagrees_with_current_page"},
               "historical_typical":65}
        self.assertEqual(typical_time_label(route),label)
        route["cell"]["typical_label"]="Tempo médio não documentado"
        self.assertEqual(typical_time_label(route),"1h05 · típico histórico")
        route["historical_typical"]=None
        self.assertEqual(typical_time_label(route),"Tempo médio não documentado")

    def test_real_route_reconsulted_average_preserves_shared_cell(self):
        view=city_profile("strasbourg")
        row=next(r for r in view["routes"] if r["destination_id"]=="belfort")
        cell=row["cell"]
        self.assertEqual(typical_time_label(row),cell["typical_label"])
        self.assertIn("média reconsultada",cell["typical_label"])
        self.assertIn("no snapshot",cell["typical_label"])

    def test_focused_discovery_uses_canonical_id_and_existing_card(self):
        app=AppTest.from_string(
            'import streamlit as st\n'
            'from ux501_destination_discovery_ui import render_independent_destination_discovery\n'
            'from ux502_destination_interests_model import empty_interests\n'
            'if "ux502_interests" not in st.session_state: st.session_state["ux502_interests"]=empty_interests()\n'
            'render_independent_destination_discovery(focused_destination="basel")',
            default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual([b.key for b in app.button if b.key and b.key.startswith("ux502_add_")],["ux502_add_basel"])
        self.assertFalse(any(x.key=="ux501_country" for x in app.selectbox))
        self.assertEqual(app.session_state["ux502_interests"]["items"],[])

    def test_financial_limitation_uses_rec04_capabilities(self):
        from rec04_candidate_capabilities import capability_for
        for base in ("mulhouse","annecy"):
            cap=capability_for(base)
            note=simulation_note(cap)
            self.assertIn(cap["budget_note"],note)
            self.assertIn("não cotados",note)
        self.assertIn("provisões gerais",simulation_note(capability_for("annecy")))
        self.assertIn("custos históricos",simulation_note(capability_for("mulhouse")))

    def test_flags_from_destination_country_and_unknown_fallback(self):
        view=city_profile("mulhouse")
        rows={r["destination_id"]:r for r in view["routes"]}
        self.assertEqual(destination_name(rows["basel"]),"🇨🇭 Basel")
        self.assertEqual(destination_name(rows["colmar"]),"🇫🇷 Colmar")
        self.assertEqual(destination_name(rows["paris"]),"🇫🇷 Paris")
        self.assertEqual(destination_name({"name":"Basel"}),"Basel")
        html=route_list_html([rows["basel"],rows["colmar"]])
        self.assertIn('aria-label="Suíça"',html)
        self.assertIn("🇨🇭",html)
        self.assertIn("🇫🇷",html)
        self.assertTrue(all(r["country"]==rows[r["destination_id"]]["country"] for r in view["excursions"]))

    def test_logistics_hides_only_wholly_unknown_typical_column(self):
        unknown={"name":"A","country":"França","priority":"interested",
                 "cell":{"label":"20 min · histórico","typical_label":"Tempo médio não documentado"},
                 "historical_typical":None}
        known={**unknown,"name":"B","cell":{"label":"1h34","typical_label":"1h46 · média reconsultada; 1h56 no snapshot"}}
        data,visible=logistics_table([unknown])
        self.assertFalse(visible)
        self.assertNotIn("Tempo médio/típico",data[0])
        self.assertEqual(data[0]["Destino"],"🇫🇷 A")
        data,visible=logistics_table([unknown,known])
        self.assertTrue(visible)
        self.assertEqual(data[0]["Tempo médio/típico"],"—")
        self.assertEqual(data[1]["Tempo médio/típico"],known["cell"]["typical_label"])
        self.assertIn("avaliação histórica",editorial_risk_text("Menor vida urbana na matriz editorial"))
        self.assertNotIn("matriz editorial",editorial_risk_text("Menor vida urbana na matriz editorial"))

    def test_daily_life_no_local_grocery_sample_is_not_a_price(self):
        app=AppTest.from_string(
            'from ux124_city_profile_ui import render_city_profile\n'
            'render_city_profile("mulhouse")',default_timeout=120).run()
        app.segmented_control(key="ux124_topic_mulhouse").set_value("Vida cotidiana").run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertTrue(any(m.label=="Restaurante para dois" for m in app.metric))
        self.assertFalse(any(m.label=="Supermercado · cesta local" and m.value=="Não pesquisado" for m in app.metric))
        self.assertTrue(any("Sem amostra local" in c.value for c in app.caption))
        self.assertTrue(any("Premissa histórica compartilhada" in e.label for e in app.expander))
        self.assertTrue(any("15" in str(x) for x in app.dataframe[0].value["Temperatura média (°C)"]))

    def test_currency_and_ticket(self):
        self.assertEqual(compact_money(1350),"€ 1.350")
        self.assertEqual(compact_money(1350.5),"€ 1.350,50")
        self.assertEqual(compact_money(None),"Não pesquisado")
        self.assertIn("ida e volta",ticket_text({"amount":12,"per":"adult_return","currency":"EUR"}))
        self.assertNotIn("gratuito",ticket_text({}).lower())

    def test_preview_includes_missing_local_and_priorities(self):
        v=city_profile("mulhouse")
        routes=personalize_routes(v["routes"],{"basel":"interested","paris":"maybe","mulhouse":"must_visit","colmar":"discarded"})
        selected=route_preview(routes)
        self.assertEqual([r["destination_id"] for r in selected],["mulhouse","basel","paris"])
        self.assertEqual(route_display(selected[0])["time"],"Local")
        original=deepcopy(routes)
        self.assertIn("Basel",route_list_html(selected))
        self.assertEqual(routes,original)
        fake={"name":"<script>","cell":{"category":"no_time","label":"Tempo não pesquisado"},"priority":"must_visit"}
        self.assertNotIn("<script>",route_list_html([fake]))
        self.assertIn("Sem tempo",route_list_html([fake]))

    def test_preview_does_not_hide_missing_imperdible_or_change_cell(self):
        rows=[{"destination_id":"missing","name":"Sem dado","priority":"must_visit",
               "cell":{"category":"no_time","label":"Tempo não pesquisado"}},
              {"destination_id":"local","name":"Local","priority":"interested",
               "cell":{"category":"local","label":"Local — acesso a verificar"}},
              {"destination_id":"rail","name":"Trem","priority":"maybe",
               "cell":{"category":"historical","display_min":20,
                       "label":"20 min · histórico · tempos publicados diferentes"}}]
        original=deepcopy(rows)
        preview=route_preview(rows)
        self.assertEqual(preview,rows)
        self.assertEqual(route_display(preview[2])["time"],"20 min")
        self.assertIn("tempos publicados diferentes",route_display(preview[2])["qualifier"])
        self.assertEqual(rows,original)

    def test_overview_navigation_single_details_and_no_eager_other_topics(self):
        app=AppTest.from_string(
            'from ux124_city_profile_ui import render_city_profile\n'
            'from ux502_destination_interests_model import empty_interests,set_interest\n'
            'import streamlit as st\n'
            'if "ux502_interests" not in st.session_state: st.session_state["ux502_interests"]=set_interest(set_interest(empty_interests(),"basel","must_visit"),"oeschinen","must_visit")\n'
            'render_city_profile("mulhouse")',default_timeout=120).run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.metric[0].value,"€ 1.350")
        self.assertEqual(app.metric[1].value,"2 de 2")  # DATA53: Kandersteg station, not lake
        self.assertEqual([e.label for e in app.expander],["Fontes e pendências da pesquisa"])
        self.assertFalse(any("Investigue por assunto" in m.value for m in app.markdown))
        self.assertTrue(any("ux124b-routes" in m.value for m in app.markdown))
        self.assertFalse(app.dataframe)
        before=deepcopy(app.session_state["ux502_interests"])
        app.segmented_control(key="ux124_topic_mulhouse").set_value("Logística").run()
        app.segmented_control(key="ux124_routes_mulhouse").set_value("Com tempo pesquisado").run()
        app.segmented_control(key="ux124_topic_mulhouse").set_value("Visão geral").run()
        app.button(key="ux124_overview_logistics_mulhouse").click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.segmented_control(key="ux124_topic_mulhouse").value,"Logística")
        self.assertEqual(app.segmented_control(key="ux124_routes_mulhouse").value,"Minha lista")
        self.assertTrue(app.dataframe)
        self.assertEqual(len(app.dataframe[0].value),2)
        self.assertTrue(any("2h30" in x for x in app.dataframe[0].value["Tempo de ida"]))
        self.assertEqual(app.session_state["ux502_interests"],before)

if __name__=="__main__":
    unittest.main()
