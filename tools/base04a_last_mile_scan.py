"""BASE04A targeted last-mile evidence for two Alsatian villages.

Exact Fluo stop IDs observed in full round diagnostics; no fuzzy city labels,
no homonymous Réguisheim, no school-only stop assumed available.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

from tools.base04a_gtfs_pilot import SOURCES,DAYS
from tools.base04a_corridor_scan import station_inventory
from tools.data37_gtfs_candidates import (
    check_archive,collect,download_feed,near_stop,rows,validate_batch_source,
)
from tools.data37_crossfeed_candidates import calendar_metadata,stable_final_url
from tools import data56_directed_scan as common

STOPS = {
    "CG68:166": ("eguisheim","EGUISHEIM - Place De Gaulle","ST:13477",48.043433,7.304253),
    "CG68:167": ("eguisheim","EGUISHEIM - Poste","ST:193266",48.041331,7.311296),
    "CG68:168": ("eguisheim","EGUISHEIM - Poste","ST:193266",48.041355,7.31138),
    "CG68:341": ("kaysersberg","KAYSERSBERG VIGNOBLE - Porte Basse","ST:13333",48.137743,7.266231),
    "CG68:342": ("kaysersberg","KAYSERSBERG VIGNOBLE - Porte Haute","ST:13334",48.141357,7.258466),
    "CG68:343": ("kaysersberg","KAYSERSBERG VIGNOBLE - Rocade Verte","ST:141430",48.137115,7.262094),
}
HUBS = {"colmar","selestat","mulhouse","strasbourg","riquewihr"}
TARGETS = {"eguisheim","kaysersberg"}


def exact_stops(stops):
    result={}
    for sid,(ident,label,parent,lat,lon) in STOPS.items():
        s=stops.get(sid)
        if (s and s.get("stop_name")==label and s.get("parent_station")==parent
            and s.get("location_type")=="0" and near_stop(s,lat,lon)):
            result[sid]=ident
    return result


def scan():
    feed="fluo_integrated"
    url,source=SOURCES[feed]
    raw,final=download_feed(feed,source=(url,source))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,feed)
        final=validate_batch_source(feed,final,z)
        stops={r["stop_id"]:r for r in rows(z,"stops.txt")}
        local=exact_stops(stops)
        mapping={s:i for s,i in station_inventory(feed,stops).items() if i in HUBS}
        mapping.update(local)
        pairs={(h,t) for h in HUBS for t in TARGETS}
        pairs|={(t,h) for h,t in pairs}
        mapped={p for p in pairs if set(p)<=set(mapping.values())}
        days=[]
        for day in DAYS:
            cal=calendar_metadata(z,day)
            direct={}
            def observe(a,b,leg):
                key=(a,b,leg["trip_id"],leg["origin_stop_id"],leg["destination_stop_id"],
                     leg["origin_stop_sequence"],leg["destination_stop_sequence"])
                direct[key]={"base_id":a,"destination_id":b,"legs":[leg]}
            if mapped and cal["date_covered"] and cal["active_services"]:
                collect(z,day,mapped,max_transfers=0,public_only=True,
                        direct_observer=observe,include_metadata=True,station_matches=mapping,
                        endpoint_aliases={},transfer_links={},departure_window=(5*3600,23*3600))
            samples=[direct[k] for k in sorted(direct)]
            days.append({"service_date":day.isoformat(),"calendar":cal,"segments":samples,
                         "source_rows":common.retain(z,samples,stops,day)})
        return {"schema_version":1,"feed":feed,"source_url":source,"download_url":url,
                "final_url":stable_final_url(final),"sha256":hashlib.sha256(raw).hexdigest(),
                "planned_edges":sorted(pairs),"mapped_edges":sorted(mapped),
                "endpoint_inventory":[{"identity":i,**stops[s]} for s,i in sorted(mapping.items())],
                "days":days,"promotion_count":0,"valid_for_2027":False,"return_verified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=scan()
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("BASE04A_LAST_MILE",json.dumps({"mapped":len(result["mapped_edges"]),
         "days":[{"date":d["service_date"],"segments":len(d["segments"]),
                   "edges":sorted({(s["base_id"],s["destination_id"]) for s in d["segments"]})}
                  for d in result["days"]]}),flush=True)


if __name__=="__main__":
    main()
