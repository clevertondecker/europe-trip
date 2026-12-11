"""Re-evaluate only the two outstanding Vianden directions using retained feeds."""
import json
from pathlib import Path
from collections import defaultdict
from tools.data55_final_gap_scan import DAY, TEMPLATES, SOURCES_ALL

def main():
    reports = [json.loads(p.read_text()) for p in sorted(Path("inputs").rglob("data55-final-*.json"))
               if p.name != "data55-final-candidates.json"]
    assert {r["feed"] for r in reports} == set(SOURCES_ALL) and len(reports) == 5
    assert all(r["date"] == DAY.isoformat() and r["promotion_count"] == 0 for r in reports)
    index = defaultdict(list)
    rules = {}
    for r in reports:
        rules[r["feed"]] = r["rules"]
        for leg in r["legs"]:
            index[leg["origin"], leg["dest"]].append(leg)
    candidates = []
    for base in ("selestat", "saverne"):
        pair = (base, "vianden")
        best = None
        for template in TEMPLATES[pair]:
            paths = [[]]
            for i, edge in enumerate(zip(template, template[1:])):
                nxt = []
                for path in paths:
                    for leg in index[edge]:
                        if not path:
                            if not 6*3600 <= leg["dep"] <= 12*3600:
                                continue
                        else:
                            prev = path[-1]
                            minimum = 1800 if prev["dest"] == "luxembourg" else 1200
                            if prev["feed"] == leg["feed"]:
                                matched = [r for r in rules[leg["feed"]]
                                           if r.get("from_stop_id") == prev["sb"]["stop_id"]
                                           and r.get("to_stop_id") == leg["sa"]["stop_id"]]
                                if any(r.get("transfer_type") == "3" for r in matched):
                                    continue
                                minimum = max([minimum] + [int(r.get("min_transfer_time") or 0) for r in matched])
                            if not minimum <= leg["dep"] - prev["arr"] <= 180*60:
                                continue
                            if any((l["feed"], l["trip"]["trip_id"]) ==
                                   (leg["feed"], leg["trip"]["trip_id"]) for l in path):
                                continue
                        nxt.append(path+[leg])
                # Keep earliest arrival (not shortest elapsed) to retain time in Vianden.
                paths = sorted(nxt, key=lambda p: (p[-1]["arr"], p[-1]["arr"]-p[0]["dep"]))[:300]
            for p in paths:
                score = (p[-1]["arr"], p[-1]["arr"]-p[0]["dep"], len(p))
                if best is None or score < best[0]:
                    best = (score, p)
        if best is None:
            print("DATA55_VIANDEN_UNRESOLVED", pair)
            continue
        _, p = best
        candidate = dict(pair=pair, seconds=p[-1]["arr"]-p[0]["dep"], legs=p,
                         minimums=[1800 if a["dest"]=="luxembourg" else 1200 for a in p[:-1]],
                         promotion_count=0, valid_for_2027=False)
        print("DATA55_VIANDEN", json.dumps(candidate, ensure_ascii=False, separators=(",", ":")))
        candidates.append(candidate)
    Path("data55-vianden-reviewed-candidates.json").write_text(json.dumps(candidates, ensure_ascii=False, indent=2)+"\n")

if __name__ == "__main__":
    main()
