# DATA41A — Transitous pilot, first offline increment

The proposal in #316 is now being tested through an isolated offline helper. No runtime integration, automated network traffic, provider abstraction, schema change, admission, or production matrix. Existing REC06/10/11 and historical evidence are unchanged.

## Actual user-provided captures (2026-12-01)

Both were supplied by the user after manually calling the production /api/v6/plan endpoint. Request metadata below comes from the commands in the conversation, not an echoed request (both responses contained empty requestParameters). Raw captures are retained in the conversation, not republished in this repository. SHA-256 refers to exact uploaded bytes, not a provider-signed record.

| Scope | Query (local, 2026-12-05) | Origin | Destination | Returned alternatives | Transport legs | Shortest returned elapsed | Earliest arrival from query |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| centre_to_destination | 08:00 +01:00 | 48.7606,8.2398 | 45.764,4.8357 | 6 | 38 | 380 min | 419 min |
| station_to_station | 15:00 +01:00 | 48.7902,8.190713 | 45.760596,4.859409 | 5 | 21 | 265 min | 299 min |

Capture hashes: centre `a609bf36bc35516ecd325c10ee91451345da242689770ff342bf194775c2d11b`; station `6565b24e363f55eecf5caffe92783361c589c8568fc7a74fb2dcc1376fce19f4`.

Station control: ICE 9580, 15:35–19:58 local, 263 minutes, no transfer, one minute of walking before and after; source field identifies SNCF NeTEx `sncf_netexfr_20261129_2109.xml`. Existing REC06 has the same service number, clocks and duration on December 2, not December 5. Shared operator provenance and different sample date: consistency, not independent exact-date corroboration. No prices or 2027 operation confirmed.

Only one distinct pair tested so far. Centre and station captures are not comparable, and neither shortest returned duration is a published minimum. Query-to-arrival includes pre-departure wait. An explicit 180-minute post-query departure window is used for the exploratory report; it is not the API's search horizon. Retain and mark returned alternatives outside the window rather than pretending the response is exhaustive.

## Offline usage

```bash
python -m tools.transitous_pilot transitous-pilot.json \
  --base-id baden_baden --destination-id lyon \
  --origin 48.7606,8.2398 --destination 45.764,4.8357 \
  --query-time 2026-12-05T08:00:00+01:00 \
  --scope centre_to_destination --window-minutes 180 > report.json
python -m unittest discover -s tests -p test_transitous_pilot.py
```

The helper inspects a local capture, checks endpoint coordinates, offset-aware times, durations, leg continuity, supported modes, stop IDs, scheduled/cancelled state, ordinary boarding/alighting and transport provenance. Unknown or incomplete alternatives are reported, not silently admitted. It retains distinct shortest elapsed and earliest-arrival metrics; no aggregate recommendation. The ordinary boarding and mode checks are conservative pilot choices based on observed responses, not final production eligibility rules. Unit fixtures are synthetic and must not be confused with actual captures.

## Next gate

Remaining 11 distinct pilot pairs and one-to-many capability not tested. Direct DNS for api.transitous.org and github.com failed in the assistant's local environment on Dec 1. No automated requests made. The [Transitous API usage policy](https://transitous.org/api/) requests coordination for automated requests, and requires open-source licensing, contact User-Agent and source attribution. Before an automated pilot or larger batch, clarify allowed use with community, licensing and retention; do not use staging/internal servers or bypass restrictions. Source attribution: [Transitous sources](https://transitous.org/sources/), [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

If allowed and real responses prove suitable, test the remaining representative pairs and one-to-many with a small sample. Only then decide whether a homogeneous snapshot of all 374 priority pairs is useful. No runtime API dependency, no second provider by default.
