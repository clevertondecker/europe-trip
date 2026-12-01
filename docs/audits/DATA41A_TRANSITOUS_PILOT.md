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

## Second offline review — reusable dated observations, no new requests

Reopened both original user uploads, checked exact SHA-256 against the hashes above and parsed all 11 returned itineraries (59 transit legs). Local DNS for both api.transitous.org and github.com again returned EAI_AGAIN on Dec 1. GitHub connector remains accessible, but executing automated Transitous calls in Actions still requires coordination under the published policy. No new network collection was performed.

Two pending DATA41A pairs have concrete additional evidence **inside the already captured itineraries**:

| Pair | Sample date / local departure-arrival | Service / elapsed | Evidence relationship | Status |
| --- | --- | --- | --- | --- |
| Baden-Baden → Mulhouse | 2026-12-05 15:35–17:05 | ICE 9580, 90 min | SNCF NeTEx intermediate stop, normal dropoff and not marked cancelled. DATA41A SNCF GTFS candidate for the same date, same named stations and clocks, 90 min. Shared operator origin; no independent confirmation | Candidate for separate admission review; not centre-to-centre |
| Baden-Baden → Kehl | 2026-12-05 08:50–09:17 | RB44 (15890), 27 min | DELFI GTFS transit leg; normal boarding/dropoff and not marked cancelled. Existing DATA41A Dec 5 candidate is a different RB44 departure, 17:51–18:13 (22 min), not a contradiction or exact corroboration | Candidate; not a published minimum or centre-to-centre |

Capture references (zero-based itinerary index): station capture itinerary 0, transit leg ICE 9580, trip ID `20261205_14:02_fr-horaires-sncf_FR:ServiceJourney::SN9580FERRE_13235599`, source `fr_horaires-sncf.netex.zip/sncf_netexfr_20261129_2109.xml:630423709:630423709`; Mulhouse stop ID `fr-horaires-sncf_FR::LMU:aff85880-cb0a-11e8-8bfa-f784c1c7c611:`. Centre capture itinerary 0, transit leg RB44, trip ID `20261205_08:20_de-DELFI_3500760898`, source `de_DELFI.gtfs.zip/stop_times.txt:54462145:54462156`; Kehl stop ID `de-DELFI_de:08317:15011:2:3`.

The observations corroborate plausible train durations, not independent sources, guaranteed operation or complete end-to-end trips. No REC06 rows were changed. Two complete captures still represent only one distinct queried pair; these two extracted observations are not additional completed pilot queries. Do not automatically convert intermediate stops to city-centre destinations (particularly peripheral TGV stations).

## Next manual prototype checks

The [published experimental GET specification](https://skmtc.dev/motis-project/apis/motis-api/docs/api/experimental/one-to-many-intermodal/get) describes `one` as a latitude;longitude pair and `many` as a comma-separated list of such pairs. `street_durations` and `transit_durations` are different arrays ordered by destination. Server availability and limits remain unverified. The following single small manual prototype request uses the coordinates of the stations actually observed in the two captures, matching the previous afternoon Lyon control. Use only if permitted for light prototype testing; do not automate or retry a rejected request. Coordinate automated use with Transitous first. Date is the original test date; if it is no longer in the supported horizon, select a new Saturday and repeat matching plan controls.

```bash
curl -sS -G --max-time 60 \
  'https://api.transitous.org/api/experimental/one-to-many-intermodal' \
  -H 'User-Agent: EuropeTripPrototype/0.1 (+https://github.com/clevertondecker/europe-trip)' \
  --data-urlencode 'one=48.7902;8.190713' \
  --data-urlencode 'many=45.760596;4.859409,47.742691;7.34316,48.57671;7.806908' \
  --data-urlencode 'time=2026-12-05T15:00:00+01:00' \
  --data-urlencode 'transitModes=TRANSIT' \
  --data-urlencode 'preTransitModes=WALK' \
  --data-urlencode 'postTransitModes=WALK' \
  -w '\nHTTP %{http_code}\n' -o transitous-one-to-many.json
```

Order: Lyon Part Dieu, Mulhouse station, Kehl station. This is a station-based experiment, not the future homogeneous centre-to-destination matrix. Compare the Lyon control to 265 min elapsed and 299 min from query time; do not assume which measure the experimental endpoint uses until the actual response is examined. No returned values or endpoint availability claimed.

For the next detailed prototype, use Colmar (48.0794,7.3585, catalog) → Riquewihr (48.16672,7.29707, attractions catalog), same date at 08:00 local. This tests regional bus and final access. For future homogeneous queries, explicitly agree on allowed surface modes (the broad TRANSIT enum also permits air travel and other modes), walking parameters, departure/arrival metric and endpoint scope. The existing validator is deliberately conservative for modes not yet encountered; assess documented AERIAL_LIFT with real Swiss captures before expanding it. No need for permanent code or a new schema before observing those responses.

Policy rechecked: https://transitous.org/api/ — light prototype testing permitted, automated use and high volumes require community coordination, and source licensing/attribution requirements apply. A small manual experiment is not authorization for a bulk workflow. Source attribution: https://transitous.org/sources/ and https://www.openstreetmap.org/copyright.

## Third capture — successful one-to-many prototype (2026-12-01)

User pasted the following response after the manual request above. HTTP status, headers and exact request echo were not provided; mapping assumes the preceding command's ordered coordinates and parameters. Source: user-provided response, not a new request by the assistant.

```json
{"street_durations":[{},{},{}],"transit_durations":[[{"duration":1.806E4,"transfers":0}],[{"duration":7.68E3,"transfers":0}],[{"duration":1.176E4,"transfers":0},{"duration":5.16E3,"transfers":1}]]}
```

| Destination in request order | Returned transit seconds / transfers | Minutes |
| --- | --- | --- |
| Lyon Part Dieu | 18060 / 0 | 301 |
| Mulhouse station | 7680 / 0 | 128 |
| Kehl station | 11760 / 0; 5160 / 1 | 196; 86 |

Three of three requested destinations have a nonempty transit Pareto set, with four alternatives total. The three empty street objects mean no direct street result returned under the query settings, not that walking access to stations is impossible. Per the [MOTIS response documentation](https://skmtc.dev/motis-project/apis/motis-api/docs/api/experimental/one-to-many-intermodal/get), destination order is significant. The response does not independently identify endpoints, individual modes, services, source feeds or timings of legs.

Lyon control: 301 min versus detailed plan 299 min from 15:00 query to arrival (2 min difference), versus 265 min elapsed (36 min difference), versus rail leg 263 min (38 min difference). This supports the hypothesis that aggregate duration is measured relative to query time, including waiting; it does not prove identical path, timing semantics or reason for the residual difference. Mulhouse 128 min vs prior 90 min rail sample is also consistent with initial wait/access; Kehl options cannot be reconciled with the morning sample or different later GTFS departure without a matched detailed query. Do not label these aggregate numbers published railway minima, exact service durations or independently corroborated itinerary evidence.

**Pilot finding:** detailed plan and experimental one-to-many are both accessible in the user's environment; one batch returned three distinct pairs, of which only Lyon has a directly matched detailed query. All three remain experimental, zero new REC06 admissions. This is a meaningful capability test, not 3/3 verified itineraries or a catalog-wide coverage measure.

Next: compare Mulhouse and Kehl using /api/v6/plan with the same origin, destination coordinates, date, time, and modes as the batch. Include a detailed Colmar–Riquewihr control to validate regional bus/last mile. For a later homogeneous matrix, use city-centre or specific attraction endpoints, explicitly restrict modes to surface public transport (including aerial lift where relevant), fix query date/time, and verify actual batch-size limits and usage permission. The potential 34 requests per time sample for all 34 bases remains conditional on at least 59 supported destinations per batch, and is not a measured throughput gain. No automated network collection or production changes.
