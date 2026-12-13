"""Compact priorities preserve canonical values and actionable context."""
import unittest
from decimal import Decimal
from unittest.mock import patch

from data_model import money_brl
from financial_dashboard_ui import render_financial_priorities


class CompactPriorityTests(unittest.TestCase):
    def test_compact_priorities_keep_amount_status_and_action(self):
        items = [
            dict(key="housing", title="Moradia", amount_brl=Decimal("1234.50"),
                 status="Cobertura parcial", fact="Taxas pendentes.", action="Consultar imóveis."),
            dict(key="outings", title="Passeios", amount_brl=None,
                 status="A pesquisar", fact="Bilhetes desconhecidos.", action="Consultar cotações."),
            dict(key="food", title="Alimentação", amount_brl=Decimal("0"),
                 status="Valor declarado", fact="Hipótese manual.", action="Revisar consumo."),
        ]
        with patch("financial_dashboard_ui.st") as st:
            render_financial_priorities(items, compact=True)
            titles = [call.args[0] for call in st.markdown.call_args_list]
            captions = [call.args[0] for call in st.caption.call_args_list]
        self.assertEqual(len(titles), 3)
        self.assertEqual(len(captions), 3)
        self.assertIn(money_brl(items[0]["amount_brl"]), titles[0])
        self.assertIn("Valor não quantificado", titles[1])
        self.assertIn(money_brl(Decimal("0")), titles[2])
        for item, caption in zip(items, captions):
            self.assertIn(item["status"], caption)
            self.assertIn(item["fact"], caption)
            self.assertIn(item["action"], caption)

    def test_existing_presentation_remains_default(self):
        item = dict(key="flight", title="Passagens", amount_brl=None,
                    status="A pesquisar", fact="Sem preço.", action="Revisar.")
        with patch("financial_dashboard_ui.st") as st:
            render_financial_priorities([item], official=True)
            st.markdown.assert_called_once_with("**Passagens**")
            self.assertEqual(st.caption.call_count, 2)
            self.assertIn("Use a ação ao lado da rubrica", st.caption.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
