"""Replay immutable weekend artifacts, preserving both covered and uncovered dates."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_german_weekend import DATES as WEEKEND_DATES
from tools.base04e_german_replay import PINS as GERMAN_PINS, replay, summary, require

DATES = tuple(d.isoformat() for d in WEEKEND_DATES)
PINS = {
    "sncf": (17032461484, "c2e348b8b7e941faf9d97d474dbfcf1f57df6ce5b676bcb445cbe38fc1bce90f",
             "50b70ee5805de35e9663cb5e238344431dd38a4710e9001d4c001293cf8b0635"),
    "fluo_integrated": (17031926103, "f91f54f81cfa2cad744142e473fe0074615b84527d0d1cf5e141ccc90cd88b0e",
                        "5e645d9f3ffdca7fd68020a1676771c0087d10f35e04a1d6053a4adf53779a42"),
    "germany_long": (17031441205, "fb81dddc30a7c5b6527a933e324b648b4d6eceae8f95196d7ca5a7ded1c1118f",
                      GERMAN_PINS["germany_long"][1]),
    "germany_regional": (17031466290, "222a034c1c5d54abe677b5413b50b46cf98618777db38770db76d6da3ea733c2",
                          GERMAN_PINS["germany_regional"][1]),
}


def read(path, feed):
    _, archive_sha, source_sha = PINS[feed]
    require(hashlib.sha256(path.read_bytes()).hexdigest() == archive_sha)
    with zipfile.ZipFile(path) as z:
        require(z.namelist() == ["raw.json"])
        r = json.loads(z.read("raw.json"))
    require(r["feed"] == feed and r["sha256"] == source_sha
            and r["promotion_count"] == 0 and r["return_verified"] is False
            and r["valid_for_2027"] is False
            and tuple(d["service_date"] for d in r["days"]) == DATES)
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--french-feed", choices=("sncf","fluo_integrated"), required=True)
    for arg in ("french","long","regional","output"):
        p.add_argument("--"+arg, type=Path, required=True)
    a = p.parse_args()
    reports = (read(a.french,a.french_feed),read(a.long,"germany_long"),read(a.regional,"germany_regional"))
    result = replay(*reports,dates=DATES)
    result.update(schema_version=1,service_dates=list(DATES),
                  source_hashes={r["feed"]:r["sha256"] for r in reports},
                  artifacts={r["feed"]:{"id":PINS[r["feed"]][0],"zip_sha256":PINS[r["feed"]][1]} for r in reports},
                  limitations=["Separate weekend sample, not a substitution for uncovered dates.",
                    "Same German editions as prior replay; exact station bindings and four-hour stay.",
                    "180/240 minute exploratory screens; no REC10 admission."])
    a.output.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_GERMAN_WEEKEND_REPLAY",json.dumps({"french":a.french_feed,"rows":summary(result)},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
