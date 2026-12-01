"""Local, explicitly initiated Transitous capture; no application/runtime dependency."""
import argparse
import hashlib
import json
import zipfile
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
    require(not path.is_symlink() and not temp.is_symlink(), "unsafe output file")
    temp.write_bytes(raw)
    temp.replace(path)


def save_json(path, value):
    save(path, (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode())


def load_captures(folder):
    captures, metadata = {}, {}
    for file in folder.glob("*.json"):
        require(file.is_file() and not file.is_symlink(), "unsafe capture entry")
        if file.name.endswith(".meta.json"):
            metadata[file.name.removesuffix(".meta.json")] = json.loads(file.read_text())
        else:
            captures[file.stem] = file.read_bytes()
    return captures, metadata


def archive_snapshot(plan, folder):
    """Archive only files belonging to this plan, never arbitrary folder contents."""
    archive = folder.with_name(folder.name + ".zip")
    temp = archive.with_suffix(".zip.tmp")
    paths = [folder / "plan.json", folder / "matrix.json"]
    for req in plan["requests"]:
        key = req["request_id"]
        paths.extend(folder / "captures" / (key + suffix)
                     for suffix in (".json", ".meta.json"))
        paths.extend(folder / (key + suffix) for suffix in (".failure.json", ".failed-body"))
    require(not archive.is_symlink() and not temp.is_symlink(), "unsafe archive path")
    with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as out:
        for path in paths:
            if path.exists():
                require(path.is_file() and not path.is_symlink(), "unsafe archive entry")
                out.write(path, path.relative_to(folder))
    temp.replace(archive)
    return archive


def run(plan, folder, *, base="baden_baden", all_bases=False, coordination_reference=None,
        limit=1, retry_failed=False, request_fn=fetch, sleep_fn=time.sleep):
    require(type(limit) is int and limit > 0, "invalid request limit")
    require(not all_bases or bool(coordination_reference and coordination_reference.strip()),
            "multi-base collection requires prior provider coordination and license review")
    require(all_bases or limit == 1, "manual pilot permits one request per invocation")
    # Validate all request fingerprints and the pair matrix before any file or network action.
    summarize(plan, {})
    folder.mkdir(parents=True, exist_ok=True)
    capture_dir = folder / "captures"
    require(not folder.is_symlink() and not capture_dir.is_symlink(), "unsafe output directory")
    capture_dir.mkdir(exist_ok=True)
    plan_path = folder / "plan.json"
    require(not plan_path.is_symlink(), "unsafe plan path")
    require(plan_path.exists() or not any(folder.iterdir()) or
            set(folder.iterdir()) == {capture_dir} and not any(capture_dir.iterdir()),
            "choose an empty dedicated output directory")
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
    # Keep the most recent failure independently of matrix.json; don't silently retry it.
    failed_paths = [folder / (r["request_id"] + ".failure.json") for r in pending]
    require(retry_failed or not any(p.exists() for p in failed_paths),
            "previous failure: inspect archive; explicit --retry-failed required")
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
            failure = {"request_id":key, "error":str(exc), **context}
            failures.append(failure)
            failure_path = folder / f"{key}.failure.json"
            history = json.loads(failure_path.read_text()) if failure_path.exists() else []
            history.append(failure)
            save_json(failure_path, history)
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


def main(frozen_plan=None):
    parser = argparse.ArgumentParser(description=__doc__)
    if frozen_plan is None:
        parser.add_argument("--query-time", required=True)
    parser.add_argument("--output", type=Path, required=True, help="dedicated new/resumable output directory")
    parser.add_argument("--base", default="baden_baden")
    if frozen_plan is None:
        parser.add_argument("--batch-size", type=int, default=11)
        parser.add_argument("--walk-minutes", type=int, choices=(15,30,45), default=15)
    parser.add_argument("--all-bases", action="store_true")
    parser.add_argument("--coordination-reference", help="actual prior coordination with provider; not self-authorization")
    parser.add_argument("--limit", type=int, default=1, help="maximum new requests in this invocation")
    parser.add_argument("--retry-failed", action="store_true", help="explicit retry after investigating previous error")
    parser.add_argument("--dry-run", action="store_true", help="print validated plan without HTTP")
    args = parser.parse_args()
    plan = frozen_plan if frozen_plan is not None else prepare_catalog(
        args.query_time, args.batch_size, False, args.walk_minutes)
    if args.dry_run:
        summarize(plan, {})
        print(json.dumps(plan, ensure_ascii=False))
        return
    report = run(plan, args.output, base=args.base, all_bases=args.all_bases,
                 coordination_reference=args.coordination_reference, limit=args.limit,
                 retry_failed=args.retry_failed)
    archive = archive_snapshot(plan, args.output)
    print(json.dumps(report["counts"], ensure_ascii=False))
    print(f"Archive: {archive}")
    if report["local_execution"]["failures"]:
        print("Collection stopped on error. Inspect archive before any further requests.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
