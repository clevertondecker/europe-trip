import unittest
from pathlib import Path
from unittest.mock import patch
from tools.visual_qa.global_qa.scenarios import SCENARIOS, inventory, select_scenarios, PRIORITY_SCENARIOS
from tools.visual_qa.global_qa.isolation import app_environment, require_isolation
from tools.visual_qa.global_qa.report import validate
from ux64_navigation_model import PUBLIC_TASKS

class GlobalQAContractTest(unittest.TestCase):
    def test_public_inventory(self):
        self.assertEqual(len(inventory(PUBLIC_TASKS)),11)
        self.assertEqual({s.subtab for s in SCENARIOS if s.subtab},{"Resumo","Logística","Custos","Rotina"})
        self.assertEqual({s.fixture for s in SCENARIOS},{"filled","empty","partial"})
        with self.assertRaises(ValueError):
            inventory({"Explorar":("New",)})

    def test_priority_profiles(self):
        desktop=select_scenarios("desktop","all")
        self.assertEqual(desktop,list(SCENARIOS))
        for profile,count in (("mobile",23),("ultrawide",14)):
            subset=select_scenarios(profile,"all",priority_only=True)
            self.assertEqual(len(subset),count)
            self.assertEqual({s.id for s in subset},PRIORITY_SCENARIOS[profile])
            self.assertEqual({s.area for s in subset},set(PUBLIC_TASKS))
            self.assertEqual(select_scenarios(profile,"all"),desktop)
        mobile=select_scenarios("mobile","all",priority_only=True)
        self.assertEqual({(s.area,s.task) for s in mobile},set(inventory(PUBLIC_TASKS)))
        with self.assertRaises(ValueError):
            select_scenarios("desktop","all",priority_only=True)
        with self.assertRaises(ValueError):
            select_scenarios("mobile","all",["unknown"],priority_only=True)

    def test_fixtures_use_canonical_models(self):
        from tools.visual_qa.global_qa.fixtures import build_fixture
        from itinerary_flow_model import ITALY_STAGE, FRANCE_STAGE
        for name in ("filled","partial"):
            plan,wishes=build_fixture(name)
            self.assertEqual({v["stage"] for v in plan["flexible_visits"]},{ITALY_STAGE,FRANCE_STAGE})
            self.assertEqual(len(plan["flexible_visits"]),4)
            self.assertTrue(plan["packages"])
            self.assertTrue(wishes["items"])
        plan,wishes=build_fixture("empty")
        self.assertFalse(plan["flexible_visits"])
        self.assertFalse(wishes["items"])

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
