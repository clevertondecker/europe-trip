"""Local, explicitly initiated Transitous capture; no application/runtime dependency."""
import argparse
import hashlib
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from tools.transitous_batch import inspect_batch, prepare_catalog, request_url, summarize
from tools.transitous_pilot import require

USER_AGENT = "EuropeTripPrototype/0.1 (+https://github.com/clevertondecker/europe-trip)"
MAX_BYTES = 8 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        response = build_opener(NoRedirect()).open(request, timeout=90)
    except HTTPError as exc:
        response = exc
    with response:
        raw = response.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "response exceeds size limit")
        return response.getcode(), raw


def save(path, raw):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(raw)
    temp.replace(path)


def save_json(path, value):
    save(path, (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode())


def load_captures(folder):
    captures, metadata = {}, {}
    for file in folder.glob("*.json"):
        if file.name.endswith(".meta.json"):
            metadata[file.name.removesuffix(".meta.json")] = json.loads(file.read_text())
        else:
            captures[file.stem] = file.read_bytes()
    return captures, metadata


def run(plan, folder, *, base="baden_baden", all_bases=False, coordination_reference=None,
        limit=1, request_fn=fetch, sleep_fn=time.sleep):
    require(type(limit) is int and limit > 0, "invalid request limit")
    require(not all_bases or bool(coordination_reference and coordination_reference.strip()),
            "multi-base collection requires prior provider coordination and license review")
    require(all_bases or limit == 1, "manual pilot permits one request per invocation")
    folder.mkdir(parents=True, exist_ok=True)
    capture_dir = folder / "captures"
    capture_dir.mkdir(exist_ok=True)
    plan_path = folder / "plan.json"
    if plan_path.exists():
        require(json.loads(plan_path.read_text()) == plan, "different plan: choose another output folder")
    else:
        save_json(plan_path, plan)
    captures, metadata = load_captures(capture_dir)
    initial = summarize(plan, captures, metadata)
    require(not initial["invalid_captures"], "invalid existing capture; inspect before retrying")
    selected = [r for r in plan["requests"] if all_bases or r["base_id"] == base]
    require(bool(selected), "no requests for selected base")
    pending = [r for r in selected if r["request_id"] not in captures]
    require(all_bases or len(selected) == 1, "manual pilot requires a single batch for selected base")
    failures = []
    attempts = 0
    for req in pending[:limit]:
        if attempts:
            sleep_fn(5)
        attempts += 1
        key = req["request_id"]
        url = request_url(req)
        print(f"Request {attempts}: {req['base_id']} / {len(req['destinations'])} destinations", flush=True)
        raw = None
        context = {"request_url":url, "captured_at":datetime.now(timezone.utc).isoformat(),
                   "http_status":None, "sha256":None}
        try:
            status, raw = request_fn(url)
            context.update(captured_at=datetime.now(timezone.utc).isoformat(),
                           http_status=status, sha256=hashlib.sha256(raw).hexdigest())
            inspect_batch(req, raw, context)
        except (OSError, URLError, ValueError, TypeError, KeyError, OverflowError) as exc:
            # Stop on every failure, including 429/403; no automatic retry or fallback.
            failures.append({"request_id":key, "error":str(exc), **context})
            if raw is not None:
                save(folder / f"{key}.failed-body", raw)
            break
        save(capture_dir / f"{key}.json", raw)
        save_json(capture_dir / f"{key}.meta.json", context)
        captures[key], metadata[key] = raw, context
    report = summarize(plan, captures, metadata)
    report["local_execution"] = {"attempts":attempts, "failures":failures,
                                 "coordination_reference":coordination_reference,
                                 "selected_remaining":sum(r["request_id"] not in captures for r in selected)}
    save_json(folder / "matrix.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query-time", required=True)
    parser.add_argument("--output", type=Path, required=True, help="dedicated new/resumable output directory")
    parser.add_argument("--base", default="baden_baden")
    parser.add_argument("--batch-size", type=int, default=11)
    parser.add_argument("--walk-minutes", type=int, choices=(15,30,45), default=15)
    parser.add_argument("--all-bases", action="store_true")
    parser.add_argument("--coordination-reference", help="actual prior coordination with provider; not self-authorization")
    parser.add_argument("--limit", type=int, default=1, help="maximum new requests in this invocation")
    args = parser.parse_args()
    plan = prepare_catalog(args.query_time, args.batch_size, False, args.walk_minutes)
    report = run(plan, args.output, base=args.base, all_bases=args.all_bases,
                 coordination_reference=args.coordination_reference, limit=args.limit)
    # Include the manifest, captures, report and error body; no unrelated files.
    archive = shutil.make_archive(str(args.output), "zip", root_dir=args.output)
    print(json.dumps(report["counts"], ensure_ascii=False))
    print(f"Archive: {archive}")
    if report["local_execution"]["failures"]:
        print("Collection stopped on error. Inspect archive before any further requests.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
