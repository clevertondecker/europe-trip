"""Compare exact UX139 directed coverage across two frozen projections."""
import argparse
import json
from pathlib import Path

GOOD = {"usable_rail", "usable_integral"}
def compare(before, after):
    def index(p):
        rows = {(r["base_id"],r["destination_id"]):r for r in p["pairs"]}
        if len(rows) != len(p["pairs"]):
            raise ValueError("Duplicate pairs")
        return rows
    a,b = index(before),index(after)
    if set(a) != set(b):
        raise ValueError("Scope changed")
    changes = []
    for k in sorted(a):
        for field in ("state","return_state"):
            old,new = a[k][field],b[k][field]
            if old in GOOD and new not in GOOD:
                raise ValueError(f"Coverage regression: {k} {field}")
            if old != new:
                changes.append({"base_id":k[0],"destination_id":k[1],"direction":field,"before":old,"after":new})
    def metrics(p):
        return {"outbound":p["qualified"]["usable"],"return":p["independent_return_evidence"]["return_usable"],
                "bilateral":p["independent_return_evidence"]["bilateral_usable"],
                "eligible":sum(r["state"]!="local" for r in p["pairs"])}
    old,new=metrics(before),metrics(after)
    if old["eligible"] != new["eligible"]:
        raise ValueError("Denominator changed")
    return {"before":old,"after":new,"delta":{k:new[k]-old[k] for k in old},"changes":changes}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("before",type=Path);p.add_argument("after",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=compare(json.loads(a.before.read_text()),json.loads(a.after.read_text()))
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print("DATA57_COVERAGE",json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    main()
