"""Advisory exact service page replay and Luxembourg endpoint diagnostics."""
import argparse
import json
from pathlib import Path
from tools.data40c_replay_sources import replay_pages
from tools.data41a_research import measure, plan
from tools.data40c_low_coverage_scan import scan
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/audits/data41a_candidates_2026_12.json"

def page_candidates(manifest):
    result = []
    for scan_result in manifest["scans"]:
        if scan_result["feed"] != "sncf" or scan_result["service_date"] != "2026-12-02":
            continue
        for candidate in scan_result["candidates"]:
            if candidate["base_id"] != "baden_baden" or candidate["destination_id"] not in ("lyon", "mulhouse"):
                continue
            leg, = candidate["legs"]
            def clock(seconds):
                if not 0 <= seconds < 86400 or seconds % 60:
                    raise ValueError("unsupported clock")
                return f"{seconds//3600:02d}:{seconds//60%60:02d}"
            if not leg["trip_id"].startswith("OCESN9580F") or leg["route_type"] != "2":
                raise ValueError("unexpected SNCF service")
            row = {"base_id":candidate["base_id"], "destination_id":candidate["destination_id"],
                   "kind":"official_dated_rail_service", "service_date":scan_result["service_date"],
                   "source_url":"https://www.sncf-connect.com/train/horaires/baden-baden/"+candidate["destination_id"],
                   "duration_min":candidate["duration_seconds"]//60, "average_min":None}
            result.append({"row":row, "legs":[["9580",leg["origin_stop"],clock(leg["departure_seconds"]),
                                                 leg["destination_stop"],clock(leg["arrival_seconds"])]]})
    if len(result)!=2 or len({x["row"]["destination_id"] for x in result})!=2:
        raise ValueError("missing direct candidates")
    return {"additions":result}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=["pages","luxembourg"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.kind=="pages":
        result = replay_pages(page_candidates(json.loads(MANIFEST.read_text(encoding="utf-8"))),args.output)
    else:
        baseline = measure()
        result = scan("luxembourg",date(2026,12,2),baseline=baseline,target_bases={"esch"})
        matches=[s for s in result["station_inventory"] if "esch" in s["matched_labels"]]
        print("DATA41A_ESCH_STOPS", json.dumps(matches,ensure_ascii=False))
        print("DATA41A_LUXEMBOURG_DIAGNOSTIC",json.dumps({"candidate_pairs":result["candidate_pairs"],
                 "scope_size":result["scope_size"],"calendar":result["calendar"],"stats":result.get("stats")},ensure_ascii=False))
    (args.output/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__ == "__main__":
    main()
