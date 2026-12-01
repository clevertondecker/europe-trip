# DATA40C review — 2026-12-01

The full-catalog projection on `e18d867` measured 832/2006 assessed and
863/2006 documented, 24/59 for each target base. Full CI failed on the
historical REC11E assertion because Annecy–Freiburg enters the 11-destination
basket. Freeze REC11E against the post-REC11E DATA40A snapshot; maintain
DATA40C live preservation and exact delta checks.

## Corrections

* Reobserved five published short-connection minima on the SNCF 2026-12-02
  tables and retained a distinct alternative with at least 15 minutes
  at each connection. Annecy–Lausanne and Le Mans–Annecy reobserved on Dec 2,
  previous Dec 1 samples retained in the manifest.
* Retain 39 published interstation options as indicative only. Official SNCF
  guide times are approximate; 30-minute slack and 15-minute station wait
  are editorial. Eurostar continental routes recommend arriving 20 minutes
  before departure, ready to board 10 minutes before in Paris Nord;
  editorial slack for those options is 60 minutes. Tests reject smaller slack.
* Coach duration, line and terminals reobserved. Raw GTFS replay confirmed
  agency_timezone UTC and published local clocks (+01:00 on Dec 2). No
  independent confirmation of operation or promotion to dated service.
* The advisory replay fetches date-specific published tables and saves HTML
  artifacts plus digest and selected observations. It replays direct GTFS
  records only against the same feed digest, trip, calendar, station IDs,
  clock times and public access. A failed replay or changed date is
  inconclusive, not confirmation or evidence of non-operation.
* Source rechecks are separate from CI arithmetic; external page access
  and mutable dates may block replay. No automated admission, no policy
  change, no return, price, actual operation or 2027 claim.

## Short connections

| Pair | Published minimum | Shortest wait | Alternative | Shortest alternative wait |
|---|---:|---:|---:|---:|
| Annecy–Lausanne | 142 | 14 | 169 | 32 |
| Angers–Saint-Malo | 153 | 9 | 181 | 35 |
| Le Mans–Saint-Malo | 112 | 10 | 118 | 18 |
| Rennes–Saumur | 136 | 12 | 141 | 26 |
| Le Mans–Dinan | 141 | 6 | 183 | 15 |

Full source URLs, legs and notes in the manifest. The alternatives are not
additional directional pairs or replacements for the documented minima.

## Reproduction results

Runs 46655804236 and 46655941800 reproduced 6/6 SNCF and 3/3 FlixBus exact raw rows, with the original feed digests. All 3 coach local clocks agree after UTC conversion. First source-page replay reproduced 9/62 pages and received HTTP 403 for 53; the second received HTTP 403 for all 62. Those are access failures, not evidence mismatches. Run IDs, per-pair outcomes and artifact IDs/digests are retained in the manifest. Further manual source verification remains necessary for unreplicated tables. The workflow exit success means it produced a report, not that every page was verified.

Additional manual rechecks on Dec 1 reproduced 18 SNCF table pairs (including the short-transfer alternatives); 26/62 distinct page-based pairs are reobserved across manual and automated checks. The remaining 36 still require external re-observation in this review. This is a separate reproducibility count, not a change in the 71-pair projection.
