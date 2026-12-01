"""Offline DATA43A audit of raw captures, optional detailed controls and catalog context."""
import argparse
import json
from pathlib import Path

from tools.transitous_batch import (compare_control, inspect_batch, load_captures,
                                   prepare_catalog, read, summarize)
from tools.transitous_pilot import inspect_capture, require
from tools.transitous_quality import quality_summary


def audit(plan, captures, metadata, controls=(), catalog_rows=(), *, load_errors=None):
    """Controls are (request_id, destination_id, raw bytes, metadata, departure window).
    Recompute from original bytes; never trust supplied normalized reports.
    Catalog rows come from the existing DATA40A measurement and are context only.
    """
    report = summarize(plan, captures, metadata, load_errors=load_errors)
    reqs = {r["request_id"]: r for r in plan["requests"]}
    pairs = {(r["base_id"], r["destination_id"]): r for r in report["pairs"]}
    references = {}
    for row in catalog_rows:
        key = row["base_id"], row["destination_id"]
        require(key not in references, "duplicate catalog reference")
        references[key] = row
    for key, row in pairs.items():
        existing = references.get(key)
        row["catalog_context"] = (None if existing is None else {
            "usable": existing["usable"], "level": existing["level"],
            "minutes": existing["minutes"], "outcome": existing["outcome"],
            "comparison": "not_comparable_without_equivalent_metric_date_and_endpoints"})
    seen = set()
    for request_id, dest, raw, context, window in controls:
        require(request_id in reqs, "unknown control request")
        req = reqs[request_id]
        targets = [d for d in req["destinations"] if d["id"] == dest]
        require(len(targets) == 1, "unknown control destination")
        key = req["base_id"], dest
        require(key not in seen, "duplicate control pair")
        seen.add(key)
        row = pairs[key]
        try:
            require(context is not None, "missing detail metadata")
            if isinstance(context, dict) and "control_load_error" in context:
                raise ValueError("detail read error: " + str(context["control_load_error"]))
            detail = inspect_capture(raw, base_id=key[0], destination_id=dest,
                                     origin=req["origin"], destination=targets[0],
                                     query_time=req["query_time"], scope=req["scope"],
                                     window_minutes=window, capture_metadata=context)
            require(row["status"] != "invalid_capture", "invalid batch capture")
            require(request_id in captures and metadata.get(request_id) is not None,
                    "missing batch capture or metadata")
            batch = inspect_batch(req, captures[request_id], metadata[request_id])
            comparison = compare_control(req, batch, dest, detail)
            row["control"] = {"comparison": comparison, "validated_itineraries": detail["validated_count"],
                              "returned_itineraries": detail["returned_count"], "rejected": detail["rejected"],
                              "in_window_count": detail["in_window_count"],
                              "detail_sha256": detail["capture_sha256"],
                              "capture_metadata": detail["capture_metadata"],
                              "query_parameters": detail["query_parameters"],
                              "query_time": detail["query_time"], "scope": detail["scope"],
                              "window_minutes": detail["window_minutes"],
                              "itineraries": detail["itineraries"],
                              "source_relation": "same_router_not_independent"}
            status = comparison["status"]
            if status not in {"detail_transit_batch_empty", "batch_transit_detail_empty"}:
                if detail["rejected"]:
                    status = "review_partial_detail"
                elif any(r["transfer_count_ambiguous"] for r in detail["itineraries"] if r["in_window"]):
                    status = "review_ambiguous_transfers"
                elif status == "within_5min_exploratory" and comparison["alternatives_without_correspondence"]:
                    status = "review_partial_alternatives"
            row["quality"]["control_status"] = status
            if status != "within_5min_exploratory":
                row["quality"]["flags"].append("control_" + status)
                if status in {"detail_transit_batch_empty", "batch_transit_detail_empty"} or (
                        row["quality"]["status"] == "plausible_unconfirmed"):
                    row["quality"]["status"] = "review_required"
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
            row["control"] = {"error": str(exc)}
            row["quality"]["control_status"] = "inconclusive_control"
            row["quality"]["flags"].append("control_inconclusive_control")
            if row["quality"]["status"] == "plausible_unconfirmed":
                row["quality"]["status"] = "review_required"
    report["quality"] = quality_summary(report["pairs"])
    report["quality"]["catalog_context_count"] = sum(r["catalog_context"] is not None for r in report["pairs"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--captures", type=Path, required=True)
    parser.add_argument("--controls", type=Path, help="JSON list: request_id, destination_id, capture, metadata, window_minutes; paths relative to manifest")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--full", action="store_true", help="audit full catalog rather than priority basket")
    args = parser.parse_args()
    plan = read(args.plan)
    # Offline project-side gate: require the canonical catalog, not an edited/subset manifest.
    expected = prepare_catalog(plan["query_time"], plan["batch_size"], args.full, plan["walk_minutes"])
    require({k: v for k, v in plan.items() if k != "request_urls"} == expected,
            "plan differs from current canonical catalog; use matching snapshot")
    require(args.captures.is_dir(), "capture directory missing")
    errors = {}
    captures, metadata = load_captures(args.captures, errors=errors)
    controls = []
    if args.controls:
        for item in read(args.controls):
            root = args.controls.parent
            try:
                raw = (root / item["capture"]).read_bytes()
                context = read(root / item["metadata"])
            except (OSError, ValueError) as exc:
                # Preserve the affected pair and continue other controls.
                raw, context = b"", {"control_load_error": str(exc)}
            controls.append((item["request_id"], item["destination_id"], raw, context,
                             item["window_minutes"]))
    from tools.audit_data40a_catalog import measure
    result = audit(plan, captures, metadata, controls, measure()["pairs"], load_errors=errors)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                           encoding="utf-8")
    print(json.dumps(result["quality"], ensure_ascii=False))


if __name__ == "__main__":
    main()
