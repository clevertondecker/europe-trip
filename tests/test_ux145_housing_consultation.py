"""UX145 housing presentation must not merge financial observations."""
import unittest

from housing_finance_ui import (housing_reference_markup, split_housing_observations,
                                housing_option_label, safe_housing_source)


def observation(identity, *, city="nancy", name="Imóvel", price="EUR 100 / month",
                known="R$ 600,00", scope="Hipótese parcial", period="2026-09-01 a 2026-10-01"):
    return ({"base_id": city, "property_key": identity},
            {"Cidade": city, "Imóvel": name, "Preço original": price,
             "Valor conhecido (R$)": known, "Datas da referência": period,
             "Escopo": scope, "Compatibilidade": "A confirmar",
             "Evidência": "Referência mensal"})


class HousingConsultationTests(unittest.TestCase):
    def test_proven_identity_groups_but_preserves_distinct_observations(self):
        html = housing_reference_markup([
            observation("airbnb:1", price="EUR 100 / month"),
            observation("airbnb:1", price="EUR 900 / stay", known="R$ 5.400,00",
                        scope="Total inclusivo declarado/documental", period="2027-09-01 a 2027-10-01"),
        ])
        self.assertEqual(html.count('class="ux137f-quote-card"'), 1)
        for label in ("EUR 100 / month", "EUR 900 / stay", "R$ 600,00",
                      "R$ 5.400,00", "Hipótese parcial", "Total inclusivo declarado/documental",
                      "2026-09-01", "2027-09-01"):
            self.assertIn(label, html)

    def test_no_identity_or_different_city_never_merges(self):
        html = housing_reference_markup([
            observation(None), observation(None), observation("airbnb:1"),
            observation("airbnb:1", city="metz"),
        ])
        self.assertEqual(html.count('class="ux137f-quote-card"'), 4)

    def test_unknown_and_untrusted_text(self):
        html = housing_reference_markup([
            observation(None, name="<script>alert(1)</script>",
                        price="Não informado", known=None, period=None)
        ])
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn("Não informado", html)
        self.assertIn("A pesquisar", html)
        self.assertNotIn("R$ 0", html)

    def test_mixed_price_observations_stay_in_one_property(self):
        priced = observation("airbnb:1")
        missing = observation("airbnb:1", price="Não informado", known=None)
        unrelated = observation(None, price="Não informado", known=None)
        priced[0]["amount"] = 100
        missing[0]["amount"] = unrelated[0]["amount"] = None
        with_price, without_price = split_housing_observations([priced, missing, unrelated])
        self.assertEqual(with_price, [priced, missing])
        self.assertEqual(without_price, [unrelated])
        self.assertEqual(housing_reference_markup(with_price).count('class="ux137f-quote-card"'), 1)

    def test_distinct_periods_and_prices_are_visible_in_selector(self):
        row = dict(name="Casa", currency="EUR", amount=100, unit="month",
                   checkin="2026-10-01", checkout="2026-11-01", kind="structured")
        other = {**row, "amount": 150, "checkin": "2027-10-01", "checkout": "2027-11-01"}
        self.assertNotEqual(housing_option_label(row), housing_option_label(other))
        self.assertIn("2027-10-01", housing_option_label(other))
        self.assertIn("150", housing_option_label(other))

    def test_source_per_observation_and_safe_link(self):
        item = observation("airbnb:1")
        item[1].update(Fonte="https://example.org/listing/1", Consulta="2026-12-01")
        html = housing_reference_markup([item])
        self.assertIn('href="https://example.org/listing/1"', html)
        self.assertIn("2026-12-01", html)
        self.assertIsNone(safe_housing_source("javascript:alert(1)"))
        self.assertIsNone(safe_housing_source("https://user:password@example.org"))
        item[1]["Fonte"] = "javascript:alert(1)"
        self.assertNotIn("javascript:", housing_reference_markup([item]))

    def test_read_only_catalog_never_creates_editor_or_approval(self):
        from streamlit.testing.v1 import AppTest
        script = """import streamlit as st
from housing_finance_ui import render_housing_consultation
from financial_quote_handoff import ACTIVE, SIM_DRAFT
st.session_state.setdefault(ACTIVE, {"sentinel": "keep"})
st.session_state.setdefault(SIM_DRAFT, {"sentinel": "keep"})
plan={"plan_id":"trip-fixture-fin02"}
from rec08_economic_comparison_model import housing_window
window=housing_window({"departure_date":"2027-09-10","italy_days":15,"total_days":74})
render_housing_consultation(plan,"nancy",window,6.0,7.0)
"""
        app = AppTest.from_string(script, default_timeout=120).run()
        app.checkbox(key="ux145_housing_consult_official").check().run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertFalse(app.warning, [w.value for w in app.warning])
        self.assertTrue(any("ux137f-quote-card" in m.value for m in app.markdown))
        self.assertFalse(any(c.key and c.key.startswith("fin02_") for c in app.checkbox))
        self.assertEqual(app.session_state["fin05d_active"], {"sentinel":"keep"})
        self.assertEqual(app.session_state["fin05d_simulation_draft"], {"sentinel":"keep"})

    def test_catalog_filters_survive_widget_cleanup_but_not_window_change(self):
        from streamlit.testing.v1 import AppTest
        script = """import streamlit as st
from housing_finance_ui import render_housing_consultation
plan={"plan_id":"trip-fixture-fin02"}
away=st.checkbox("Cotações",key="away")
changed=st.checkbox("Outra janela",key="changed")
focus=st.checkbox("Abrir comparação",key="focus")
from rec08_economic_comparison_model import housing_window
window=housing_window({"departure_date":"2027-09-10","italy_days":15,"total_days":75 if changed else 74})
if not away:
    render_housing_consultation(plan,"nancy",window,6.3,7.1,focus=focus)
"""
        app = AppTest.from_string(script, default_timeout=120).run()
        app.checkbox(key="ux145_housing_consult_official").check().run()
        app.multiselect(key="ux145_housing_compare_official").set_value(["metz"]).run()
        self.assertFalse(app.exception)
        app.checkbox(key="away").check().run()
        app.checkbox(key="away").uncheck().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.checkbox(key="ux145_housing_consult_official").value)
        self.assertEqual(app.multiselect(key="ux145_housing_compare_official").value, ["metz"])
        self.assertTrue(any("Câmbio das referências: R$ 6.3/€" in c.value for c in app.caption))
        app.checkbox(key="changed").check().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.checkbox(key="ux145_housing_consult_official").value)
        self.assertEqual(app.session_state["ux145_housing_filters_official"]["cities"], [])
        app.checkbox(key="focus").check().run()
        app.checkbox(key="changed").uncheck().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.checkbox(key="ux145_housing_consult_official").value)
        self.assertEqual(app.multiselect(key="ux145_housing_compare_official").value, [])

    def test_consultation_state_clears_with_financial_session(self):
        from rec03a_session import clear_recommendation_context, sync_identity
        for reset in ("restore", "identity"):
            with self.subTest(reset=reset):
                state = {"rec03a_identity":"owner-a",
                         "ux145_housing_filters_official":{"scope":("owner-a",),"cities":["metz"]},
                         "ux145_housing_consult_official":True,
                         "ux145_housing_compare_official":["metz"],
                         "ux145_priority_focus":("owner-a","housing",False)}
                if reset == "restore":
                    clear_recommendation_context(state,clear_finance=True)
                else:
                    sync_identity(state,"owner-b")
                    self.assertEqual(state["rec03a_identity"],"owner-b")
                self.assertFalse(any(k.startswith("ux145_") for k in state))


if __name__ == "__main__":
    unittest.main()
