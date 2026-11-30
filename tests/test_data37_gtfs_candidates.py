import datetime as dt
import io
import unittest
import zipfile
from tools.data37_gtfs_candidates import collect

def feed(calendar_dates="service_id,date,exception_type\n"):
    files={
        "calendar.txt":"service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\ns,0,0,0,0,0,1,0,20261201,20261231\n",
        "calendar_dates.txt":calendar_dates,
        "stops.txt":"stop_id,stop_name\na,Annecy\nx,Transfer\nb,Colmar\nc,Belfort-Montbéliard TGV\nd,Belfort-Ville\n",
        "routes.txt":"route_id,route_type\nr,2\n",
        "trips.txt":"route_id,service_id,trip_id\nr,s,t1\nr,s,t2\nr,s,t3\n",
        "stop_times.txt":"trip_id,arrival_time,departure_time,stop_id,stop_sequence,pickup_type,drop_off_type\nt1,08:00:00,08:00:00,a,1,0,0\nt1,09:00:00,09:00:00,x,2,0,0\nt2,09:25:00,09:25:00,x,1,0,0\nt2,10:00:00,10:00:00,b,2,0,0\nt3,08:00:00,08:00:00,a,1,0,0\nt3,08:30:00,08:30:00,c,2,0,0\n",
    }
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for k,v in files.items(): z.writestr(k,v)
    return zipfile.ZipFile(buf)

class Data37Test(unittest.TestCase):
    def test_connection_includes_wait_and_rejects_peripheral_station(self):
        rows,stats=collect(feed(),dt.date(2026,12,5),{("annecy","colmar"),("annecy","belfort")})
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["duration_seconds"],7200)
        self.assertEqual(rows[0]["transfers"],1)
        self.assertEqual(rows[0]["status"],"candidate_only")
        self.assertFalse(rows[0]["valid_for_2027"])
    def test_removed_service_not_used(self):
        rows,_=collect(feed("service_id,date,exception_type\ns,20261205,2\n"),dt.date(2026,12,5),{("annecy","colmar")})
        self.assertEqual(rows,[])

    def test_two_transfers_and_explicit_forbidden_connection(self):
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["stops.txt"]+="y,Second Transfer\n"
        data["trips.txt"]+="r,s,t4\n"
        data["stop_times.txt"]=data["stop_times.txt"].replace(
            "t2,10:00:00,10:00:00,b,2,0,0","t2,10:00:00,10:00:00,y,2,0,0")
        data["stop_times.txt"]+="t4,10:25:00,10:25:00,y,1,0,0\nt4,11:00:00,11:00:00,b,2,0,0\n"
        def make():
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                for k,v in data.items():
                    z.writestr(k,v)
            return zipfile.ZipFile(buf)
        scope={("annecy","colmar")}
        with make() as z:
            rows,_=collect(z,dt.date(2026,12,5),scope,max_transfers=1)
        self.assertEqual(rows,[])
        with make() as z:
            rows,_=collect(z,dt.date(2026,12,5),scope,max_transfers=2)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["duration_seconds"],10800)
        self.assertEqual(rows[0]["transfers"],2)
        data["transfers.txt"]="from_stop_id,to_stop_id,transfer_type,min_transfer_time\ny,y,3,\n"
        with make() as z:
            rows,_=collect(z,dt.date(2026,12,5),scope,max_transfers=2)
        self.assertEqual(rows,[])
        data["transfers.txt"]="from_stop_id,to_stop_id,transfer_type,min_transfer_time\ny,y,2,1800\n"
        with make() as z:
            rows,_=collect(z,dt.date(2026,12,5),scope,max_transfers=2)
        self.assertEqual(rows,[])

    def test_rail_only_excludes_bus_routes(self):
        original=feed()
        data={name:original.read(name).decode() for name in original.namelist()}
        original.close()
        data["routes.txt"]="route_id,route_type\nr,3\n"
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for k,v in data.items():
                z.writestr(k,v)
        with zipfile.ZipFile(buf) as z:
            rows,_=collect(z,dt.date(2026,12,5),{("annecy","colmar")},rail_only=True)
        self.assertEqual(rows,[])
