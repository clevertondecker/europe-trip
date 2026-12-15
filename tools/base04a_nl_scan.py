"""BASE04A: bounded Dutch rail supplement, one dated OVapi archive.

Public CC0 source: https://openov.nl/ (Dienstregelingen / GTFS).
Provider usage policy: https://gtfs.ovapi.nl/README.
One identified request; no polling, no automatic retries, no registration.
"""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import urllib.request
import zipfile

from tools.base04a_gtfs_pilot import DAYS
from tools.data37_gtfs_candidates import rows, norm, minutes, active_services, allowed, near_stop
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url, offset_seconds

URL="https://gtfs.ovapi.nl/nl/NL-20261214.gtfs.zip"
SOURCE="https://gtfs.ovapi.nl/nl/"
POLICY="https://gtfs.ovapi.nl/README"
LICENSE="https://openov.nl/"
LIMIT=280*1024*1024
EXPANDED_LIMIT=3_500_000_000
EXPECTED_SHA="54ed578184b18129dfcd7a202a1914a3164931fc595f090cd3fc23fb4983498a"
# Station locations checked against the international corridor inventories.
STATIONS={
    "rotterdam":(("Rotterdam Centraal","Rotterdam CS"),51.9248,4.468769),
    "amsterdam":(("Amsterdam Centraal","Amsterdam CS"),52.378,4.900),
    "brussels_midi":(("Bruxelles Midi","Brussel Zuid","Bruxelles-Midi","Brussel-Zuid"),50.835377,4.335694),
    "cologne":(("Köln Hbf","Köln Hauptbahnhof"),50.943226,6.958314),
    "paris_nord":(("Paris Nord","Paris Gare du Nord"),48.880136,2.354851),
}
def rail(kind):
    return kind=="2" or (kind.isdigit() and 100<=int(kind)<=117)


def download(path):
    req=urllib.request.Request(URL,headers={
        "User-Agent":"EuropeTripResearch/1.0 (+https://github.com/clevertondecker/europe-trip)",
        "Accept-Encoding":"gzip",
    })
    digest=hashlib.sha256()
    total=0
    with urllib.request.urlopen(req,timeout=120) as response:
        if stable_final_url(response.geturl())!=URL:
            raise ValueError("Unexpected Dutch archive redirect")
        stream=gzip.GzipFile(fileobj=response) if response.headers.get("Content-Encoding")=="gzip" else response
        with path.open("wb") as out:
            while True:
                block=stream.read(1024*1024)
                if not block:
                    break
                total+=len(block)
                if total>LIMIT:
                    raise ValueError("Dutch download limit exceeded")
                digest.update(block)
                out.write(block)
    return digest.hexdigest()


def inventory(stops):
    found={}
    for sid,s in stops.items():
        if s.get("location_type") not in ("","0",None):
            continue
        label=norm(s["stop_name"])
        for ident,(labels,lat,lon) in STATIONS.items():
            if label in {norm(n) for n in labels} and near_stop(s,lat,lon,0.01):
                found[sid]=ident
    return found


def scan(path,sha):
    if sha!=EXPECTED_SHA:
        raise ValueError("Dated archive hash mismatch")
    with zipfile.ZipFile(path) as z:
        if sum(f.file_size for f in z.infolist())>EXPANDED_LIMIT:
            raise ValueError("Expanded Dutch archive limit exceeded")
        stops={r["stop_id"]:r for r in rows(z,"stops.txt")}
        mapping=inventory(stops)
        routes={r["route_id"]:r for r in rows(z,"routes.txt") if rail(r["route_type"])}
        services={d:active_services(z,d) for d in DAYS}
        union=set().union(*services.values())
        trips={r["trip_id"]:r for r in rows(z,"trips.txt") if r["route_id"] in routes and r["service_id"] in union}
        for r in rows(z,"frequencies.txt"):
            trips.pop(r["trip_id"],None)
        times=defaultdict(list)
        # Only retained exact endpoint stop rows; avoid materializing national
        # road/transit stop times. The provider archive digest is preserved.
        for r in rows(z,"stop_times.txt"):
            if r["trip_id"] in trips and r["stop_id"] in mapping:
                times[r["trip_id"]].append(r)
        samples=[]
        pairs={(a,b) for a in STATIONS for b in STATIONS if a!=b and {"rotterdam","amsterdam"}.intersection((a,b))}
        parent_ids={stops[s].get("parent_station") for s in mapping}-{None,""}
        retained_ids=set(mapping)|parent_ids
        agencies=list(rows(z,"agency.txt"))
        transfers=[r for r in rows(z,"transfers.txt") if r.get("from_stop_id") in retained_ids and r.get("to_stop_id") in retained_ids]
        pathways=[r for r in rows(z,"pathways.txt") if r.get("from_stop_id") in retained_ids and r.get("to_stop_id") in retained_ids]
        for day in DAYS:
            found=[]
            for tid,rr in times.items():
                t=trips[tid]
                if t["service_id"] not in services[day]:
                    continue
                rr.sort(key=lambda r:int(r["stop_sequence"]))
                if len({r["stop_sequence"] for r in rr})!=len(rr):
                    continue
                for i,o in enumerate(rr):
                    if not allowed(o,"pickup_type"):
                        continue
                    for d in rr[i+1:]:
                        a,b=mapping[o["stop_id"]],mapping[d["stop_id"]]
                        if (a,b) not in pairs or not allowed(d,"drop_off_type"):
                            continue
                        try:
                            dep,arr=minutes(o["departure_time"]),minutes(d["arrival_time"])
                        except (ValueError,TypeError):
                            continue
                        if not 5*3600<=dep<23*3600 or not dep<arr<172800:
                            continue
                        route=routes[t["route_id"]]
                        leg={"trip_id":tid,"route_id":t["route_id"],"route_type":route["route_type"],
                            "origin_stop_id":o["stop_id"],"origin_stop":stops[o["stop_id"]]["stop_name"],
                            "destination_stop_id":d["stop_id"],"destination_stop":stops[d["stop_id"]]["stop_name"],
                            "departure_seconds":dep,"arrival_seconds":arr,"service_id":t["service_id"],
                            "origin_stop_sequence":int(o["stop_sequence"]),"destination_stop_sequence":int(d["stop_sequence"]),
                            "trip_short_name":t.get("trip_short_name"),"route_short_name":route.get("route_short_name"),
                            "reviewed_hub_path":list(dict.fromkeys(mapping[r["stop_id"]] for r in rr[i:rr.index(d)+1]))}
                        found.append({"base_id":a,"destination_id":b,"legs":[leg]})
            selected={s["legs"][0]["trip_id"] for s in found}
            svc={trips[t]["service_id"] for t in selected}
            rid={trips[t]["route_id"] for t in selected}
            samples.append({"service_date":day.isoformat(),"calendar":calendar_metadata(z,day),
                "utc_offset_seconds":offset_seconds(z,day),"segments":found,"source_rows":{"agencies":agencies,"transfers":transfers,"pathways":pathways,"frequencies":[],"trips":[trips[t] for t in sorted(selected)],
                    "routes":[routes[r] for r in sorted(rid)],"stop_times":[r for t in sorted(selected) for r in times[t]],
                    "calendar":[r for r in rows(z,"calendar.txt") if r["service_id"] in svc],
                    "calendar_dates":[r for r in rows(z,"calendar_dates.txt") if r["service_id"] in svc and r["date"]==day.strftime("%Y%m%d")],
                    "stops":[stops[s] for s in sorted(retained_ids & stops.keys())]}})
        return {"schema_version":1,"feed":"ovapi_nl","source_url":SOURCE,"download_url":URL,
                "license_url":LICENSE,"policy_url":POLICY,"sha256":sha,"days":samples,
                "planned_edges":sorted(pairs),
                "mapped_edges":sorted(p for p in pairs if set(p)<=set(mapping.values())),
                "endpoint_inventory":[{"identity":i,**stops[s]} for s,i in sorted(mapping.items())],
                "promotion_count":0,"return_verified":False,"valid_for_2027":False,
                "limitations":["Dated direct endpoint sample only, no full-trip clock or interchange admission.",
                               "Exact station labels and coordinates are candidate identities."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"nl.zip"
        result=scan(path,download(path))
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04A_NL",json.dumps({"sha256":result["sha256"],"mapped":len(result["mapped_edges"]),
        "days":[{"date":d["service_date"],"segments":len(d["segments"]),
                  "edges":sorted({(s["base_id"],s["destination_id"]) for s in d["segments"]})}
                for d in result["days"]]}),flush=True)


if __name__=="__main__":
    main()
