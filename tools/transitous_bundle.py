"""Build portable DATA42 zipapp from the canonical plan and collector (no HTTP)."""
import argparse
import json
import zipfile
from pathlib import Path

from tools.transitous_batch import ROOT, prepare_catalog, summarize

MODULES = ("destination_identity.py", "tools/transitous_batch.py",
           "tools/transitous_pilot.py", "tools/transitous_collect.py", "tools/transitous_quality.py")


def build(output, query_time, walk_minutes=15, batch_size=11):
    plan = prepare_catalog(query_time, batch_size, False, walk_minutes)
    summarize(plan, {})
    # The bundle uses the exact canonical code and generated plan, not a copied catalog.
    launcher = ("import json, sys, zipfile\n"
                "from tools.transitous_collect import main\n"
                "with zipfile.ZipFile(sys.argv[0]) as z:\n"
                "    plan = json.loads(z.read('plan.json'))\n"
                "main(frozen_plan=plan)\n")
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("__main__.py", launcher)
        archive.writestr("tools/__init__.py", "")
        archive.writestr("plan.json", json.dumps(plan, ensure_ascii=False, allow_nan=False))
        for name in MODULES:
            archive.write(ROOT / name, name)
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query-time", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--walk-minutes", type=int, choices=(15,30,45), default=15)
    parser.add_argument("--batch-size", type=int, default=11)
    args = parser.parse_args()
    build(args.output, args.query_time, args.walk_minutes, args.batch_size)
    print(args.output)


if __name__ == "__main__":
    main()
