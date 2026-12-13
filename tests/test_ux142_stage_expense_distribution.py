"""UX142: canonical groups and resource labels, with no new financial producer."""
from copy import deepcopy
from decimal import Decimal as D
import unittest

from budget_composition_model import MANUAL, PROVISION
from data_model import load_data, money_brl
from financial_dashboard_model import dashboard_projection
from route_budget_model import grounded_itinerary_projection, current_itinerary_projection
from stage_expense_distribution_ui import (STAY_KEYS, SHARED_KEYS, stage_amount,
    stage_distribution, deposit_label, _group_details)
from tests.test_fin07a_consumer_projection import fixture


def row(key,value,**kw):
    return {"key":key,"label":key,"amount_brl":D(value) if value is not None else None,
            "origin":PROVISION,**kw}


def group(key,rows,missing=False,no_selection=False,states=()):
    return {"key":key,"rows":rows,"amount_brl":sum((r["amount_brl"] for r in rows
            if r["amount_brl"] is not None),D(0)),"missing":missing,
            "no_selection":no_selection,"states":states}


class StageDistributionTests(unittest.TestCase):
    def test_real_reports_reconcile_without_mutation(self):
        data,plan=load_data(),fixture()
        for r in (grounded_itinerary_projection(data,False,plan),
                  current_itinerary_projection(data,False,plan)):
            before=deepcopy(r)
            p=dashboard_projection(r)
            stay=stage_distribution(p,r,STAY_KEYS)
            shared=stage_distribution(p,r,SHARED_KEYS)
            groups=p["by_key"]
            self.assertEqual(stay["subtotal"],sum((groups[k]["amount_brl"] for k in STAY_KEYS if k in groups),D(0)))
            self.assertEqual(shared["subtotal"],sum((groups[k]["amount_brl"] for k in SHARED_KEYS if k in groups),D(0)))
            adjustment=groups.get("reconciliation",{}).get("amount_brl",D(0))
            self.assertEqual(stay["subtotal"]+shared["subtotal"]+groups["italy"]["amount_brl"]+
                             groups["reserve"]["amount_brl"]+adjustment,p["total_brl"])
            self.assertEqual(r,before)

    def test_status_and_housing_credit_not_reapplied(self):
        housing=group("housing",[row("rent","200.01"),row("housing_fees","10.00"),
            row("utilities",None,coverage="unknown"),row("future","1.23")],missing=True)
        food=group("food",[row("groceries","40.00",origin=MANUAL)])
        transit=group("transport",[row("transport","0.00",documented_free=True,origin="Preço publicado")])
        outings=group("outings",[row("excursions",None,coverage="not_applicable")],no_selection=True)
        flight=group("flight",[row("reference_0","300.00")])
        other=group("other",[row("reference_1","60.00")])
        reserve=group("reserve",[row("reserve","50.00")])
        adjustment=group("reconciliation",[row("covered_fees","-10.00")])
        p={"by_key":{g["key"]:g for g in (housing,food,transit,outings,flight,other,reserve,adjustment)}}
        r={"price_state":"empty","housing_conditions_pending":True,"deposit_brl":D("20.00")}
        d=stage_distribution(p,r,STAY_KEYS)
        items={i["key"]:i for i in d["expenses"]}
        self.assertEqual(d["subtotal"],D("251.24"))
        self.assertEqual(items["housing"]["value"],D("211.24"))
        self.assertIn("Provisão histórica",items["housing"]["status"])
        self.assertIn("Taxas e condições a validar",items["housing"]["status"])
        self.assertIn("Hipótese manual",items["food"]["status"])
        self.assertIn("Gratuidade documentada",items["transport"]["status"])
        self.assertEqual(items["outings"]["status"],"Não selecionado")
        self.assertFalse(items["outings"]["pending"])
        self.assertEqual(stage_amount(p,STAY_KEYS),"R$ 251,24 + pendências")
        self.assertEqual(stage_distribution(p,r,SHARED_KEYS)["subtotal"],D("360.00"))
        self.assertEqual(deposit_label(p,r),"R$ 20,00")
        self.assertIn("future",_group_details(items["housing"],r))
        self.assertIn("utilities",_group_details(items["housing"],r))
        self.assertEqual(adjustment["amount_brl"],D("-10.00"))

    def test_historical_partial_outings_and_sources(self):
        housing=group("housing",[row("rent","120.00",origin=MANUAL,
            detail="Imóvel · https://example.org/property · consulta: 2026-12-12",
            provenance=[{"source_url":"data/evidence.json","unit":"month","amount_brl":120}])])
        outings=group("outings",[row("excursions","30.00")],
                      states=("Pesquisado parcialmente",))
        p={"by_key":{"housing":housing,"outings":outings}}
        d=stage_distribution(p,{"price_state":"partial"},STAY_KEYS)
        items={i["key"]:i for i in d["expenses"]}
        self.assertTrue(items["outings"]["pending"])
        self.assertIn("Cobertura parcial",items["outings"]["status"])
        self.assertEqual(stage_amount(p,("outings",)),"R$ 30,00 + pendências")
        html=_group_details(items["housing"],{"price_state":"partial"})
        self.assertIn('href="https://example.org/property"',html)
        self.assertIn("Consultar fonte",html)
        self.assertIn("Fonte interna: data/evidence.json",html)
        self.assertIn("Unidade: mês",html)

    def test_unknown_zero_and_not_applicable_are_distinct(self):
        for g,label in (
            (group("outings",[row("excursions","0.00")],missing=True,states=("A pesquisar",)), "A pesquisar"),
            (group("outings",[row("excursions","0.00")],no_selection=True), "Não selecionado"),
            (group("transport",[row("transport",None,coverage="not_applicable")]), "Não aplicável"),
            (group("transport",[row("transport",None,coverage="unknown")],missing=True), "A pesquisar"),
            (group("transport",[row("transport","0.00")]), "R$ 0,00"),
        ):
            with self.subTest(label=label):
                self.assertEqual(stage_amount({"by_key":{g["key"]:g}},(g["key"],)),label)
        self.assertEqual(stage_amount(None,STAY_KEYS),"Indisponível")
        self.assertIsNone(stage_distribution(None,{},STAY_KEYS))
        self.assertEqual(deposit_label(None,{}),"Indisponível")
        self.assertEqual(deposit_label({"by_key":{}},{"deposit_brl":None}),"A pesquisar")
        self.assertEqual(deposit_label({"by_key":{}},{"deposit_brl":D(0)}),"R$ 0,00")
        self.assertEqual(deposit_label({"by_key":{}},{"stay_deposit_reference":{"coverage":"not_applicable"}}),"Não aplicável")

    def test_reconciliation_discloses_both_reports(self):
        from contextlib import nullcontext
        from unittest.mock import patch
        from financial_comparison_ui import render_stage_summaries

        def projection(label, value):
            adjustment = group("reconciliation", [
                row("covered_fees", value, detail=label)])
            adjustment["rows"][0]["label"] = label
            return {"by_key": {"reconciliation": adjustment}}

        current = {"base_id": "a", "base_days": 50}
        alternative = {"base_id": "b", "base_days": 60}
        with patch("financial_comparison_ui.dashboard_projection",
                   side_effect=[projection("Taxa salva", "-10.00"),
                                projection("Taxa alternativa", "-20.00")]), \
             patch("financial_comparison_ui.render_stage_distribution"), \
             patch("italy_expense_distribution_ui.render_italy_distribution"), \
             patch("financial_comparison_ui.st") as ui:
            ui.expander.return_value = nullcontext()
            render_stage_summaries([nullcontext() for _ in range(3)],
                                   current, alternative, custom=True)
            calls = [call.args[0] for call in ui.markdown.call_args_list]
            self.assertIn("**Roteiro salvo**", calls)
            self.assertIn("**Nesta alternativa**", calls)
            self.assertIn("**Taxa salva:** " + money_brl(D("-10.00")), calls)
            self.assertIn("**Taxa alternativa:** " + money_brl(D("-20.00")), calls)
