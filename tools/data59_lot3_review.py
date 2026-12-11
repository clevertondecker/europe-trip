"""DATA59: bounded official source review of Transitous lot 3. Candidate only."""
import argparse
import json
from pathlib import Path
from tools import data57_transitous_review as review

MANIFEST = review.ROOT / "docs/audits/data59_transitous_lot3.json"
# Search labels, not approved station equivalence.
GROUPS = (
    ("Saarbrücken Hbf","Sarrebruck","Saarbrücken Hauptbahnhof"),
    ("Trier Hbf","Trèves","Trier, Hauptbahnhof","Trier Hauptbahnhof"),
    ("Neustadt, Hauptbahnhof","Neustadt (Weinstr) Hbf","Neustadt(Weinstr)Hbf"),
    ("Wissembourg","Wissembourg, Bahnhof"),
    ("Karlsruhe Hbf","Karlsruhe Hauptbahnhof"),
    ("Kehl Bahnhof","Kehl","Kehl, Bahnhof"),
    ("Baden-Baden","Baden-Baden Bahnhof"),
    ("Saint-Malo","Saint Malo"),
    ("Angers Saint-Laud","Angers Saint Laud"),
    ("Paris Montparnasse Hall 1 - 2","Paris Montparnasse"),
    ("Paris Est","Paris Gare de l'Est"),
    ("Paris Gare du Nord","Paris Nord"),
    ("Luxembourg","Luxembourg (LU)","Luxembourg, Gare Centrale"),
    ("Lille Europe","Lille-Europe"),
)
for group in GROUPS:
    for name in group:
        review.ALIASES[review.norm(name)] = review.norm(group[0])

def targets(payload):
    if len(payload["candidates"]) != 20 or payload["promotion_count"] != 0:
        raise ValueError("Unexpected lot scope")
    result = dict(review.manifest_legs(payload))
    for c in payload["alternatives"]:
        for i, leg in enumerate(c["legs"]):
            if leg["mode"] in review.RAIL_MODES:
                result[f"{c['origin']}__{c['destination']}:alt{c['index']}:{i}"] = leg
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=review.FEEDS, required=True)
    p.add_argument("--output", type=Path, required=True)
    a=p.parse_args()
    result=review.scan(a.feed, targets(json.loads(MANIFEST.read_text(encoding="utf-8"))))
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA59_MATCHES",a.feed,json.dumps({k:len(v) for k,v in result["matches"].items()}))
if __name__=="__main__":
    main()
