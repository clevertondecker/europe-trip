"""UX145 housing presentation must not merge financial observations."""
import unittest

from housing_finance_ui import housing_reference_markup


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


if __name__ == "__main__":
    unittest.main()
