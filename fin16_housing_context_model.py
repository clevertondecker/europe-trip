"""FIN16 documentary counts, isolated from financial and recommendation inputs."""
import json
from pathlib import Path

INDEX = Path(__file__).resolve().parent / "docs/audits/fin16_consolidated_research_index_2026_12.json"
BASES = frozenset(("benfeld", "brumath", "rouffach", "barr", "chatenois"))


def project_fin16_context(index):
    if index["scope"] != "audit_only_not_financial_input" or index["schema_version"] != 1:
        raise ValueError("Unexpected FIN16 evidence scope")
    if set(index["bases"]) != BASES:
        raise ValueError("Unexpected FIN16 base universe")
    result = {}
    seen = set()
    for base, row in index["bases"].items():
        ids = row["documentary_ids"]
        if not isinstance(ids, list) or any(not isinstance(i, str) or not i for i in ids):
            raise ValueError("Invalid documentary IDs")
        if len(set(ids)) != len(ids) or seen.intersection(ids):
            raise ValueError("Duplicate documentary ID")
        seen.update(ids)
        counts = {}
        for key in ("wifi_and_explicit_workspace", "wifi_and_dining_table_needing_adequacy_confirmation", "exact_fin14_matches", "excluded_or_grouped"):
            values = row[key]
            if not isinstance(values, list) or len(set(values)) != len(values) or not set(values) <= set(ids):
                raise ValueError("Invalid documentary subset")
            counts[key] = len(values)
        if set(row["wifi_and_explicit_workspace"]) & set(row["wifi_and_dining_table_needing_adequacy_confirmation"]):
            raise ValueError("Overlapping workspace classes")
        if type(row["qualified"]) is not int or row["qualified"] != 0:
            raise ValueError("FIN16 contextual snapshot cannot admit quotes")
        result[base] = {"documentary_records": len(ids), **counts, "qualified": 0}
    checks = index["checks"]
    if (checks["unique_ids"] != len(seen) or checks["qualified_count"] != 0
            or checks["target_total_count"] != 0 or checks["physical_identity_count_certified"] is not False):
        raise ValueError("Inconsistent FIN16 contextual snapshot")
    return result


def load_fin16_context():
    return project_fin16_context(json.loads(INDEX.read_text(encoding="utf-8")))
