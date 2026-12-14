"""UX147 regressions: presentation must preserve explicit research and ledger semantics."""
import unittest
from unittest.mock import MagicMock, patch
from decimal import Decimal


class UX147PresentationTest(unittest.TestCase):
    def test_compact_status_preserves_missing_amounts_and_material_conditions(self):
        from stage_expense_distribution_ui import _compact_group_status
        full="Estimativa automática parcial · referências pesquisadas · Cobertura parcial · Taxas e condições a validar"
        item={"status":full,"group":{"rows":[{"amount_brl":Decimal("100"),"coverage":"partial"}]}}
        self.assertEqual(_compact_group_status(item),"Estimativa parcial · Taxas e condições a validar")
        item["group"]["rows"].append({"amount_brl":None,"coverage":"unknown"})
        self.assertEqual(_compact_group_status(item),"Estimativa parcial · Valores a pesquisar · Taxas e condições a validar")
        self.assertEqual(item["status"],full)
        for status in ("Hipótese incompatível · revisar","Provisão histórica","Gratuidade documentada",
                       "Zero considerado","A pesquisar","Não aplicável","Não selecionado"):
            self.assertEqual(_compact_group_status({"status":status}),status)

    def test_expense_subrow_preserves_value_state_and_escapes(self):
        from expense_disclosure_ui import expense_subrow
        value = expense_subrow("Moradia <principal>", "R$ 21.609,00", "Estimativa parcial")
        self.assertIn("Moradia &lt;principal&gt;", value)
        self.assertIn("R$ 21.609,00", value)
        self.assertIn("Estimativa parcial", value)
        self.assertNotIn("<principal>", value)
        self.assertEqual(expense_subrow("Contas", "Não aplicável", "Não aplicável").count("Não aplicável"), 1)
        self.assertIn("Gratuidade documentada", expense_subrow("Ingresso", "R$ 0,00", "Gratuidade documentada"))
        self.assertIn("A pesquisar", expense_subrow("Ingresso", "A pesquisar", "A pesquisar"))

    def test_expense_disclosure_keeps_signed_scale_and_evidence(self):
        from expense_disclosure_ui import expense_row_markup
        item = {"label":"Ajuste", "value":Decimal("-50"), "not_applicable":False, "status":"Hipótese manual"}
        distribution = {"scale":Decimal("100"), "signed":True}
        html = expense_row_markup(item, distribution, value_label="-R$ 50,00",
                                  details="<p>Fonte de teste</p>", css_class="ux142-expense")
        self.assertIn("width:25.00000%", html)
        self.assertIn("left:25.00000%", html)
        self.assertIn("-R$ 50,00", html)
        self.assertIn("Hipótese manual", html)
        self.assertIn("Fonte de teste", html)
        unknown = expense_row_markup({"label":"Seguro","value":None,"not_applicable":False,"status":"A pesquisar"},
                                    distribution, value_label="A pesquisar",details="",css_class="ux142-expense")
        self.assertEqual(unknown.count("A pesquisar"), 1)
        self.assertNotIn('aria-hidden="true"', unknown)

    def test_general_quotes_remain_opt_in_and_share_single_private_context(self):
        import financial_quotes_ui as ui
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                st=MagicMock()
                st.session_state={}
                st.tabs.return_value=tuple(MagicMock() for _ in range(4))
                st.checkbox.return_value=enabled
                plan={"plan_id":"trip-qa-ux147"}
                report={"available":False}
                snapshot={"quotes":[]}
                collection={"quotes":[]}
                with patch.object(ui,"st",st), \
                     patch.object(ui,"simulation_draft",return_value=None), \
                     patch("financial_adoption_model.decisions",return_value={}), \
                     patch.object(ui,"projection_quote_collection",return_value=snapshot) as project_private, \
                     patch.object(ui,"private_quote_collection",return_value=("store",collection)) as private, \
                     patch.object(ui,"grounded_itinerary_projection",return_value=report) as projection, \
                     patch("italy_financial_status_ui.render_italy_projection_status"), \
                     patch.object(ui,"render_trip_expense_references") as general, \
                     patch.object(ui,"render_quotes_details") as details, \
                     patch.object(ui,"_render_housing") as housing:
                    ui.render_financial_quotes({},plan,False)
                    st.tabs.assert_called_once_with(["Moradia · referências","Minhas cotações","Lua de mel · referências","Geral"])
                    st.checkbox.assert_called_once_with("Consultar passagens, seguro e despesas gerais",key="fin06c3_quote_context")
                    self.assertEqual(general.call_count,int(enabled))
                    project_private.assert_called_once_with({})
                    private.assert_called_once_with(key="ux38_load")
                    projection.assert_called_once()
                    details.assert_called_once_with(plan,collection_context=("store",collection),private_quote_snapshot=snapshot,report=report)
                    housing.assert_called_once_with({},plan,False,collection,private_quote_snapshot=snapshot,current_report=report)
