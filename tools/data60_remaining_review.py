"""DATA60 targeted cross-feed leg review, no automatic admission."""
import argparse
import json
from pathlib import Path
from tools import data57_transitous_review as review
MANIFEST=review.ROOT/"docs/audits/data60_remaining_transitous.json"
for group in (("Stuttgart Hbf","Stuttgart Hauptbahnhof","Hauptbahnhof"),
              ("Belfort-Ville","Belfort"),("Interlaken Ost","Interlaken Ost Bahnhof"),
              ("Metz","Metz Ville"),("Nancy","Nancy Ville"),
              ("Basel SBB","Bâle SBB")):
    for name in group:
        review.ALIASES[review.norm(name)]=review.norm(group[0])
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=review.FEEDS,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=json.loads(MANIFEST.read_text(encoding="utf-8"))
    result=review.scan(a.feed,dict(review.manifest_legs(data)))
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA60_MATCHES",a.feed,json.dumps({k:len(v) for k,v in result["matches"].items()}))
if __name__=="__main__":
    main()
