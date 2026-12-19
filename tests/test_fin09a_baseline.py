"""Capture FIN08 baseline prior to changing the food producers."""
import unittest
from decimal import Decimal
from datetime import date,timedelta
from copy import deepcopy
from unittest.mock import patch
from stay_financial_projection import _component,_entry
from city_market import routine_cost_examples,routine_grocery_period_amount,ROUTINE_BASKET_URL
from italy_housing_model import load_italy_housing
from data_model import load_data
from route_budget_model import grounded_itinerary_projection
from tests.test_fin08_reserve_replay import fixture, BASES

CONFIRMED={"selestat":"98146.89","colmar":"99670.64","metz":"94090.92",
           "strasbourg":"97667.43","mulhouse":"103927.68"}

FIN09A_CONFIRMED={25:{"selestat":"102189.84","colmar":"103685.24","metz":"98223.64","strasbourg":"103465.56","mulhouse":"108108.18"},
                  30:{"selestat":"103457.34","colmar":"104960.30","metz":"99467.20","strasbourg":"104733.06","mulhouse":"109449.39"}}

# FIN15B: verified housing-fee corrections shared by both food profiles.
# Keep the archived food baselines immutable; test the housing line itself
# and reconcile the documented change instead of overwriting old totals.
HOUSING_FEE_DELTA={"metz":Decimal("86.63"),"strasbourg":Decimal("-141.75")}
FIN15B_FEES_65_DAYS={"selestat":"1544.76","colmar":"7149.24","metz":"5991.62",
                     "strasbourg":"6849.99","mulhouse":"7653.24"}

# FIN21 adds MC 38051 to the comparable Strasbourg monthly group.
# Two billed months: (1192.50 - 1190) * 2 * 6.30 = BRL 31.50.
# The CI replay also observes BRL 7.88 in additional housing fees.
# Preserve the archived FIN08/FIN09A food totals and FIN15B fee baseline.
FIN21_RENT_DELTA={"strasbourg":Decimal("31.50")}
FIN21_FEE_DELTA={"strasbourg":Decimal("7.88")}

def housing_delta(base):
    return (HOUSING_FEE_DELTA.get(base,Decimal(0))
            + FIN21_RENT_DELTA.get(base,Decimal(0))
            + FIN21_FEE_DELTA.get(base,Decimal(0)))



def _fin08_food(plan,scope,eur_fx):
    routine=routine_cost_examples()
    days=scope["days"]
    total=routine_grocery_period_amount(days)
    grocery=_component([_entry("fin06c1:basket",ROUTINE_BASKET_URL,
        max(x["checked_at"] for x in routine["rows"]),"EUR","couple_period",total,1,eur_fx,
        scope["window"],f'{routine["consumed_eur"]:.2f} EUR/7 dias, casal, {days} dias de consumo; '
        f'compra inicial {routine["purchase_eur"]:.2f} EUR não cumulativa. {routine["scope"]}')],
        "Cesta ilustrativa não local, cobertura parcial de consumo doméstico; higiene, bebidas e demais compras a validar.")
    start=date.fromisoformat(scope["window"]["checkin"])
    # Two editorial outings/week, one Saturday and one Sunday when inside
    # the consumption window. Never treat missing Sunday as a zero meal.
    dates=[start+timedelta(days=i) for i in range(days)
           if (start+timedelta(days=i)).isoformat() not in scope["away_days"]]
    rows=[]
    pending=[]
    for weekday,label in ((5,"sat"),(6,"sun")):
        n=sum(day.weekday()==weekday for day in dates)
        if not n:
            continue
        options=[x for x in routine["menus"] if x["city"]==plan["base_city"] and label in x["days"]
                 and x["status"]=="operator_menu_2026"]
        if len(options)!=1:
            pending.append(f'{label}: {n} refeições do casal sem referência inequívoca; alternativas: '+
                ("; ".join(f'{x["venue"]} EUR {x["price_per_person"]}/pessoa ({x["source_url"]})' for x in options)
                 or "sem cardápio comparável"))
            continue
        x=options[0]
        rows.append(_entry(x["venue"]+":"+label,x["source_url"],x["checked_at"],"EUR",
            "person_main_dish",x["price_per_person"],2*n,eur_fx,scope["window"],
            x["menu"]+" · "+x["notes"]))
    dining=_component(rows,"Hipótese editorial de duas saídas semanais (sábado/domingo); apenas pratos principais, "
                           "bebidas e complementos pendentes; datas de passeios atribuídas excluídas, "
                           "passeios não datados e consumo adicional a revisar. "+"; ".join(pending))
    return grocery,dining



# Immutable FIN08 food profile values for characterization only.
FIN08_PROFILES=[{"id":"economy","label":"Econômico com conforto","breakfast_per_couple":12,"lunch_per_couple":24,"dinner_per_couple":30,"snacks_drinks_per_couple":12},{"id":"balanced","label":"Lua de mel equilibrada — confortável","breakfast_per_couple":20,"lunch_per_couple":39,"dinner_per_couple":107,"snacks_drinks_per_couple":14,"basis_notes":{"breakfast_per_couple":"Bar del Cinque: 2 cafés da manhã italianos × €10; excluir cafés cobertos pela diária.","lunch_per_couple":"Da Massi: 2 massas × €16 + água €3 + 2 serviços × €2.","dinner_per_couple":"Da Massi: entrada compartilhada €13 + 2 peixes × €22 + 2 sobremesas × €7 + água €3 + 2 serviços × €2. + €29 de verba para bebidas à escolha do casal, referência da carta de vinhos (Montepulciano); não obrigação de consumo.","snacks_drinks_per_couple":"Da Massi: 2 cappuccinos × €3,50 + 2 refrigerantes × €3,50, fora das refeições."}},{"id":"comfortable","label":"Lua de mel confortável","breakfast_per_couple":22,"lunch_per_couple":55,"dinner_per_couple":124,"snacks_drinks_per_couple":22,"basis_notes":{"breakfast_per_couple":"Hipótese editorial ITA03: €22/casal/dia, descontar quando incluído.","lunch_per_couple":"Hipótese editorial ITA03: €55/casal/dia.","dinner_per_couple":"Hipótese editorial ITA03 de €85 para jantar mais elaborado + €39 de verba opcional de bebidas, referência Chianti Riserva na carta Da Massi.","snacks_drinks_per_couple":"Hipótese editorial ITA03: €22/casal/dia fora das refeições."}}]

class Fin09ABaselineTests(unittest.TestCase):
    def test_fin08_baseline(self):
        data=load_data()
        for vacation in (25,30):
            for base in BASES:
                plan={**fixture(),"base_city":base,"vacation_days":vacation}
                catalogue=load_italy_housing()
                catalogue["food_profiles"]=deepcopy(FIN08_PROFILES)
                with patch("stay_financial_projection._food",side_effect=_fin08_food), patch(
                    "italy_financial_projection.load_italy_housing",return_value=catalogue):
                    report=grounded_itinerary_projection(data,False,plan,eur_fx=6.3,chf_fx=7.1)
                after=grounded_itinerary_projection(data,False,plan,eur_fx=6.3,chf_fx=7.1)
                rows={r["key"]:r["amount_brl"] for r in report["rows"]}
                self.assertTrue(report["available"])
                self.assertEqual(rows["housing_fees"],Decimal(FIN15B_FEES_65_DAYS[base])+FIN21_FEE_DELTA.get(base,Decimal(0)))
                if vacation==25:
                    self.assertEqual(report["partial_total_brl"],Decimal(CONFIRMED[base])+housing_delta(base))
                self.assertTrue({"groceries","dining","italy_food"}<=set(rows))
                self.assertEqual(after["partial_total_brl"],Decimal(FIN09A_CONFIRMED[vacation][base])+housing_delta(base))
                revised={r["key"]:r["amount_brl"] for r in after["rows"]}
                self.assertEqual(set(rows),set(revised))
                allowed={"groceries","dining","italy_food","italy_contingency"}
                for key in set(rows)-allowed:
                    self.assertEqual(rows[key],revised[key],(base,vacation,key))
                self.assertEqual(report["deposit_brl"],after["deposit_brl"])
                delta=sum((revised[k] or Decimal(0))-(rows[k] or Decimal(0))
                          for k in allowed if k in rows)
                self.assertEqual(after["partial_total_brl"]-report["partial_total_brl"],delta)
                print("FIN09A_REVISED",{"base":base,"vacation":vacation,
                      "total":str(after["partial_total_brl"]),"delta":str(delta),
                      "food":{k:str(revised[k]) for k in allowed if k in revised}})
                print("FIN09A_BASELINE",{"base":base,"vacation":vacation,
                      "total":str(report["partial_total_brl"]),
                      "rows":{k:str(v) if v is not None else None for k,v in rows.items()},
                      "deposit":str(report["deposit_brl"])})
