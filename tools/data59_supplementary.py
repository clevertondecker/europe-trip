"""DATA59 complementary rail-only search; scoped to five unfinished returns.
Candidate only, original pinned SNCF archive, no Transitous calls.
"""
import argparse
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
import zipfile
from tools.data37_gtfs_candidates import collect, rows, download_feed, check_archive
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url
from tools.data56_directed_scan import DAY, FEEDS, retain
from tools.data50b1_post_change_scan import verified_redirect

UIC={"87487603":"saumur","87342014":"arras","87171009":"reims",
     "87478164":"dinan","87478107":"saint_malo"}
PAIRS={(a,b) for a in ("dinan","saint_malo") for b in ("reims","arras")} | {("saumur","arras")}
# Exact same-stop transfers only; no cross-station Paris shortcuts.
def scan(z):
    stops={s["stop_id"]:s for s in rows(z,"stops.txt")}
    mapping={sid:UIC[sid[-8:]] for sid,s in stops.items()
             if sid.startswith("StopPoint:OCE") and sid[-8:] in UIC
             and s.get("location_type") in (None,"","0")}
    found,stats=collect(z,DAY,PAIRS,max_transfers=2,rail_only=True,station_matches=mapping,
                       endpoint_aliases={},include_metadata=True,transfer_links={},
                       departure_window=(15*3600,21*3600))
    found=[c for c in found if c["legs"][-1]["arrival_seconds"]<86400]
    return {"scope":sorted(PAIRS),"candidates":found,"diagnostics":stats,
            "source_rows":retain(z,found,stops,DAY)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    url,source,expected=FEEDS["sncf"]
    raw,final=download_feed("sncf",source=(url,source))
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=expected or not verified_redirect("sncf",final):
        raise ValueError("Unreviewed archive identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,"sncf")
        cal=calendar_metadata(z,DAY)
        if not cal["date_covered"] or not cal["active_services"]:
            raise ValueError("Date not covered")
        result=scan(z)
    payload={**result,"feed":"sncf","source_url":source,"archive_url":url,
             "final_url":stable_final_url(final),"sha256":digest,"service_date":DAY.isoformat(),
             "calendar":cal,"retrieved_at":datetime.now(timezone.utc).isoformat(),
             "promotion_count":0,"valid_for_2027":False}
    a.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA59_FOCUS",json.dumps(result["candidates"],ensure_ascii=False))
if __name__=="__main__":
    main()
