import json
import unittest
from tools.base04a_corridor_scan import SCOPE, edge_plan, station_inventory


class Base04ACorridorTest(unittest.TestCase):
    def test_scope_and_direction(self):
        scope=json.loads(SCOPE.read_text(encoding="utf-8"))
        edges=edge_plan(scope)
        self.assertEqual(edges,{(b,a) for a,b in edges})
        self.assertTrue(all(a!=b for a,b in edges))
        for b in scope["base_ids"]:
            self.assertIn((b,"strasbourg"),edges)
            self.assertIn(("selestat",b),edges)
        self.assertIn(("basel","kandersteg"),edges)
        self.assertNotIn(("basel","oeschinen"),edges)

    def test_split_terminals_and_homonym(self):
        def stop(s,name):
            return {"stop_id":s,"stop_name":name,"location_type":"0"}
        stops={s:stop(s,n) for s,n in (("a","Paris Est"),("b","Paris Nord"),
            ("c","Basel Bad Bf"),("d","Basel SBB"),("e","Kandersteg"),
            ("x","Barr"),("y","Interlaken Ost"),("z","Interlaken West"))}
        mapping=station_inventory("sncf",stops)
        self.assertEqual(mapping,{"a":"paris_est","b":"paris_nord",
            "c":"basel_bad_bf","d":"basel","e":"kandersteg",
            "y":"interlaken_ost","z":"interlaken"})


if __name__=="__main__":
    unittest.main()
