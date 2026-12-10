"""F04: responsive reference summaries preserve all canonical displayed values."""
import unittest
from financial_quotes_ui import reference_cards


class ReferenceCardsTests(unittest.TestCase):
    def test_reference_summary_preserves_values_and_escapes_content(self):
        row={"Referência":"Ref. 01","Imóvel":"Casa <script>alert(1)</script>",
             "Preço original":"EUR 1,234.50 / month","Valor conhecido":"R$ 12.345,67",
             "Compatibilidade":"A confirmar","Escopo":"Parcial / a validar",
             "Origem":"Pesquisa","Consulta":"2026-12-10"}
        missing={**row,"Referência":"Ref. 02","Preço original":"A pesquisar",
                 "Valor conhecido":"Não disponível","Compatibilidade":"Não aplicável / pendente","Consulta":None}
        html=reference_cards([row,missing])
        self.assertEqual(html.count('class="ux137f-quote-card"'),2)
        for value in ("Ref. 01","Ref. 02","EUR 1,234.50 / month","R$ 12.345,67",
                      "A pesquisar","Não disponível","A confirmar","Parcial / a validar",
                      "Não aplicável / pendente","Pesquisa","2026-12-10","&lt;script&gt;"):
            self.assertIn(value,html)
        self.assertNotIn("<script>",html)
