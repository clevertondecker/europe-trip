import unittest
from copy import deepcopy
from unittest.mock import patch
import data26a_housing_evidence_model as housing
from data26a_housing_evidence_model import (
    load_housing_observations, project_housing_candidates, project_housing_observations,
    validate_housing_observations, project_housing_evidence,
)
from ux132c2_living_coverage_model import build_living_view, scope_rows, documented_housing_counts


DATA55_IDS = {"selestat:patisser-momo", "selestat:capucins",
              "saverne:o-sohno", "saverne:coeur-de-ville", "saverne:cesar",
              "selestat:airbnb-44378578", "selestat:airbnb-1023158054516564559",
              "saverne:airbnb-941895315859242880", "saverne:airbnb-1447538424112264794"}

FIN07B_IDS = {"mulhouse:studapart-159328", "metz:lodgis-lpa331715540"}

FIN08_IDS = {
    "haguenau:appart-azur",
    "thionville:c2l-petit-nid",
    "belfort:refuge-cedre",
    "saverne:coin-tranquille",
    "saint_louis:adagio-access-bale",
    "saverne:ecluse",
    "selestat:note-boisee",
    "colmar:sunlocation-1201175",
    "colmar:haut-schwendi",
    "colmar:bas-schwendi",
    "colmar:pap-209010808",
    "metz:pap-209408212",
    "selestat:pap-208002658",
    "colmar:pap-208701124",
    "selestat:entre-ville-et-campagne",
    "metz:mosl-latelier",
    "selestat:patisser-nenette",
    "selestat:petit-gite-herisson",
    "selestat:airbnb-783108719021891690",
    "selestat:airbnb-885984222091319223",
    "colmar:airbnb-1001363367657658028",
    "strasbourg:airbnb-726501898591436075",
    "mulhouse:airbnb-1307211822414611016",
    "metz:airbnb-851343255471832371",
    "selestat:booking-le-green-escape",
    "colmar:odalys-city-centre",
    "strasbourg:cerise",
}


FIN11B_IDS = {"colmar:airbnb-969487796081367564", "selestat:airbnb-26680951", "strasbourg:airbnb-8650525"}


FIN13_IDS = {"metz:edgarez-vous", "metz:petit-clement", "colmar:alsalori",
             "colmar:sweet-home-professionnels", "mulhouse:jadore-operator",
             "colmar:airbnb-52953248", "colmar:airbnb-47127014",
             "selestat:see-you-soon-roots", "strasbourg:martines-om",
             "mulhouse:innov-home-1310", "mulhouse:innov-home-5473",
             "strasbourg:mc-33933"}


FIN14_IDS = {"selestat:airbnb-1657968089986699402", "saverne:airbnb-45723050",
             "haguenau:airbnb-14157486", "haguenau:repos-des-escargots",
             "strasbourg:mc-47119",
             "selestat:airbnb-610026936564777207",
             "selestat:airbnb-1268667569650106372",
             "selestat:airbnb-1273273357442372705",
             "selestat:airbnb-50483840",
             "selestat:airbnb-1738314597725258100",
             "selestat:airbnb-1215902949275937290",
             "selestat:airbnb-33540602",
             "selestat:airbnb-12443825",
             "strasbourg:waldner-freundstein",
             "strasbourg:au-pied-du-dome",
             "mulhouse:innov-home-1846",
             "mulhouse:innov-home-3814",
             "colmar:chez-jeanne-bohly", "colmar:city-saint-joseph-ecki",
             "haguenau:airbnb-1571844331384116055",
             "metz:airbnb-850374713832773510", "metz:airbnb-52148511",
             "metz:gf-h57g002756", "metz:gf-h57g002757",
             "saverne:vivaweek-563411",
             "saverne:rives-chateau-1", "saverne:rives-chateau-2",
             "haguenau:airbnb-1650102986754915446",
             "haguenau:airbnb-1277995060354487070",
             "haguenau:airbnb-1277991503769849061",
             "saverne:airbnb-1301355484381852575",
             "metz:lodgis-lpa331708101", "metz:lodgis-lpa26722",
             "mulhouse:barfusser-moka", "mulhouse:barfusser-basalte",
             "mulhouse:barfusser-sylve", "strasbourg:spotahome-1541288",
             "colmar:airbnb-1172440283031932527"}
FIN14_DATED_IDS = {"selestat:airbnb-1657968089986699402",
                   "selestat:airbnb-1268667569650106372", "selestat:airbnb-12443825"}


FIN15B_IDS = {"colmar:gite-nucleaire-946", "colmar:place-de-la-cath-enapparte"}

FIN15B_SERPAPI_IDS = {"mulhouse:airbnb-1394881597897993509",
                      "mulhouse:airbnb-1106402255981840577",
                      "metz:airbnb-525006636075432558"}


FIN15B_BOOKING_IDS = {"mulhouse:booking-11053089", "metz:booking-7724482", "selestat:booking-15250321",
                      "colmar:booking-7307049", "strasbourg:booking-2977100",
                      "mulhouse:booking-13772345", "mulhouse:booking-15796163", "colmar:booking-10438761", "colmar:booking-3060386", "metz:booking-12931385", "metz:booking-12136227", "selestat:booking-14003515", "selestat:booking-8897313", "strasbourg:booking-11014895", "strasbourg:booking-11393889",
                      "colmar:booking-13868175", "colmar:booking-1418103", "colmar:booking-15378575", "selestat:booking-7902587", "selestat:booking-13299358", "selestat:booking-12407754"}


FIN15B_PARTIAL_WINDOWS = {"colmar:booking-13868175", "colmar:booking-1418103", "colmar:booking-15378575", "selestat:booking-7902587", "selestat:booking-13299358", "selestat:booking-12407754"}

FIN15B_RESEARCH_IDS = {"benfeld:airbnb-1168756831103256778", "barr:airbnb-31109467",
                       "brumath:airbnb-1497236", "brumath:airbnb-1041154687272081904",
                       "chatenois:airbnb-50663897", "rouffach:gites-fr-44605"}


FIN19_RESEARCH_IDS = {"benfeld:grandried-261007261"}

FIN21_RESEARCH_IDS = {"chatenois:sharedhouse-62615", "benfeld:gdf-h67g013604",
                      "brumath:gdf-h67g013551", "rouffach:pap-208900829"}
FIN21_IDS = {"belfort:roomlala-263996", "belfort:studlocation-edison",
             "belfort:studlocation-antoinette", "mulhouse:elsasslocation-t2-4e",
             "mulhouse:elsasslocation-t3-2e", "selestat:seloger-268p34x8ayeq",
             "mulhouse:airbnb-33043943", "belfort:locservice-2140664",
             "thionville:innov-home-249", "thionville:tourisme-3332295"}


class HousingCandidateTests(unittest.TestCase):
    def test_fin15b_research_only_housing_stays_out_of_official_scope(self):
        from base04b_research_comparison_model import research_catalog, CANDIDATES
        from base_research_expanded_model import load_research
        from housing_finance_model import housing_finance_options
        from rec06_base_research_model import load_rec06
        from rec04_candidate_capabilities import candidate_capabilities
        data = load_housing_observations()
        official = load_research(include_candidates=True)
        records = [r for r in data["candidates"] if r["id"] in FIN15B_RESEARCH_IDS]
        self.assertEqual({r["id"] for r in records}, FIN15B_RESEARCH_IDS)
        self.assertEqual({r["base_id"] for r in records}, set(CANDIDATES))
        self.assertTrue(all(r["quote_total"] is None and r["availability"] is None for r in records))
        self.assertEqual(sum(len(r.get("planning_observations", [])) for r in records), 5)
        evidence = project_housing_evidence(research=official)
        self.assertFalse(set(evidence["candidates"]["by_base"]) & set(CANDIDATES))
        self.assertFalse(set(project_housing_evidence(data,research=official)["candidates"]["by_base"]) & set(CANDIDATES))
        expanded = research_catalog(official)
        scoped = project_housing_evidence(research=expanded)
        self.assertEqual({r["id"] for b in CANDIDATES for r in scoped["candidates"]["by_base"][b]},
                         FIN15B_RESEARCH_IDS | FIN19_RESEARCH_IDS | FIN21_RESEARCH_IDS)
        fin19 = [r for r in scoped["candidates"]["by_base"]["benfeld"]
                 if r["id"] in FIN19_RESEARCH_IDS]
        self.assertEqual({r["id"] for r in fin19}, FIN19_RESEARCH_IDS)
        for row in fin19:
            self.assertEqual(row["status"], "preliminary")
            for field in ("quote_total", "availability", "verified_internet", "deposit",
                          "contract_terms", "cancellation_terms"):
                self.assertIsNone(row[field])
            self.assertFalse(row.get("planning_observations"))
        window = {"checkin":"2027-09-23","checkout":"2027-11-11","nights":49,"travelers":2}
        refs = housing_finance_options(window,official,evidence,load_rec06())
        self.assertFalse(set(r["base_id"] for r in refs) & set(CANDIDATES))
        caps = candidate_capabilities(include_base04b_research=True)
        for base in CANDIDATES:
            self.assertFalse(caps[base]["official_plan_supported"])
            self.assertFalse(caps[base]["scenario_selectable"])
            self.assertFalse(caps[base]["detailed_budget_supported"])
        invalid = deepcopy(data)
        invalid["candidates"][-1]["base_id"] = "not-a-research-city"
        with self.assertRaises(ValueError):
            validate_housing_observations(invalid)
        invalid = deepcopy(data)
        invalid["monthly_offers"][0]["base_id"] = "benfeld"
        with self.assertRaises(ValueError):
            validate_housing_observations(invalid, research=expanded)

    def test_fin19_rechecks_do_not_promote_alias_or_incomplete_terms(self):
        from base04b_research_comparison_model import research_catalog
        from base_research_expanded_model import load_research
        from housing_finance_model import housing_finance_options
        from rec06_base_research_model import load_rec06
        data = load_housing_observations()
        by_id = {row["id"]: row for row in data["candidates"]}
        benfeld = by_id["benfeld:grandried-261007261"]
        self.assertIn("649721428950564223", benfeld["amenities"])
        self.assertFalse(any("649721428950564223" in row["source_url"]
                             for row in data["candidates"]))
        old_rouffach = by_id["rouffach:gites-fr-44605"]
        self.assertNotIn("gites.fr", old_rouffach["source_url"])
        self.assertIn("https://www.gites.fr/44605", old_rouffach["amenities"])
        for row in (benfeld, old_rouffach):
            self.assertEqual(row["status"], "preliminary")
            self.assertFalse(row.get("planning_observations"))
            for field in ("quote_total", "availability", "verified_internet", "deposit",
                          "contract_terms", "cancellation_terms"):
                self.assertIsNone(row[field])
        monthly = {row["listing_id"]: row for row in data["monthly_offers"]}
        for ident in ("chez-xavier-moder", "3315725818"):
            row = monthly[ident]
            self.assertFalse(housing._qualified_monthly_offer(row))
            self.assertIsNone(row["available_on_dates"])
            self.assertIsNone(row["mandatory_fees_complete"])
            self.assertIsNone(row["internet_verified"])
            self.assertIsNone(row["workspace_verified"])
        self.assertEqual(monthly["3315725818"]["bedrooms"], 0)
        self.assertIs(monthly["3315725818"]["utilities"]["internet"], False)
        official = load_research(include_candidates=True)
        expanded = research_catalog(official)
        window = {"checkin":"2027-09-23","checkout":"2027-11-11","nights":49,"travelers":2}
        refs = housing_finance_options(window, expanded,
            project_housing_evidence(research=expanded), load_rec06())
        for row in (benfeld, old_rouffach):
            matches = [ref for ref in refs if ref["id"] == "candidate:" + row["id"]]
            ref, = matches
            self.assertFalse(ref["applicable"])
            self.assertFalse(ref["complete_expense"])
            self.assertIsNone(ref["amount"])
            self.assertIsNone(ref["deposit"])
        self.assertFalse(any(ref["source_url"] in {monthly[i]["source_url"]
                         for i in ("chez-xavier-moder", "3315725818")}
                         and ref["applicable"] for ref in refs))

    def test_fin15b_booking_totals_are_dated_nonadoptable_context(self):
        from decimal import Decimal
        from housing_finance_model import housing_finance_options, housing_finance_hypothesis
        from rec06_base_research_model import load_rec06
        from base_research_expanded_model import load_research
        from stay_financial_projection import _preliminary_housing
        data = load_housing_observations()
        records = [r for r in data["candidates"] if r["id"] in FIN15B_BOOKING_IDS]
        self.assertEqual({r["id"] for r in records}, FIN15B_BOOKING_IDS)
        expected = {"mulhouse:booking-11053089": "1924.75",
                    "metz:booking-7724482": "2304.96",
                    "selestat:booking-15250321": "2472.95",
                    "colmar:booking-7307049": "3795.36",
                    "strasbourg:booking-2977100": "3723.25",
                    "mulhouse:booking-13772345": "2532.81",
                    "mulhouse:booking-15796163": "2734.69",
                    "colmar:booking-10438761": "3858.00",
                    "colmar:booking-3060386": "3877.20",
                    "metz:booking-12931385": "3251.64",
                    "metz:booking-12136227": "3567.33",
                    "selestat:booking-14003515": "2741.13",
                    "selestat:booking-8897313": "3999.29",
                    "strasbourg:booking-11014895": "3759.59",
                    "strasbourg:booking-11393889": "3831.81",
                    "colmar:booking-13868175": "3977.54",
                    "colmar:booking-1418103": "3776.48",
                    "colmar:booking-15378575": "4545.91",
                    "selestat:booking-7902587": "5005.06",
                    "selestat:booking-13299358": "5093.55",
                    "selestat:booking-12407754": "5194.35"}
        for row in records:
            self.assertEqual(len(row["planning_observations"]), 4 if row["id"] in FIN15B_PARTIAL_WINDOWS else 5)
            self.assertIsNone(row["quote_total"])
            self.assertIsNone(row["availability"])
            self.assertIsNone(row["deposit"])
            self.assertEqual(Decimal(str(row["planning_observations"][-1]["amount"])), Decimal(expected[row["id"]]))
            for obs in row["planning_observations"]:
                self.assertEqual(obs["unit"], "displayed_stay_total")
                self.assertEqual(sum(Decimal(str(v)) for v in obs["components"].values()), Decimal(str(obs["amount"])))
        research = load_research(include_candidates=True)
        evidence = project_housing_evidence(data, research=research)
        window = {"checkin": "2027-09-23", "checkout": "2027-11-11", "nights": 49, "travelers": 2}
        rows = [r for r in housing_finance_options(window, research, evidence, load_rec06())
                if r["kind"] == "preliminary_stay_total"]
        self.assertEqual(len(rows), 99)
        self.assertEqual(len({r["property_key"] for r in rows}), 21)
        self.assertTrue(all(r["related_observations"] == (5 if r["base_id"]+":booking-"+r["property_key"].split(":")[1] in FIN15B_PARTIAL_WINDOWS else 6) for r in rows))
        for row in rows:
            self.assertFalse(row["applicable"])
            self.assertFalse(row["complete_expense"])
            self.assertIsNone(row["deposit"])
            self.assertNotIn("mandatory_taxes", row["components"])
            with self.assertRaises(ValueError):
                housing_finance_hypothesis(row, window, eur_fx=6.3, chf_fx=7.1)
        for base in ("metz", "mulhouse", "selestat"):
            self.assertIsNone(_preliminary_housing(base, window, evidence, 6.3, 7.1))
        for field, value in (("amount", 1), ("components", {"lodging": 1, "published_taxes_and_fees": -1}),
                             ("source_url", "https://www.booking.com/hotel/fr/other.html"),
                             ("unit", "displayed_monthly")):
            modified = deepcopy(data)
            candidate = next(r for r in modified["candidates"] if r["id"] in FIN15B_BOOKING_IDS)
            candidate["planning_observations"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_housing_observations(modified, research=research)

    def test_fin15b_dated_range_exact_window_dedup_and_conflicts(self):
        from decimal import Decimal
        from housing_finance_model import housing_finance_options, dated_stay_context
        from base_research_expanded_model import load_research
        from rec06_base_research_model import load_rec06
        research = load_research(include_candidates=True)
        evidence = project_housing_evidence(research=research)
        window = {"checkin":"2027-09-23","checkout":"2027-11-11","nights":49,"travelers":2}
        rows = housing_finance_options(window,research,evidence,load_rec06())
        scope = {"colmar","metz","mulhouse","selestat","strasbourg"}
        bands = dated_stay_context(scope,window,rows,eur_fx=6.30)
        self.assertEqual(len(bands),5)
        self.assertEqual({b["base_id"]:b["count"] for b in bands}, {"colmar":5,"selestat":6,"metz":3,"mulhouse":3,"strasbourg":3})
        self.assertTrue(all(b["adoptable"] is False for b in bands))
        for end,n,col,sel in (("2027-10-22",29,4,3),("2027-10-27",34,6,6),("2027-11-01",39,6,6),("2027-11-06",44,6,6)):
            result=dated_stay_context(scope,{**window,"checkout":end,"nights":n},rows,eur_fx=6.30)
            counts={b["base_id"]:b["count"] for b in result}
            self.assertEqual((counts["colmar"],counts["selestat"]),(col,sel))
        mulhouse = next(b for b in bands if b["base_id"]=="mulhouse")
        self.assertEqual(mulhouse["eur"], {"min":Decimal("1924.75"), "median":Decimal("2532.81"),
                                          "max":Decimal("2734.69")})
        self.assertEqual(mulhouse["brl"]["min"],Decimal("12125.93"))
        a = next(r for r in rows if r["kind"]=="preliminary_stay_total" and
                 r["property_key"]=="booking:11053089" and r["checkout"]==window["checkout"])
        self.assertEqual(dated_stay_context(scope,window,rows+[deepcopy(a)],eur_fx=6.30),bands)
        conflict = {**a,"amount":a["amount"]+1}
        band = next(b for b in dated_stay_context(scope,window,rows+[conflict],eur_fx=6.30)
                    if b["base_id"]=="mulhouse")
        self.assertEqual(band["count"],2)
        self.assertEqual(band["conflicts_excluded"],1)
        self.assertEqual(dated_stay_context(scope,{**window,"checkout":"2027-11-10"},rows,eur_fx=6.30),[])
        self.assertEqual(dated_stay_context(scope,{**window,"travelers":1},rows,eur_fx=6.30),[])

    def test_fin15b_compact_card_only_hides_redundant_candidate_header(self):
        from housing_finance_ui import compact_property_observations
        candidate=({"kind":"candidate","amount":None},{"label":"Ficha"})
        priced=({"kind":"preliminary_stay_total","amount":1924.75},{"label":"Preço"})
        other=({"kind":"historical_rec06","amount":None},{"label":"Histórico"})
        group=[candidate,priced,other]
        self.assertEqual(compact_property_observations(group),[priced,other])
        self.assertEqual(compact_property_observations([candidate]),[candidate])
        self.assertEqual(len(group),3)

    def test_fin15b_other_windows_only_collapse_presentation(self):
        from housing_finance_ui import split_other_stay_windows
        window={"checkin":"2027-09-23","checkout":"2027-11-11"}
        current={"kind":"preliminary_stay_total",**window}
        other={**current,"checkout":"2027-10-22"}
        monthly={**other,"kind":"preliminary_monthly"}
        pairs=[(current,{}),(other,{}),(monthly,{})]
        shown,collapsed=split_other_stay_windows(pairs,window)
        self.assertEqual(shown,[pairs[0],pairs[2]])
        self.assertEqual(collapsed,[pairs[1]])
        self.assertEqual(len(pairs),3)

    def test_fin15b_booking_total_ui_read_only(self):
        from streamlit.testing.v1 import AppTest
        from unittest.mock import patch
        from housing_finance_ui import observed_total_display, LABELS, COMPONENTS
        from housing_finance_model import housing_finance_options
        from rec06_base_research_model import load_rec06
        from base_research_expanded_model import load_research
        research = load_research(include_candidates=True)
        evidence = project_housing_evidence(research=research)
        window = {"checkin": "2027-09-23", "checkout": "2027-11-11", "nights": 49, "travelers": 2}
        rows = housing_finance_options(window, research, evidence, load_rec06())
        row = next(r for r in rows if r["kind"] == "preliminary_stay_total"
                   and r["property_key"] == "booking:11053089" and r["checkout"] == window["checkout"])
        self.assertIn("12.125,93", observed_total_display(row, window, 6.30, 7.10))
        self.assertEqual(observed_total_display(row, {**window, "checkout":"2027-10-22"}, 6.30, 7.10),
                         "Outra janela · não extrapolar")
        self.assertIn("não adotável", LABELS[row["kind"]])
        self.assertIn("agregados", COMPONENTS["published_taxes_and_fees"])
        app = AppTest.from_string("""
from housing_finance_ui import render_housing_catalog
from financial_quote_handoff import load_housing_references
window = {"checkin":"2027-09-23","checkout":"2027-11-11","nights":49,"travelers":2}
research, rows = load_housing_references(window, "fin15b-ui-test")
render_housing_catalog(rows,research,{r["id"]:r["name"] for r in research["cities"]},{"mulhouse"},window,6.30,7.10)
""", default_timeout=120).run()
        self.assertFalse(app.exception, [e.message for e in app.exception])
        table = next(f.value for f in app.dataframe if "Evidência" in f.value.columns)
        observed = table[table["Evidência"] == LABELS["preliminary_stay_total"]]
        self.assertEqual(len(observed), 15)
        self.assertEqual(sum("observado)" in str(x) for x in observed["Valor conhecido (R$)"]), 3)
        band_table = next(f.value for f in app.dataframe if "Sensibilidade da mediana" in f.value.columns)
        self.assertEqual(int(band_table.iloc[0]["Imóveis"]), 3)
        self.assertTrue(all("não adotável" in str(x) for x in observed["Compatibilidade"]))
        with patch("financial_quotes_ui.window_for_days", return_value=window):
            quotes = AppTest.from_string("""
from financial_quotes_ui import _render_housing
from trip_plan_model import new_plan
from data_model import load_data
_render_housing(load_data(),new_plan(base="mulhouse"),False,None,current_report=None)
""", default_timeout=120).run()
            self.assertFalse(quotes.exception, [e.message for e in quotes.exception])
            table = next(f.value for f in quotes.dataframe if "Origem" in f.value.columns)
            self.assertEqual(sum(table["Origem"] == LABELS["preliminary_stay_total"]), 15)
            quotes.selectbox(key="fin05d_selected").set_value(row["id"]).run()
            self.assertFalse(quotes.exception, [e.message for e in quotes.exception])
            self.assertTrue(any("Total observado em reais" in c.value for c in quotes.caption))
            self.assertFalse(any(b.key == "fin05d_send_reference" for b in quotes.button))
            quotes.radio(key="fin05d_filter").set_value("Aplicáveis à janela").run()
            self.assertFalse(quotes.exception, [e.message for e in quotes.exception])
            for frame in quotes.dataframe:
                if "Origem" in frame.value.columns:
                    self.assertNotIn(LABELS["preliminary_stay_total"], list(frame.value["Origem"]))

    def test_fin15b_serpapi_long_stays_remain_partial(self):
        from decimal import Decimal
        from stay_financial_projection import _preliminary_housing
        data = load_housing_observations()
        records = [r for r in data["candidates"] if r["id"] in FIN15B_SERPAPI_IDS]
        self.assertEqual({r["id"] for r in records}, FIN15B_SERPAPI_IDS)
        expected = {"mulhouse:airbnb-1394881597897993509": "984.13",
                    "mulhouse:airbnb-1106402255981840577": "1117.68",
                    "metz:airbnb-525006636075432558": "1243.16"}
        for row in records:
            obs, = row["planning_observations"]
            self.assertEqual(Decimal(str(obs["amount"])), Decimal(expected[row["id"]]))
            self.assertEqual(sum(Decimal(str(v)) for v in obs["components"].values()), Decimal(expected[row["id"]]))
            self.assertEqual(obs["unit"], "displayed_monthly")
            self.assertIsNone(row["quote_total"])
            self.assertIsNone(row["availability"])
            self.assertIsNone(row["verified_internet"])
            self.assertIsNone(_preliminary_housing(row["base_id"],
                {"checkin": obs["checkin"], "checkout": obs["checkout"], "travelers": 2, "nights": 49},
                {"candidates": {"by_base": {row["base_id"]: [row]}}}, 6.30, 7.10))

    def test_fin08_monthly_references_are_not_couple_quotes(self):
        data = load_housing_observations()
        rows = {r["listing_id"]: r for r in data["monthly_offers"]
                if r["platform"] == "morningcroissant"}
        for ident, price in (("43348", 1990), ("34361", 1736), ("29498", 1450),
                             ("34371", 1300)):
            with self.subTest(ident=ident):
                row = rows[ident]
                self.assertEqual(row["advertised_monthly"], price)
                self.assertEqual(row["price_terms"]["scope"], "couple_unconfirmed")
                self.assertFalse(housing._qualified_monthly_offer(row))
                self.assertIsNone(row["available_on_dates"])
                self.assertIsNone(row["mandatory_fees_complete"])
        self.assertEqual(len(data["quotes"]), 0)

    def test_candidates_do_not_count_as_quotes(self):
        data = load_housing_observations()
        result = project_housing_candidates(data)
        new = [c for c in data["candidates"] if c["id"] in DATA55_IDS]
        added = [c for c in data["candidates"] if c["id"] in FIN07B_IDS]
        fin08 = [c for c in data["candidates"] if c["id"] in FIN08_IDS]
        self.assertEqual({c["id"] for c in fin08}, FIN08_IDS)
        self.assertTrue(all(c["status"] == "preliminary" and c["quote_total"] is None
                            and c["availability"] is None and c["verified_internet"] is None
                            for c in fin08))
        fin11b = [c for c in data["candidates"] if c["id"] in FIN11B_IDS]
        self.assertEqual({c["id"] for c in fin11b}, FIN11B_IDS)
        self.assertTrue(all(c["status"] == "preliminary" and c["quote_total"] is None
                            and c["availability"] is None and c["verified_internet"] is None
                            and c["deposit"] is None for c in fin11b))
        fin13 = [c for c in data["candidates"] if c["id"] in FIN13_IDS]
        self.assertEqual({c["id"] for c in fin13}, FIN13_IDS)
        self.assertTrue(all(c["status"] == "preliminary" and c["quote_total"] is None
                            and c["availability"] is None and c["verified_internet"] is None
                            and c["deposit"] is None and not c.get("planning_observations")
                            for c in fin13))
        fin14 = [c for c in data["candidates"] if c["id"] in FIN14_IDS]
        self.assertEqual({c["id"] for c in fin14}, FIN14_IDS)
        self.assertTrue(all(c["status"] == "preliminary" and c["quote_total"] is None
                            and c["availability"] is None and c["verified_internet"] is None
                            and c["deposit"] is None for c in fin14))
        fin15b = [c for c in data["candidates"] if c["id"] in FIN15B_IDS]
        self.assertEqual({c["id"] for c in fin15b}, FIN15B_IDS)
        # The aggregator titled Maisonsgoutte as Sélestat; it is 18 km away.
        self.assertFalse(any("115309" in c["source_url"] for c in data["candidates"]))
        self.assertTrue(all(c["status"] == "preliminary" and c["quote_total"] is None
                            and c["availability"] is None and c["verified_internet"] is None
                            and c["deposit"] is None and not c.get("planning_observations")
                            for c in fin15b))
        historical = [c for c in data["candidates"] if c["id"] not in DATA55_IDS | FIN07B_IDS | FIN08_IDS | FIN11B_IDS | FIN13_IDS | FIN14_IDS | FIN15B_IDS | FIN15B_SERPAPI_IDS | FIN15B_BOOKING_IDS | FIN15B_RESEARCH_IDS | FIN19_RESEARCH_IDS | FIN21_IDS | FIN21_RESEARCH_IDS]
        self.assertEqual({c["id"] for c in added}, FIN07B_IDS)
        self.assertTrue(all(c["status"] == "preliminary" and c["quote_total"] is None
                            and c["availability"] is None for c in added))
        self.assertEqual({c["id"] for c in new}, DATA55_IDS)
        fin21 = [c for c in data["candidates"] if c["id"] in FIN21_IDS | FIN21_RESEARCH_IDS]
        self.assertEqual({c["id"] for c in fin21}, FIN21_IDS | FIN21_RESEARCH_IDS)
        self.assertTrue(all(c["status"] == "preliminary" and c["quote_total"] is None
                            and c["availability"] is None and not c.get("planning_observations")
                            for c in fin21))
        self.assertEqual(len(historical), 15)
        baseline = project_housing_candidates({**data, "candidates": historical})
        self.assertEqual(len(baseline["by_base"]), 5)
        self.assertTrue(all(len(rows) == 3 for rows in baseline["by_base"].values()))
        self.assertEqual(result["documentary_candidates"], 26 + len(FIN08_IDS) + len(FIN11B_IDS) + len(FIN13_IDS) + len(FIN14_IDS) + len(FIN15B_IDS) + len(FIN15B_SERPAPI_IDS) + len(FIN15B_BOOKING_IDS) + len(FIN15B_RESEARCH_IDS) + len(FIN19_RESEARCH_IDS) + len(FIN21_IDS) + len(FIN21_RESEARCH_IDS))
        self.assertEqual(len(result["by_base"]["selestat"]), 4 + sum(
            c["base_id"] == "selestat" for c in fin08 + fin11b + fin13 + fin14 + fin15b + fin21 + [r for r in data["candidates"] if r["id"] in FIN15B_BOOKING_IDS]))
        self.assertEqual(len(result["by_base"]["saverne"]), 5 + sum(
            c["base_id"] == "saverne" for c in fin08 + fin14))
        self.assertTrue(all(c["status"] == "preliminary" for c in new))
        self.assertEqual(result["complete_quotes_from_candidates"], 0)
        self.assertEqual(project_housing_observations(data)["documented"], len(data["quotes"]))
        rows = scope_rows(build_living_view())
        self.assertEqual(sum(len(r["housing_candidates"]) for r in rows), sum(
            c["base_id"] in {r["id"] for r in rows} for c in data["candidates"]))
        for candidate in added:
            self.assertIn(candidate["id"], {r["id"] for r in result["by_base"][candidate["base_id"]]})
        self.assertEqual(documented_housing_counts(rows)["with_documented_quotes"], 0)
        self.assertTrue(all(r["remote_work"]["residential_internet_2027"] is None for r in rows))
        self.assertEqual(sum(c["status"] == "preliminary" for c in historical), 1)

    def test_fin14_dated_price_is_reconciled_and_not_external_municipality(self):
        from decimal import Decimal
        data = load_housing_observations()
        row = next(r for r in data["candidates"] if r["id"] == "selestat:airbnb-1657968089986699402")
        self.assertEqual(row["base_id"], "selestat")
        obs, = row["planning_observations"]
        self.assertEqual((obs["checkin"], obs["checkout"], obs["travelers"], obs["currency"]),
                         ("2027-09-23", "2027-10-22", 2, "EUR"))
        self.assertEqual(sum(Decimal(str(v)) for v in obs["components"].values()), Decimal("1499.62"))
        self.assertEqual(obs["unit"], "displayed_monthly")
        self.assertIsNone(row["quote_total"])
        peripheral = ("48866429", "1239499295629986362", "1631203201792857044",
                      "48048927", "50968714", "1547159966296327884",
                      "1210969757859236319", "41470180", "1735604679102838201",
                      "1275259154972762974", "1262993070682601382", "1824906022157350162")
        self.assertFalse(any(pid in r["source_url"] for pid in peripheral for r in data["candidates"]))
        for item in data["candidates"]:
            if item["id"] in FIN14_IDS - FIN14_DATED_IDS:
                self.assertFalse(item.get("planning_observations"))
                self.assertIsNone(item["quote_total"])
        self.assertEqual(sum(r["id"] == "saverne:airbnb-45723050" for r in data["candidates"]), 1)
        expected = {"selestat:airbnb-1268667569650106372": Decimal("1703.52"),
                    "selestat:airbnb-12443825": Decimal("1827.04")}
        for ident, amount in expected.items():
            item = next(r for r in data["candidates"] if r["id"] == ident)
            price, = item["planning_observations"]
            self.assertEqual((item["base_id"], price["checkin"], price["checkout"],
                              price["travelers"], price["currency"], price["unit"]),
                             ("selestat", "2027-09-23", "2027-10-22", 2, "EUR", "displayed_monthly"))
            self.assertEqual(sum(Decimal(str(v)) for v in price["components"].values()), amount)
            self.assertEqual(Decimal(str(price["amount"])), amount)
            self.assertIsNone(item["quote_total"])
            self.assertIsNone(item["availability"])
        self.assertFalse(any(pid in r["source_url"] for pid in
                             ("1759648462235023114", "53225009") for r in data["candidates"]))

    def test_fin14_colmar_interactive_monthly_display_is_not_a_quote(self):
        data = load_housing_observations()
        rows = {r["id"]: r for r in data["candidates"]}
        new = rows["colmar:airbnb-1172440283031932527"]
        existing = rows["colmar:airbnb-969487796081367564"]
        self.assertEqual(new["base_id"], "colmar")
        self.assertIn("EUR1987 por mês", new["amenities"])
        self.assertIn("EUR1671,33/mês", existing["amenities"])
        self.assertEqual([o["currency"] for o in existing["planning_observations"]], ["BRL", "BRL"])
        for row in (new, existing):
            self.assertIsNone(row["quote_total"])
            self.assertIsNone(row["availability"])
            self.assertIsNone(row["deposit"])
        self.assertFalse(new.get("planning_observations"))
        self.assertEqual(len(data["quotes"]), 0)

    def test_fin14_local_operator_candidates_remain_documentary(self):
        data = load_housing_observations()
        candidates = {r["id"]: r for r in data["candidates"]}
        for ident, base in (("strasbourg:waldner-freundstein", "strasbourg"),
                            ("strasbourg:au-pied-du-dome", "strasbourg"),
                            ("mulhouse:innov-home-1846", "mulhouse"),
                            ("mulhouse:innov-home-3814", "mulhouse"),
                            ("colmar:chez-jeanne-bohly", "colmar"),
                            ("colmar:city-saint-joseph-ecki", "colmar"),
                            ("haguenau:airbnb-1571844331384116055", "haguenau"),
                            ("metz:airbnb-850374713832773510", "metz"),
                            ("metz:airbnb-52148511", "metz"),
                            ("metz:gf-h57g002756", "metz"),
                            ("metz:gf-h57g002757", "metz"),
                            ("saverne:vivaweek-563411", "saverne"),
                            ("saverne:rives-chateau-1", "saverne"),
                            ("saverne:rives-chateau-2", "saverne"),
                            ("haguenau:airbnb-1650102986754915446", "haguenau"),
                            ("haguenau:airbnb-1277995060354487070", "haguenau"),
                            ("haguenau:airbnb-1277991503769849061", "haguenau"),
                            ("saverne:airbnb-1301355484381852575", "saverne"),
                            ("metz:lodgis-lpa331708101", "metz"),
                            ("metz:lodgis-lpa26722", "metz"),
                            ("mulhouse:barfusser-moka", "mulhouse"),
                            ("mulhouse:barfusser-basalte", "mulhouse"),
                            ("mulhouse:barfusser-sylve", "mulhouse"),
                            ("strasbourg:spotahome-1541288", "strasbourg")):
            with self.subTest(ident=ident):
                row = candidates[ident]
                self.assertEqual(row["base_id"], base)
                self.assertIsNone(row["quote_total"])
                self.assertIsNone(row["availability"])
                self.assertIsNone(row["deposit"])
                self.assertFalse(row.get("planning_observations"))
        self.assertFalse(any(r["listing_id"] in ("46007", "41676", "25726", "1541288", "ut1706926",
                                                    "ut1734062", "ut1682493")
                             for r in data["monthly_offers"]))

    def test_fin14_flatio_30_day_references_keep_conflicts_and_remain_preliminary(self):
        rows = {r["listing_id"]: r for r in load_housing_observations()["monthly_offers"]
                if r["platform"] == "flatio" and r["base_id"] == "metz"}
        for ident, price in (("101411", 1415), ("101405", 1740), ("101430", 2417)):
            with self.subTest(ident=ident):
                row = rows[ident]
                self.assertEqual(row["price_basis"], "advertised_average_per_30_days")
                self.assertEqual(row["advertised_monthly"], price)
                self.assertEqual(row["min_stay_days"], 5)
                self.assertIsNone(row["refundable_deposit"])
                self.assertIsNone(row["available_on_dates"])
                self.assertIsNone(row["mandatory_fees_complete"])
                self.assertFalse(housing._qualified_monthly_offer(row))
        self.assertIn("layout_ambiguous", rows["101405"]["evidence_issues"])

    def test_fin14_requalification_distinguishes_studio_and_unresolved_costs(self):
        rows = {r["listing_id"]: r for r in load_housing_observations()["monthly_offers"]}
        for ident in ("43476", "45245", "21368", "44473", "44996", "r466201682"):
            with self.subTest(ident=ident):
                self.assertEqual(rows[ident]["source_rechecked_at"], "2026-12-14")
                self.assertFalse(housing._qualified_monthly_offer(rows[ident]))
                self.assertIsNone(rows[ident]["available_on_dates"])
        self.assertEqual(rows["45245"]["bedrooms"], 0)
        self.assertEqual(rows["43476"]["bedrooms"], 1)
        self.assertIn("conflicting_versions", rows["43476"]["evidence_issues"])

    def test_fin14_monthly_rechecks_and_scope(self):
        rows = {r["listing_id"]: r for r in load_housing_observations()["monthly_offers"]}
        for ident, amount, internet in (("41358", 845, False), ("41511", 620, None),
                                        ("42960", 1250, False), ("47248", 3000, True)):
            with self.subTest(ident=ident):
                row = rows[ident]
                self.assertEqual(row["source_status"], "individual_rechecked")
                self.assertEqual(row["source_rechecked_at"], "2026-12-14")
                self.assertEqual(row["advertised_monthly"], amount)
                self.assertIs(row["utilities"]["internet"], internet)
                self.assertIsNone(row["available_on_dates"])
                self.assertIsNone(row["mandatory_fees_complete"])
        self.assertEqual(rows["47248"]["bedrooms"], 2)
        self.assertEqual(rows["47248"]["refundable_deposit"], 1000)
        self.assertEqual(rows["47248"]["cleaning_fee"], 90)

    def test_cannot_promote_candidates_to_confirmations(self):
        data = load_housing_observations()
        for field, value in (("availability", True), ("verified_internet", True),
                             ("quote_total", 2000), ("travelers", True),
                             ("source_url", "http://example.com"), ("checkout", "2027-10-01")):
            bad = deepcopy(data)
            bad["candidates"][0][field] = value
            with self.assertRaises(ValueError):
                validate_housing_observations(bad)
        bad = deepcopy(data)
        bad["candidates"].append(deepcopy(bad["candidates"][0]))
        with self.assertRaises(ValueError):
            validate_housing_observations(bad)

    def test_exact_shared_window_and_no_repetition(self):
        data = load_housing_observations()
        window = data["hypothetical_window"]
        self.assertEqual((window["checkin"], window["checkout"], window["travelers"]),
                         ("2027-09-29", "2027-11-27", 2))
        for candidate in data["candidates"]:
            self.assertTrue(set(window).isdisjoint(candidate))
        for field, value in (("checkin", "2027-09-28"), ("checkout", "2027-11-26"),
                             ("travelers", True), ("travelers", 1), ("limitations", "")):
            bad = deepcopy(data)
            bad["hypothetical_window"][field] = value
            with self.assertRaises(ValueError):
                project_housing_evidence(bad)
        bad = deepcopy(data)
        del bad["hypothetical_window"]
        with self.assertRaises(ValueError):
            validate_housing_observations(bad)

    def test_single_validation_in_runtime_projection_and_injected_input(self):
        data = load_housing_observations()
        original = deepcopy(data)
        with patch.object(housing, "_validate_candidates", wraps=housing._validate_candidates) as validate:
            result = project_housing_evidence()
            self.assertEqual(validate.call_count, 1)
        with patch.object(housing, "_validate_candidates", wraps=housing._validate_candidates) as validate:
            view = build_living_view(housing_observations=data)
            self.assertEqual(validate.call_count, 1)
        self.assertEqual(data, original)
        self.assertEqual(result["candidates"]["documentary_candidates"], 26 + len(FIN08_IDS) + len(FIN11B_IDS) + len(FIN13_IDS) + len(FIN14_IDS) + len(FIN15B_IDS) + len(FIN15B_SERPAPI_IDS) + len(FIN15B_BOOKING_IDS) + len(FIN21_IDS))
        self.assertTrue(all(r["housing_candidate_window"] == data["hypothetical_window"]
                            for r in scope_rows(view)))
