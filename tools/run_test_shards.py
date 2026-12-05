"""CI01A: deterministic module sharding of the existing unittest discovery.

Each runner discovers the entire suite, executes its assigned modules in original
order, and emits a receipt. The final gate independently verifies the exact
multiset of started test IDs and identical discovery across all runners.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys
from time import perf_counter
import unittest

ROOT=Path(__file__).resolve().parents[1]
WEIGHTS=ROOT/"tools"/"ci01a_test_weights.json"
SHARDS=4


def flatten(suite):
    if type(suite) is unittest.TestSuite:
        for child in suite:
            yield from flatten(child)
    elif isinstance(suite,unittest.TestCase):
        yield suite
    else:
        raise ValueError(f"Unsupported custom suite: {type(suite)!r}; review before sharding")


def partition(module_counts, weights, count):
    if count<1 or len(module_counts)<count:
        raise ValueError("Not enough modules for requested shards")
    # Unknown/new modules receive a conservative estimate based on test count.
    def estimate(module):
        value=weights.get(module,max(1.0,0.5*module_counts[module]))
        if type(value) not in (float,int) or not math.isfinite(value) or value<=0:
            raise ValueError(f"Invalid historical weight: {module}")
        return value
    loads=[0.0]*count
    groups=[[] for _ in loads]
    for module in sorted(module_counts,key=lambda m:(-estimate(m),m)):
        i=min(range(count),key=lambda n:(loads[n],n))
        groups[i].append(module)
        loads[i]+=estimate(module)
    return groups,loads


class RecordingResult(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.started=[]
    def startTest(self,test):
        self.started.append(test.id())
        super().startTest(test)


def discover():
    # Match python -m unittest discover -s tests -v. Script invocation normally
    # starts sys.path at tools/, unlike -m unittest.
    sys.path.insert(0,str(ROOT))
    loader=unittest.TestLoader()
    suite=loader.discover(str(ROOT/"tests"))
    if loader.errors:
        raise RuntimeError("\n".join(loader.errors))
    tests=list(flatten(suite))
    ids=[t.id() for t in tests]
    if not ids or len(ids)!=len(set(ids)):
        raise RuntimeError("Empty or duplicate test discovery")
    return tests


def run_shard(index,receipt):
    if not 0<=index<SHARDS:
        raise ValueError("Invalid shard")
    started=perf_counter()
    tests=discover()
    weights=json.loads(WEIGHTS.read_text(encoding="utf-8"))["seconds_by_module"]
    modules=Counter(type(t).__module__ for t in tests)
    groups,loads=partition(modules,weights,SHARDS)
    assigned=[t for t in tests if type(t).__module__ in groups[index]]
    expected=[t.id() for t in assigned]
    print(f"CI01A shard {index}: {len(assigned)}/{len(tests)} tests, "
          f"{len(groups[index])} modules, estimated {loads[index]:.1f}s",flush=True)
    result=unittest.TextTestRunner(verbosity=2,resultclass=RecordingResult).run(unittest.TestSuite(assigned))
    ok=result.wasSuccessful() and Counter(result.started)==Counter(expected) and result.testsRun==len(expected)
    report={"shard":index,"shards":SHARDS,"discovered":[t.id() for t in tests],
            "assigned":expected,"started":result.started,"tests_run":result.testsRun,
            "success":ok,"skipped":[{"id":t.id(),"reason":reason} for t,reason in result.skipped],
            "elapsed_seconds":round(perf_counter()-started,3)}
    receipt.parent.mkdir(parents=True,exist_ok=True)
    receipt.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return 0 if ok else 1


def verify_receipts(reports,count=SHARDS):
    if len(reports)!=count or sorted(r["shard"] for r in reports)!=list(range(count)):
        raise ValueError("Missing or duplicate shard receipts")
    discovered=reports[0]["discovered"]
    expected=Counter(discovered)
    if not expected or any(v!=1 for v in expected.values()):
        raise ValueError("Invalid discovery manifest")
    assigned=Counter()
    started=Counter()
    for r in reports:
        if r["shards"]!=count or r["discovered"]!=discovered or r["success"] is not True:
            raise ValueError("Discovery mismatch or unsuccessful shard")
        a,s=Counter(r["assigned"]),Counter(r["started"])
        if not a or a!=s or r["tests_run"]!=len(r["assigned"]) or any(v!=1 for v in a.values()):
            raise ValueError("Shard execution does not match its assignment")
        assigned.update(a)
        started.update(s)
    if assigned!=expected or started!=expected:
        raise ValueError("Global test coverage mismatch (missing, duplicate or unexpected tests)")
    return {"tests":len(discovered),"shards":count,
            "skipped":sum(len(r["skipped"]) for r in reports),
            "max_elapsed_seconds":max(r["elapsed_seconds"] for r in reports),
            "sum_elapsed_seconds":round(sum(r["elapsed_seconds"] for r in reports),3)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    run=sub.add_parser("run")
    run.add_argument("--index",type=int,required=True)
    run.add_argument("--receipt",type=Path,required=True)
    verify=sub.add_parser("verify")
    verify.add_argument("--directory",type=Path,required=True)
    args=parser.parse_args()
    if args.command=="run":
        return run_shard(args.index,args.receipt)
    reports=[json.loads(p.read_text(encoding="utf-8"))
             for p in sorted(args.directory.rglob("receipt.json"))]
    print("CI01A_VERIFIED",json.dumps(verify_receipts(reports)),flush=True)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
