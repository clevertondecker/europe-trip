"""UX155: compact destination evidence remains complete and read-only."""
import unittest
from streamlit.testing.v1 import AppTest


class OutingPresentationTests(unittest.TestCase):
    def test_reference_rows_preserve_units_incidence_dates_and_source(self):
        app = AppTest.from_string("""
from copy import deepcopy
from route_budget_ui import _render_destination_references
detail = {"selected_ticket_research": [
    {"amount": 12.5, "unit": "person", "status": "official_published",
     "currency": "CHF", "included_in_budget": True,
     "verified_at": "2026-12-13", "validity_period": "Condição histórica",
     "notes": "Ingresso adulto", "source_url": "https://example.org/ticket",
     "additional_source_urls": ["https://example.org/conditions"]}],
    "complementary_references": [
    {"category": "local_transport", "couple_unit_min": 19.8,
     "couple_unit_max": 19.8, "currency": "CHF", "unit": "person_day",
     "verified_at": "2026-12-08", "validity_period": "Tarifa observada",
     "notes": "Cobertura a verificar", "source_url": "https://example.org/local"}]}
before = deepcopy(detail)
_render_destination_references({}, "basel", detail, "simulation", "qa")
assert detail == before
""", default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        markup = "\n".join(m.value for m in app.markdown)
        for value in ("Ref. 01", "Ref. 02", "CHF 25 / casal", "CHF 19.8 / casal/dia",
                      "2026-12-13", "2026-12-08", "Considerada", "Não somada",
                      "https://example.org/ticket", "https://example.org/conditions"):
            self.assertIn(value, markup)
        self.assertIn("Fontes e condições das referências", [e.label for e in app.expander])
        app.selectbox[0].select_index(1).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertTrue(any("https://example.org/local" in m.value for m in app.markdown))
        self.assertTrue(any("Cobertura a verificar" in c.value for c in app.caption))

    def test_contextual_transport_without_historical_directional_reference(self):
        app = AppTest.from_string("""
from route_budget_ui import _render_directional_choice
detail = {"fare_adoption_state": None, "grouping_unresolved": True,
          "directional_references": None, "financial_selection": {
              "regular_direction_context": [
                  {"direction": "outbound", "included_in_budget": False,
                   "source_url": "https://example.org/rail", "currency": "CHF",
                   "couple_amount": 24, "observed_date": "2026-12-10",
                   "conditions": "Condição histórica independente"}]}}
_render_directional_choice({}, "basel", detail, "simulation", {}, editable=False)
""", default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        self.assertTrue(any("não adote bilhetes independentes" in w.value for w in app.warning))
        self.assertIn("Referências de transporte e alternativas regionais",
                      [e.label for e in app.expander])
        markup = "\n".join(m.value for m in app.markdown)
        self.assertIn("https://example.org/rail", markup)
        self.assertIn("Referência contextual, não somada", markup)
        self.assertTrue(any("Condição histórica independente" in c.value for c in app.caption))
        self.assertFalse(app.button)


if __name__ == "__main__":
    unittest.main()
