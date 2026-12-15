"""Persist the explicit candidate direct registry from the reviewed A artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from rec06_base04b_direct import REPORTS, SCOPE, build_registry, validate_registry


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    reports=[]
    for ident,sha in REPORTS.items():
        path=args.inputs/f"{ident}.zip"
        if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            raise ValueError("Direct report hash mismatch")
        with zipfile.ZipFile(path) as z:
            if len(z.namelist())!=1:
                raise ValueError("Unexpected report archive")
            reports.append((ident,json.loads(z.read(z.namelist()[0]))))
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    result=validate_registry(build_registry(reports,scope),scope)
    args.output.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04B_DIRECT_REGISTRY",json.dumps({"services":len(result["records"]),
        "relations":len({(r["base_id"],r["destination_id"],r["direction"]) for r in result["records"]}),
        "payload_sha256":result["payload_sha256"]}),flush=True)


if __name__=="__main__":
    main()
