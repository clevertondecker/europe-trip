"""Supplement only missing corridor edges, not the initial DATA63 full scan."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import io,json,zipfile
from pathlib import Path
from tools import data63_priority_scan as initial
from tools import data56_directed_scan as common
from tools.data37_gtfs_candidates import collect, rows, download_feed, check_archive, norm
from tools.data37_crossfeed_candidates import calendar_metadata, stable_final_url, offset_seconds

# Corridor edges missing in the initial extracts; both directions sampled.
LINKS={
    ("kehl","offenburg"),("strasbourg","offenburg"),
    ("basel","offenburg"),("basel_bad_bf","offenburg"),
    ("basel","baden_baden"),("basel_bad_bf","baden_baden"),
    ("basel","karlsruhe"),("basel_bad_bf","karlsruhe"),
    ("basel","freiburg"),("basel_bad_bf","freiburg"),
    ("freiburg","offenburg"),("freiburg","baden_baden"),("freiburg","karlsruhe"),
    ("saint_louis","basel_bad_bf"),("mulhouse","basel"),("selestat","basel"),
    ("saverne","basel"),("mulhouse","basel_bad_bf"),
}
SCOPE=LINKS|{(b,a) for a,b in LINKS}

def run(feed):
    url,source,expected=initial.FEEDS[feed]
    raw,final=download_feed(feed,source=(url,source))
    digest=sha256(raw).hexdigest()
    if digest!=expected or not (common.verified_redirect(feed,final) if feed in common.SOURCES else stable_final_url(final)==url):
        raise ValueError("Unreviewed archive")
    common.ALIASES={**initial.ALIASES,**initial.EXTRA,
                    "freiburg":["Freiburg (Breisgau) Hbf","Freiburg(Breisgau) Hbf","Freiburg, Hauptbahnhof","Freiburg Hauptbahnhof"]}
    day=initial.DAY
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        check_archive(z,feed)
        cal=calendar_metadata(z,day)
        if not cal["date_covered"] or not cal["active_services"]:raise ValueError("Calendar not covered")
        stops={r["stop_id"]:r for r in rows(z,"stops.txt")}
        mapping={sid:ident for sid,ident in common.endpoint_inventory(feed,stops).items()
                 if initial.endpoint_filter(ident,stops[sid])
                 and (ident!="basel" or norm(stops[sid]["stop_name"]) in {"baselsbb","balesbb","balecff"})}
        identities=set(mapping.values())
        scope={(a,b) for a,b in SCOPE if {a,b}<=identities}
        samples={}
        def observe(a,b,leg):
            if (a,b) not in scope:raise ValueError("Out-of-scope edge")
            key=(a,b,leg["trip_id"],leg["origin_stop_id"],leg["destination_stop_id"],leg["origin_stop_sequence"],leg["destination_stop_sequence"])
            samples[key]={"base_id":a,"destination_id":b,"legs":[leg]}
        if scope:
            collect(z,day,scope,max_transfers=0,rail_only=True,include_metadata=True,endpoint_aliases={},
                    station_matches=mapping,endpoint_filter=initial.endpoint_filter,transfer_links={},
                    departure_window=(6*3600,22*3600),direct_observer=observe)
        segments=[samples[k] for k in sorted(samples)]
        for c in segments:
            l=c["legs"][0]
            if (mapping.get(l["origin_stop_id"]),mapping.get(l["destination_stop_id"]))!=(c["base_id"],c["destination_id"]):
                raise ValueError("Endpoint mismatch")
        retained=common.retain(z,segments,stops,day)
        offset=offset_seconds(z,day)
    return dict(schema_version=1,feed=feed,service_date=day.isoformat(),source_url=source,archive_url=url,
                final_url=stable_final_url(final),sha256=digest,retrieved_at=datetime.now(timezone.utc).isoformat(),
                calendar=cal,utc_offset_seconds=offset,mapped_scope=sorted(scope),segments=segments,source_rows=retained,
                promotion_count=0,valid_for_2027=False,limitations=["Missing corridor edges only; candidate segments, not validated journeys."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=initial.FEEDS,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    d=run(a.feed)
    a.output.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA63_SUPPLEMENT",a.feed,len(d["segments"]),len(d["mapped_scope"]))

if __name__=="__main__":main()
