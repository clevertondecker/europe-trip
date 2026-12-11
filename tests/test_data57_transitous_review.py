import io
import json
import unittest
import zipfile
from tools.data57_transitous_review import MANIFEST, manifest_legs, scan_archive, key

class Data57Test(unittest.TestCase):
    def test_manifest(self):
        payload = json.loads(MANIFEST.read_text())
        self.assertEqual(len(payload["candidates"]), 20)
        self.assertEqual(sum(c["status"] == "data56_overlap" for c in payload["candidates"]), 3)
        self.assertFalse(any(k.startswith("arlon__esch:") for k, _ in manifest_legs(payload)))
        self.assertEqual(payload["promotion_count"], 0)

    def test_station_identity(self):
        self.assertEqual(key("Lörrach Hauptbahnhof"), key("Lörrach Hbf"))
        self.assertNotEqual(key("Basel SBB"), key("Basel Bad Bf"))
        self.assertNotEqual(key("Lörrach Stetten"), key("Lörrach Hbf"))

    def test_exact_active_trip_and_permissions(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            files = {
                "stops.txt": "stop_id,stop_name\nA,Reims\nB,Épernay\n",
                "routes.txt": "route_id,route_type,route_short_name\nr,2,839916\n",
                "trips.txt": "route_id,service_id,trip_id\nr,s,t\nr,s,bad\nr,off,inactive\n",
                "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\ns,0,0,0,0,0,0,1,20261213,20261231\noff,0,0,0,0,0,1,0,20261213,20261231\n",
                "stop_times.txt": "trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\n"
                    "t,09:19:00,09:19:00,A,1,0,0\nt,09:53:00,09:53:00,B,2,0,0\n"
                    "bad,09:19:00,09:19:00,A,1,1,0\nbad,09:53:00,09:53:00,B,2,0,0\n"
                    "inactive,09:19:00,09:19:00,A,1,0,0\ninactive,09:53:00,09:53:00,B,2,0,0\n",
            }
            for name, contents in files.items():
                z.writestr(name, contents)
        with zipfile.ZipFile(buf) as z:
            result = scan_archive(z, {"test": {"from": "Reims", "to": "Épernay",
                      "departure": "09:19", "arrival": "09:53", "service": "839916"}})
        self.assertEqual(len(result["matches"]["test"]), 1)
        self.assertEqual(result["matches"]["test"][0]["relation"], "published_number_and_clock")

if __name__ == "__main__":
    unittest.main()
