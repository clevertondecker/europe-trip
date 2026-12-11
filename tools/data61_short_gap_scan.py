"""DATA61: bounded candidate-only official scans for short bilateral gaps."""
import argparse
import json
from pathlib import Path
from tools import data56_directed_scan as scan

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/audits/data61_pair_plan.json"
PREVIOUS = ["data57_transitous_lot1.json", "data58_transitous_lot2.json",
            "data59_transitous_lot3.json", "data60_pair_plan.json"]

def canonical(city):
    return "luxembourg_city" if city == "luxembourg" else city

def scope(payload):
    if (payload["schema_version"] != 1 or payload["service_date"] != scan.DAY.isoformat()
            or payload["promotion_count"] != 0 or payload["valid_for_2027"] is not False):
        raise ValueError("Unexpected DATA61 plan")
    old = set()
    for name in PREVIOUS:
        prior = json.loads((PLAN.parent / name).read_text(encoding="utf-8"))
        old.update((canonical(p["origin"]), canonical(p["destination"]))
                   for p in prior.get("candidates", prior.get("pairs", [])))
    result = {"outbound": set(), "inbound": set()}
    seen = set()
    for p in payload["pairs"]:
        key = canonical(p["origin"]), canonical(p["destination"])
        roles = p["roles"]
        if (key in old or key in seen or key[0] == key[1] or "kehl" in key
                or not 0 < p["opposite_reference_min"] <= 90
                or not roles or len(set(roles)) != len(roles)
                or not set(roles) <= set(result)):
            raise ValueError(f"Unexpected or repeated physical pair: {key}")
        seen.add(key)
        for role in roles:
            result[role].add(key)
    if len(seen) != 20:
        raise ValueError("Unexpected physical pair count")
    return result

# Exact endpoint labels are candidate mappings, never station equivalence.
# No city-level transfer or stitching across archives. Retained raw IDs and
# coordinates must be inspected before any admission.
EXTRA = {
    "beaune": ["Beaune"],
    "brussels": ["Bruxelles-Midi", "Brussel-Zuid", "Bruxelles Midi", "Bruxelles-Central", "Brussel-Centraal", "Bruxelles-Nord", "Brussel-Noord"],
    "cologne": ["Köln Hbf", "Köln Hauptbahnhof", "Cologne Hbf"],
    "ghent": ["Gent-Sint-Pieters", "Gent Sint Pieters", "Gent-Sint-Pieters station"],
    "stuttgart": ["Stuttgart Hbf", "Stuttgart Hauptbahnhof"],
    "freiburg": ["Freiburg (Breisgau) Hbf", "Freiburg(Breisgau) Hbf", "Freiburg, Hauptbahnhof", "Freiburg Hauptbahnhof"],
    "luxembourg_city": ["Luxembourg", "Luxembourg, Gare Centrale", "Luxembourg Gare"],
    "paris": ["Paris Est", "Paris Gare de l'Est", "Paris Nord", "Paris Gare du Nord", "Paris Montparnasse", "Paris Montparnasse Hall 1 - 2"],
    "basel": ["Basel SBB", "Bâle SBB"],
    "belfort": ["Belfort", "Belfort-Ville"],
    "lille": ["Lille Flandres", "Lille Europe"],
    "liege": ["Liège-Guillemins", "Liège Guillemins", "Luik-Guillemins"],
}
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed", choices=scan.FEEDS, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    requested = scope(json.loads(PLAN.read_text(encoding="utf-8")))
    scan.ALIASES = {**scan.ALIASES, **EXTRA}
    result = scan.scan(args.feed, requested)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("DATA61_RESULT", json.dumps({k: {"mapped":len(v["mapped_scope"]),
          "candidates":len(v["candidates"])} for k,v in result["roles"].items()}))
if __name__ == "__main__":
    main()
