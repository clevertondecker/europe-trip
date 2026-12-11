"""DATA60 complementary direct corridor inventory; documentary candidates only."""
import argparse
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
import zipfile
from tools.data37_gtfs_candidates import collect, rows, download_feed, check_archive, norm, near_stop
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data56_directed_scan import DAY, FEEDS, retain
from tools.data50b1_post_change_scan import SOURCES, verified_redirect
POINTS={
 "freiburg":(47.996544,7.840532),"basel":(47.547413,7.589563),
 "lorrach":(47.6138,7.665303),"stuttgart":(48.78389,9.18167),
 "karlsruhe":(48.993515,8.402181),"mullheim":(47.809742,7.599332),
 "mulhouse":(47.742691,7.343160),"saint_louis":(47.590609,7.555988),
 "strasbourg":(48.585110,7.733882),"selestat":(48.259824,7.443157),
 "saverne":(48.744483,7.362055)}
ALIASES={
 "freiburg":["Freiburg(Breisgau) Hbf","Freiburg (Breisgau) Hbf","Freiburg Hauptbahnhof","Freiburg, Hauptbahnhof","Freiburg Hbf"],
 "basel":["Basel SBB","Bâle SBB"],"lorrach":["Lörrach Hbf","Lörrach Hauptbahnhof","Lörrach"],
 "stuttgart":["Stuttgart Hbf","Stuttgart Hauptbahnhof","Hauptbahnhof"],
 "karlsruhe":["Karlsruhe Hbf","Karlsruhe Hauptbahnhof"],
 "mullheim":["Müllheim im Markgräflerland","Müllheim im Markgräflerland Bf","Muellheim (Baden)","Müllheim (Baden)"],
 "mulhouse":["Mulhouse","Mulhouse Ville"],"saint_louis":["Saint-Louis","Saint-Louis (Haut-Rhin)"],
 "strasbourg":["Strasbourg"],"selestat":["Sélestat"],"saverne":["Saverne"]}
PAIRS={("freiburg","basel"),("freiburg","mullheim"),("stuttgart","basel"),("stuttgart","karlsruhe"),
 ("karlsruhe","basel"),("basel","lorrach"),("basel","saint_louis"),("basel","strasbourg"),("basel","selestat"),
 ("mullheim","mulhouse"),("mulhouse","saint_louis"),("mulhouse","strasbourg"),("strasbourg","saverne")}
def scan(z):
    stops={s["stop_id"]:s for s in rows(z,"stops.txt")}
    lookup={norm(n):k for k,labels in ALIASES.items() for n in labels}
    mapping={sid:k for sid,s in stops.items() if s.get("location_type") in (None,"","0")
             and (k:=lookup.get(norm(s["stop_name"]))) and near_stop(s,*POINTS[k],0.006)}
    found=[]
    def observe(a,b,leg):
        if leg["arrival_seconds"] < 86400:
            found.append(dict(base_id=a,destination_id=b,legs=[leg],
                 duration_seconds=leg["arrival_seconds"]-leg["departure_seconds"]))
    _,stats=collect(z,DAY,PAIRS,max_transfers=0,rail_only=True,direct_observer=observe,
         station_matches=mapping,endpoint_aliases={},include_metadata=True,
         transfer_links={},departure_window=(15*3600,23*3600))
    found.sort(key=lambda c:(c["base_id"],c["destination_id"],c["legs"][0]["departure_seconds"],c["legs"][0]["trip_id"]))
    return {"candidates":found,"scope":sorted(PAIRS),"diagnostics":stats,
            "source_rows":retain(z,found,stops,DAY)}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=("sncf","swiss","germany_regional","germany_long"),required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    url,source,expected=FEEDS[a.feed]
    raw,final=download_feed(a.feed,source=(url,source))
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=expected or (not verified_redirect(a.feed,final) if a.feed in SOURCES else stable_final_url(final)!=url):
        raise ValueError("Unreviewed archive identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,a.feed)
        cal=calendar_metadata(z,DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Date not covered")
        result=scan(z)
    payload={**result,"feed":a.feed,"source_url":source,"archive_url":url,"sha256":digest,
             "service_date":DAY.isoformat(),"retrieved_at":datetime.now(timezone.utc).isoformat(),
             "calendar":cal,"promotion_count":0,"valid_for_2027":False}
    a.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA60_CORRIDORS",a.feed,len(result["candidates"]))
if __name__=="__main__":
    main()
