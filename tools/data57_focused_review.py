"""DATA57 second pass: exact alternative services from the user's retained lot.
No new Transitous calls and no automatic admission.
"""
import json
import argparse
from pathlib import Path
from tools.data57_transitous_review import scan

# Local Europe/Paris clocks from original alternatives, UTC+01:00.
TARGETS = {
    "selestat_morning": ("Sélestat", "Basel SBB", "08:11", "09:08", "96209"),
    "saverne_morning": ("Saverne", "Sélestat", "09:19", "10:50", "832013"),
    "saverne_early": ("Saverne", "Sélestat", "07:19", "08:49", "832009"),
    "selestat_midmorning": ("Sélestat", "Basel SBB", "11:11", "12:08", "96217"),
    "selestat_noon": ("Sélestat", "Basel SBB", "13:11", "14:08", "96277"),
    "s6_midmorning": ("Basel SBB", "Lörrach Hbf", "12:35", "12:57", "87830"),
    "s6_noon": ("Basel SBB", "Lörrach Hbf", "14:35", "14:57", "87838"),
    "s6_late": ("Basel SBB", "Lörrach Hbf", "17:35", "17:57", "87850"),
    "s6_known": ("Basel SBB", "Lörrach Hbf", "09:35", "09:57", "087818"),
    "liege_direct": ("Liège-Saint-Lambert", "Namur", "07:33", "08:31", "3830"),
}
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--feed", choices=("sncf", "swiss", "germany_regional", "sncb"), required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    targets = {k: dict(zip(("from","to","departure","arrival","service"), v)) for k,v in TARGETS.items()}
    result = scan(a.feed, targets)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("DATA57_FOCUS", json.dumps({k:len(v) for k,v in result["matches"].items()}))
if __name__ == "__main__":
    main()
