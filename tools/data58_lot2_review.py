"""DATA58: exact source corroboration of retained same-day lot 2 observations."""
import argparse
import json
from pathlib import Path
from tools import data57_transitous_review as review

MANIFEST = review.ROOT / "docs/audits/data58_transitous_lot2.json"
# Search aliases only. Do not conflate named stations in the same city.
for group in (("Saint-Malo", "Saint Malo"), ("Angers Saint-Laud", "Angers Saint Laud"),
              ("Dol-de-Bretagne", "Dol de Bretagne"), ("Champagne-Ardenne TGV", "Champagne Ardenne TGV"),
              ("Massy TGV", "Massy-TGV"), ("Le Mans", "Le Mans Gare"), ("Rennes", "Rennes Gare")):
    for name in group:
        review.ALIASES[review.norm(name)] = review.norm(group[0])

def targets(payload):
    if payload["summary"]["requests"] != len(payload["candidates"]) or payload["promotion_count"] != 0:
        raise ValueError("Unexpected lot 2 scope")
    result = dict(review.manifest_legs(payload))
    if len(result) != 24:
        raise ValueError(f"Unexpected rail target count: {len(result)}")
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=("sncf", "swiss", "germany_regional"), required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    result = review.scan(a.feed, targets(json.loads(MANIFEST.read_text(encoding="utf-8"))))
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("DATA58_MATCHES", a.feed, json.dumps({k:len(v) for k,v in result["matches"].items()}))

if __name__ == "__main__":
    main()
