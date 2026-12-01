"""Temporary DATA40B advisory scan. Never modifies production evidence."""
import argparse, datetime as dt, hashlib, io, json, os, zipfile
from pathlib import Path
from tools.data37_gtfs_candidates import (
    BATCH_FEEDS, batch_aliases, batch_endpoint_allowed, reviewed_endpoint_matches,
    reviewed_transfer_links, station_inventory, collect, rows, download_feed, check_archive
)
from tools.data37_crossfeed_candidates import dated_feed_source, calendar_metadata, stable_final_url

parser=argparse.ArgumentParser()
parser.add_argument("--feed",required=True,choices=["swiss","fluo_integrated","germany_long","germany_regional"])
parser.add_argument("--day",required=True,type=dt.date.fromisoformat)
parser.add_argument("--output",required=True,type=Path)
args=parser.parse_args()
manifest=json.loads(Path("docs/audits/data40b_advisory_scope.json").read_text())
pairs={tuple(p) for p in manifest["scope"]}
assert len(pairs)==len(manifest["scope"])
aliases=batch_aliases()
aliases.update({"lucerne":["Luzern"],"lauterbrunnen":["Lauterbrunnen"],
    "wengen":["Wengen"],"lausanne":["Lausanne"],"stuttgart":["Stuttgart Hbf"],
    "cologne":["Köln Hbf"],"luxembourg":["Luxembourg, Gare Centrale","Luxembourg"]})
# Swiss scan is limited to named rail destinations; Kandersteg is not Oeschinensee.
if args.feed=="swiss":
    pairs={p for p in pairs if p[1] in {"lucerne","lauterbrunnen","wengen","lausanne","interlaken"}}
elif args.feed.startswith("germany"):
    pairs={p for p in pairs if p[1] not in {"vianden","haut_koenigsbourg","riquewihr"}}
source=dated_feed_source("swiss",args.day) if args.feed=="swiss" else BATCH_FEEDS[args.feed]
report={"schema_version":1,"feed":args.feed,"service_date":args.day.isoformat(),
    "scope":sorted(pairs),"scope_size":len(pairs),"promotion_count":0,"source_url":source[1],
    "requested_download_url":source[0],"commit":os.environ.get("GITHUB_SHA"),
    "run_id":os.environ.get("GITHUB_RUN_ID"),"status":"pending"}
try:
    payload,final=download_feed(args.feed,source=source)
    report.update(sha256=hashlib.sha256(payload).hexdigest(),download_url=stable_final_url(final),
        retrieved_at=dt.datetime.now(dt.timezone.utc).isoformat())
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        check_archive(z,args.feed)
        cal=calendar_metadata(z,args.day)
        stops={r["stop_id"]:r for r in rows(z,"stops.txt")}
        reviewed=reviewed_endpoint_matches(args.feed,stops)
        inventory=station_inventory(z,aliases,pairs,reviewed)
        report.update(calendar=cal,station_inventory=inventory)
        if cal["date_covered"] and cal["active_services"]:
            links=reviewed_transfer_links(z,args.feed,stops)
            candidates,stats=collect(z,args.day,pairs,2,rail_only=(args.feed=="swiss" or args.feed.startswith("germany")),
                endpoint_aliases=aliases,public_only=True,include_metadata=True,
                endpoint_filter=batch_endpoint_allowed,station_matches=reviewed,transfer_links=links)
            report.update(status="candidate_scan",candidates=candidates,stats=stats)
        else:
            report.update(status="inconclusive_calendar",candidates=[])
except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
    report.update(status="inconclusive_feed",error=str(exc),candidates=[])
assert all((c["base_id"],c["destination_id"]) in pairs and c["status"]=="candidate_only" for c in report["candidates"])
report["candidate_pairs"]=len(report["candidates"])
args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("DATA40B_SCAN",json.dumps({k:report.get(k) for k in ("feed","service_date","scope_size","status","candidate_pairs","promotion_count","sha256","error")},ensure_ascii=False))
for c in report["candidates"]:
    print("DATA40B_CANDIDATE",json.dumps({"pair":[c["base_id"],c["destination_id"]],"seconds":c["duration_seconds"],"transfers":c["transfers"],"legs":c["legs"]},ensure_ascii=False))
