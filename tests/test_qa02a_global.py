import unittest
from pathlib import Path
from unittest.mock import patch
from tools.visual_qa.global_qa.scenarios import SCENARIOS, inventory, select_scenarios, PRIORITY_SCENARIOS
from tools.visual_qa.global_qa.isolation import app_environment, require_isolation
from tools.visual_qa.global_qa.report import validate, validate_tiles
from ux64_navigation_model import PUBLIC_TASKS

class GlobalQAContractTest(unittest.TestCase):
    def test_public_inventory(self):
        self.assertEqual(len(inventory(PUBLIC_TASKS)),11)
        self.assertEqual({s.subtab for s in SCENARIOS if s.subtab},{"Resumo","Logística","Custos","Rotina"})
        self.assertEqual({s.fixture for s in SCENARIOS},{"filled","empty","partial","grouped","dense","financial","quote-linked","review-agenda"})
        with self.assertRaises(ValueError):
            inventory({"Explorar":("New",)})

    def test_priority_profiles(self):
        desktop=select_scenarios("desktop","all")
        self.assertEqual(desktop,list(SCENARIOS))
        for profile,count in (("mobile",38),("ultrawide",25)):
            subset=select_scenarios(profile,"all",priority_only=True)
            self.assertEqual(len(subset),count)
            self.assertEqual({s.id for s in subset},PRIORITY_SCENARIOS[profile])
            self.assertEqual({s.area for s in subset},set(PUBLIC_TASKS))
            self.assertEqual(select_scenarios(profile,"all"),desktop)
        self.assertTrue({"italy-generated","italy-fifteen","italy-housing","italy-costs","italy-review","italy-day-editor"}<=PRIORITY_SCENARIOS["mobile"])
        self.assertTrue({"italy-generated","italy-fifteen"}<=PRIORITY_SCENARIOS["ultrawide"])
        mobile=select_scenarios("mobile","all",priority_only=True)
        self.assertEqual({(s.area,s.task) for s in mobile},set(inventory(PUBLIC_TASKS)))
        with self.assertRaises(ValueError):
            select_scenarios("desktop","all",priority_only=True)
        with self.assertRaises(ValueError):
            select_scenarios("mobile","all",["unknown"],priority_only=True)

    def test_financial_alternative_requires_real_hypothesis(self):
        by_id={s.id:s for s in SCENARIOS}
        self.assertIn(("simulation","official",""),by_id["simulations"].steps)
        for name in ("simulations-alternative","simulations-custom"):
            self.assertIn(("simulation","changed",""),by_id[name].steps)
            self.assertIn(name,PRIORITY_SCENARIOS["mobile"])
            self.assertIn(name,PRIORITY_SCENARIOS["ultrawide"])

        self.assertIn(("financial_handoffs","",""),by_id["simulations-handoffs"].steps)
        for profile in ("mobile","ultrawide"):
            self.assertIn("simulations-handoffs",PRIORITY_SCENARIOS[profile])

    def test_fixtures_use_canonical_models(self):
        from tools.visual_qa.global_qa.fixtures import build_fixture
        from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE
        for name in ("filled","partial","grouped","dense","financial"):
            plan,wishes=build_fixture(name)
            self.assertEqual({v["stage"] for v in plan["flexible_visits"]},{ITALY_STAGE,FRANCE_STAGE})
            self.assertEqual(len(plan["flexible_visits"]),4)
            self.assertTrue(plan["packages"])
            self.assertTrue(wishes["items"])
        financial,_=build_fixture("financial")
        self.assertEqual(financial["italy_proposal"]["days"],financial["italy_days"])
        from route_budget_model import grounded_itinerary_projection
        from data_model import load_data
        from italy_financial_status import italy_status
        self.assertFalse(italy_status(grounded_itinerary_projection(load_data(),False,financial))["can_open_plan"])
        plan,wishes=build_fixture("empty")
        self.assertFalse(plan["flexible_visits"])
        self.assertFalse(wishes["items"])

    def test_review_agenda_fixture_has_dates_and_pagination(self):
        from tools.visual_qa.global_qa.fixtures import build_fixture
        from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE, selected_rows
        from attractions_model import load_attractions
        plan,_=build_fixture("review-agenda")
        rows=selected_rows(plan,load_attractions())
        italian=[row for row in rows if row["stage"]==ITALY_STAGE]
        european=[row for row in rows if row["stage"]==FRANCE_STAGE]
        self.assertEqual(len(italian),2)
        self.assertTrue(any(row["exact_dates"] for row in italian))
        self.assertTrue(any(not row["exact_dates"] for row in italian))
        self.assertGreater(len(european),8)

    def test_group_fixture(self):
        from tools.visual_qa.global_qa.fixtures import build_fixture,build_group_fixture
        plan,_=build_fixture("grouped")
        groups=build_group_fixture(plan)
        self.assertEqual(groups,build_group_fixture(plan))
        self.assertEqual(len(groups["groups"]),1)
        group=groups["groups"][0]
        self.assertEqual(group["nights"],1)
        self.assertEqual(len(group["destinations"]),2)
        self.assertIsNotNone(group["start_date"])

    def test_tile_continuity(self):
        def tiles(*tops):
            return [{"top":t,"height":900,"total":2500} for t in tops]
        self.assertTrue(validate_tiles(tiles(0,760,1520,1600),60))
        self.assertFalse(validate_tiles(tiles(0,1600),60))
        self.assertFalse(validate_tiles(tiles(0,760,760,1600),60))
        self.assertFalse(validate_tiles(tiles(0,760),60))
        self.assertFalse(validate_tiles(tiles(0,760,1520,1600),None))

    def test_expected_manifest_identity(self):
        manifest={"sha":"a"*40,"profile":"desktop","area":"Explorar","expected":[],"cases":[]}
        errors=validate(Path("."),manifest,expected_sha="b"*40,
                        expected_profile="mobile",expected_area="Planejar")
        for field in ("sha","profile","area"):
            self.assertIn("Unexpected manifest "+field,errors)

    def test_no_credentials_in_app_env(self):
        with patch.dict("os.environ",{"GITHUB_TOKEN":"secret","GOOGLE_APPLICATION_CREDENTIALS":"private"}):
            env=app_environment(Path("/tmp/qa-home"),Path("/repo"),Path("/out"))
        self.assertNotIn("GITHUB_TOKEN",env)
        self.assertNotIn("GOOGLE_APPLICATION_CREDENTIALS",env)
        self.assertEqual(env["HOME"],"/tmp/qa-home")

    def test_fail_closed_network(self):
        with patch("sys.platform","linux"),patch("socket.if_nameindex",return_value=[(1,"lo"),(2,"eth0")]):
            with self.assertRaises(RuntimeError): require_isolation(Path("/repo"))

    def test_empty_manifest_rejected(self):
        self.assertTrue(validate(Path("."),{"sha":"a"*40,"profile":"desktop","area":"all","expected":[],"cases":[]}))

    def test_journey_observer_read_only_and_synthetic(self):
        from copy import deepcopy
        from tools.visual_qa.global_qa.fixtures import build_fixture
        from tools.visual_qa.global_qa.journey_observer import checkpoint
        plan,wishes=build_fixture("filled")
        state={"advisor_plan":plan,"ux502_interests":wishes}
        original=deepcopy(state)
        before=checkpoint(state,1)
        self.assertEqual(state,original)
        changed=deepcopy(state)
        changed["advisor_plan"].update(base_city="strasbourg",revision=plan["revision"]+1)
        after=checkpoint(changed,2)
        self.assertNotEqual(before["plan_hash"],after["plan_hash"])
        self.assertEqual(before["non_base_hash"],after["non_base_hash"])
        changed["advisor_plan"]["plan_id"]="trip-private"
        with self.assertRaises(RuntimeError): checkpoint(changed,3)


    def test_journey_observer_snapshots_before_native_stop(self):
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        import json
        from tools.visual_qa.global_qa.fixtures import build_fixture
        from tools.visual_qa.global_qa.journey_observer import observe_script
        plan,wishes=build_fixture("filled")
        state={"advisor_plan":plan,"ux502_interests":wishes}
        class NativeStop(BaseException):
            pass
        def stop():
            raise NativeStop()
        streamlit=SimpleNamespace(stop=stop)
        def run():
            state["ux114_review_base"]="strasbourg"
            state["ux34_review"]={"pending":True}
            streamlit.stop()
        with TemporaryDirectory() as output:
            with self.assertRaises(NativeStop):
                observe_script(run,state,output,streamlit)
            snapshot=json.loads((Path(output)/"checkpoint.json").read_text())
            self.assertEqual(snapshot["sequence"],1)
            self.assertEqual(snapshot["review_base"],"strasbourg")
            self.assertTrue(snapshot["review_pending"])
            self.assertEqual(snapshot["base_city"],"mulhouse")
            self.assertIs(streamlit.stop,stop)
            observe_script(lambda:None,state,output,streamlit)
            self.assertEqual(json.loads((Path(output)/"checkpoint.json").read_text())["sequence"],2)

    def test_readability_report_requires_real_browser_controls(self):
        manifest={"sha":"a"*40,"profile":"desktop","area":"Planejar",
                  "readability_contract":1,"expected":[],"cases":[]}
        message="Missing or failed QA-B1 browser controls"
        self.assertIn(message,validate(Path("."),manifest))
        manifest["readability_self_test"]={
            "negative":{"issues":[{"kind":kind} for kind in
                ("split-number","clipped-text","split-word","main-overflow")]},
            "positive":{"measured":3,"issues":[]}}
        self.assertNotIn(message,validate(Path("."),manifest))
        manifest["readability_self_test"]["positive"]["issues"]=[{"kind":"split-word"}]
        self.assertIn(message,validate(Path("."),manifest))
        manifest["readability_self_test"]["positive"]["issues"]=[]
        manifest["readability_self_test"]["negative"]["issues"].pop()
        self.assertIn(message,validate(Path("."),manifest))

    def test_readability_report_requires_scenario_measurement(self):
        manifest={"sha":"a"*40,"profile":"mobile","area":"Planejar",
                  "readability_contract":1,"expected":[],"cases":[{"id":"overview"}]}
        message="overview: missing QA-B1 readability evidence"
        self.assertIn(message,validate(Path("."),manifest))
        manifest["cases"][0]["diagnostics"]={"readability":{"measured":0,"issues":[]}}
        self.assertIn(message,validate(Path("."),manifest))
        manifest["cases"][0]["diagnostics"]["readability"]["measured"]=1
        self.assertNotIn(message,validate(Path("."),manifest))
