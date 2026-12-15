import json
import unittest

from tools.base04a_scope import CANDIDATES, INITIAL_SOURCES, build_scope, report


class Base04AScopeTest(unittest.TestCase):
    def setUp(self):
        self.scope = build_scope([{"id": "paris"}, {"id": "strasbourg"}],
                                 [{"id": "colmar"}], catalog_revision="test")

    def test_all_pairs_directional_and_unknown(self):
        result = report(self.scope)
        self.assertEqual(result["relation_count"], 20)
        self.assertEqual(result["status_counts"], {"not_researched": 20})
        self.assertEqual(result["qualified_count"], 0)
        self.assertTrue(all(not r["return_verified"] and not r["valid_for_2027"]
                            for r in result["rows"]))

    def test_observation_does_not_imply_reverse(self):
        observation = {"base_id": "barr", "destination_id": "paris",
                       "direction": "outbound", "kind": "documentary_source_lead",
                       "source_url": "https://example.org"}
        result = report(self.scope, [observation])
        self.assertEqual(result["status_counts"], {"not_researched": 19, "preliminary": 1})
        self.assertEqual(result["qualified_count"], 0)
        with self.assertRaises(ValueError):
            report(self.scope, [observation, observation])

    def test_scope_requires_paris_and_isolation(self):
        with self.assertRaises(ValueError):
            build_scope([{"id": "strasbourg"}], [], catalog_revision="test")
        with self.assertRaises(ValueError):
            build_scope([{"id": "paris"}], [{"id": "barr"}], catalog_revision="test")
        with self.assertRaises(ValueError):
            build_scope([{"id": "paris"}, {"id": "luxembourg"},
                         {"id": "luxemburgo"}], [], catalog_revision="test")

    def test_local_not_zero_or_verified(self):
        scope = build_scope([{"id": "paris"}, {"id": "barr"}], [],
                            catalog_revision="test")
        local = [r for r in report(scope)["rows"] if r["status"] == "local"]
        self.assertEqual(len(local), 2)
        self.assertTrue(all("duration_min" not in r and not r["return_verified"] for r in local))

    def test_live_scope_and_initial_sources(self):
        from base_research_expanded_model import load_research
        from trip01_supplemental_discovery import build_exploration_discovery
        scope = build_scope(build_exploration_discovery()["destinations"],
                            load_research(include_candidates=True)["cities"],
                            catalog_revision="ci")
        frozen = json.loads(INITIAL_SOURCES.with_name("base04a_scope_2026_12.json").read_text(encoding="utf-8"))
        for key in ("base_ids", "existing_base_ids", "destination_ids", "directions"):
            self.assertEqual(scope[key], frozen[key], key)
        self.assertEqual(frozen["relation_count"], 10 * len(scope["destination_ids"]))
        sources = json.loads(INITIAL_SOURCES.read_text(encoding="utf-8"))
        obs = sources["observations"]
        self.assertEqual({r["base_id"] for r in obs}, set(CANDIDATES))
        self.assertEqual(CANDIDATES["chatenois"]["access"], "bus")
        self.assertTrue(all(r["kind"] == "documentary_source_lead" for r in obs))
        result = report(scope, [r for r in obs if r["destination_id"] in scope["destination_ids"]])
        self.assertEqual(result["relation_count"], 10 * len(scope["destination_ids"]))
        self.assertEqual(result["qualified_count"], 0)
        self.assertIn("paris", scope["destination_ids"])
        print("BASE04A live scope:", len(scope["existing_base_ids"]), "existing bases;",
              len(scope["destination_ids"]), "destinations;", result["relation_count"],
              "directional relations;", result["status_counts"])


if __name__ == "__main__":
    unittest.main()
