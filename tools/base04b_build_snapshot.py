"""Produce BASE04B compact derived evidence from the exact accepted A artifact."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from base04b_candidate_evidence_model import (
    SCOPE, LEDGER_SHA256, compact_ledger, validate_snapshot,
)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ledger",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    if hashlib.sha256(args.ledger.read_bytes()).hexdigest()!=LEDGER_SHA256:
        raise ValueError("Accepted BASE04A ZIP hash mismatch")
    with zipfile.ZipFile(args.ledger) as z:
        if z.namelist()!=["base04a-final-ledger.json"]:
            raise ValueError("Unexpected ledger ZIP contents")
        ledger=json.loads(z.read(z.namelist()[0]))
    scope=json.loads(SCOPE.read_text(encoding="utf-8"))
    data=validate_snapshot(compact_ledger(ledger,scope),scope)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04B_SNAPSHOT",json.dumps({"pairs":len(data["pairs"]),
        "coverage":data["source_coverage"],"payload_sha256":data["payload_sha256"],
        "official_admission_count":data["official_admission_count"]}),flush=True)


if __name__=="__main__":
    main()
