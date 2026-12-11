# DATA54 — Transitous manual batch 2

User-provided ZIP SHA256: fd412de5030c56eb319fd1d35a2567fb60f1b19f3af05e94ee0dbdac49f6fa35. Four responses, 29 itineraries, all consecutive motorized-service gaps >=20 minutes. Query requested minTransferTime=20, date 2026-12-20; requestParameters is empty in responses, so confirm actual timings rather than assuming HTTP settings. Scheduled=true, realTime=false for selected legs. All clocks CET. Transitous https://api.transitous.org/api/v6/plan (https://transitous.org/); attribution to original operators/feeds below. No independent corroboration claimed.

| File / zero-based index | Direction | Station/stop elapsed min | Total min | Local clocks | Service gaps min | Decision |
|---|---|---:|---:|---|---|---|
| belfort_wengen / 6 | Belfort→Wengen | 331 | 336 | 12:10–17:41 | 21/32/35/34 | Faster rail-only same-day sample, late arrival; candidate |
| belfort_wengen / 0 | Belfort→Wengen | 335 | 340 | 07:36–13:11 | 31/22/36/34 | Prioritize: reuse reviewed TER 96209 and Swiss legs |
| wengen_metz / 1 | Wengen→Metz | 440 | 445 | 15:41–23:01 | 36/35/34/21/28 | Fastest same-day rail-only sample; six legs; candidate |
| wengen_metz / 0 | Wengen→Metz | 470 | 475 | 15:11–23:01 | 36/35/33/79 | Five legs; candidate |
| wengen_belfort / 0 | Wengen→Belfort | 394 | 412 | 17:11–23:45 | 36/35/21/82 | Rail + FlixBus, bus stop not Belfort-Ville; candidate |
| lauterbrunnen_belfort / 0 | Lauterbrunnen→Belfort | 344 | 360 | 18:01–23:45 | 35/21/82 | Rail + FlixBus, bus stop not Belfort-Ville; candidate |
| wengen_belfort / 5 | Wengen→Belfort | 644 | 649 | 22:13–08:57 next day | 65/302/21/40 | Overnight connection; do not treat as same-day return |
| lauterbrunnen_belfort / 5 | Lauterbrunnen→Belfort | 566 | 569 | 23:31–08:57 next day | 302/21/40 | Overnight connection; do not treat as same-day return |

The table excludes access/egress from station/stop elapsed but includes transfer walking/waiting. Source locator samples: Belfort 830447 SNCF NeTEx fr_horaires-sncf.netex.zip/sncf_netexfr_20261208_2108.xml:431392327:431392327; TER 96209 same archive :621352677:621352677; IC61 615 Swiss GTFS ch_opentransportdataswiss27.gtfs.zip/stop_times.txt:5960:5966; WAB 361 same archive :393052:393057; Metz TGV 9896 SNCF NeTEx :625932674:625932674; FlixBus N759 eu_flixbus.gtfs.zip/stop_times.txt:245690:245699. For the bus option, preserve actual Mulhouse bus station and Belfort bus stop rather than equating to railway station.

SHA256 per response:
- belfort_wengen.json 7e8752a21c071ac1e1e287b6516122ca1879316565b4b98f0bc7383f451face2
- lauterbrunnen_belfort.json e10e0f07bf390752b58805fa792a4613e083138096f1ce26e1462374be7a3dd4
- wengen_belfort.json b21cbbdd6e627e49d21b14ed32d6c09ce74304d5b1bfa98ce262e5623d2df5e0
- wengen_metz.json 0312747fe7f275f23abcf9b5e3b9cfaf8dddeefb01b603ef96b490a861ec385b

Next: retain original official rows by public service number for 830447/96209 and the two Metz variants. Then bind exact clocks, station IDs, calendar exceptions, route type, boarding/alighting and transfer rules. Bus alternatives require operator source and endpoint-specific review. No new production admission from this batch yet; promotion_count=0. No fare, protected connection, confirmed operations or 2027 validity.
