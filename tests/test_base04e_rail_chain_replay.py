import unittest
from tools.base04e_rail_chain_replay import uic, connection

def leg(origin, dest, start, end, num, uid_a, uid_b, path):
    a = {"stop_id": uid_a, "stop_name": origin, "parent_station": "P"+uid_a}
    b = {"stop_id": uid_b, "stop_name": dest, "parent_station": "P"+uid_b}
    detail = {"trip": num, "a": a, "b": b, "path": path}
    return {"key": (origin, dest, uid_a, uid_b, num, start, end), "s": detail, "f": detail}

class Base04ERailReplayTests(unittest.TestCase):
    def test_station_mode(self):
        self.assertEqual(uic("StopPoint:OCETGV INOUI-87212027"), "87212027")
        self.assertIsNone(uic("StopPoint:OCECar TER-87212027"))

    def test_transfer_guards(self):
        a = leg("base","hub",21600,22800,"1","A","H",["base","hub"])
        b = leg("hub","dest",24000,27000,"2","H","B",["hub","dest"])
        self.assertTrue(connection(a,b,[]))
        self.assertFalse(connection(a,b,[{"from_stop_id":"H","to_stop_id":"H","transfer_type":"3"}]))
        short = leg("hub","dest",23999,27000,"2","H","B",["hub","dest"])
        self.assertFalse(connection(a,short,[]))
        loop = leg("hub","dest",24000,27000,"2","H","B",["hub","base","dest"])
        self.assertFalse(connection(a,loop,[]))
