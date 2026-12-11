"""Compare DATA54 fixed cohorts without mixing denominators or directions."""
import json
from pathlib import Path


def metrics(report):
    bases = report["by_base"].values()
    mandatory = len(report["by_base"]) * sum(p == "must_visit" for p in report["priorities"].values())
    pending = sum(x["outbound_mandatory_pending"] for x in bases)
    return {
        "outbound": [report["outbound_discovery_usable"], report["outbound_discovery_total"]],
        "outbound_mandatory": [mandatory - pending, mandatory],
        "inbound": [report["comparison_inbound_classified"], report["comparison_inbound_total"]],
        "inbound_mandatory": [sum(x.get("inbound_mandatory_classified", 0) for x in bases),
                              sum(x.get("inbound_mandatory_total", 0) for x in bases)],
        "directed_gaps": report["directed_pair_count"],
    }


def compare(before, after):
    for key in ("scope", "priorities", "comparison_bases"):
        if before[key] != after[key]:
            raise ValueError(f"Noncomparable scope: {key}")
    if set(before["by_base"]) != set(after["by_base"]):
        raise ValueError("Noncomparable candidate bases")
    old, new = metrics(before), metrics(after)
    for key in ("outbound", "outbound_mandatory", "inbound", "inbound_mandatory"):
        if old[key][1] != new[key][1] or new[key][0] < old[key][0]:
            raise ValueError(f"Denominator drift or coverage regression: {key}")
    return {"before": old, "after": new,
            "targets_met": {"outbound_80": new["outbound"][0] * 100 >= 80 * new["outbound"][1],
                            "outbound_mandatory_100": new["outbound_mandatory"][0] == new["outbound_mandatory"][1],
                            "inbound_90": new["inbound"][0] * 100 >= 90 * new["inbound"][1],
                            "inbound_mandatory_100": new["inbound_mandatory"][0] == new["inbound_mandatory"][1]},
            "remaining_queue": after["research_queue"]}


if __name__ == "__main__":
    report = {}
    for name in ("coverage", "expanded"):
        old = json.loads(Path(f"data54-before-{name}.json").read_text())
        new = json.loads(Path(f"data54-{name}.json").read_text())
        report[name] = compare(old, new)
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
