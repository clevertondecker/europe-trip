"""DATA54: four exact DELFI/Swiss compositions, never an operating guarantee.

DELFI e.V. (www.delfi.de), via www.opendata-oepnv.de, CC BY 4.0.
Original snapshot 2026-12-06; same-feed block and commercial train number
bind the two consecutive trip records at Basel SBB. See the retained
artifact and DATA54 audit. No cross-feed through-service inference.
"""
from rec06_data54_lot3 import (
    DAY, FEEDS as PRIOR_FEEDS, STOPS as PRIOR_STOPS, CAPTURES as PRIOR_CAPTURES,
    CONNECTIONS as PRIOR_CONNECTIONS, RACK_BY_CHAIN as PRIOR_RACK,
)

FEEDS = dict(PRIOR_FEEDS, delfi=(
    "https://mobilitydatabase.org/feeds/gtfs/mdb-3215",
    "f277cab6db83ff8c44602e980a79de434faa459d9cecafafef70c2b9a18aeca1",
    48677475947, 16470636007,
))
ARTIFACT_SHA256 = "1bf8edc0be3838aa37f138d2a56120b68e7512d51c9b293b9ed23e1b2bc7c427"
STOPS = dict(PRIOR_STOPS)
STOPS.update({
    ("delfi", "de:08212:90:2:2"): ("Karlsruhe Hauptbahnhof", "de:08212:90", "karlsruhe"),
    ("delfi", "de:08317:14506:1:1"): ("Offenburg Bahnhof", "de:08317:14506", "offenburg"),
    ("delfi", "de:08317:14506:1:3"): ("Offenburg Bahnhof", "de:08317:14506", "offenburg"),
    ("delfi", "ch:1:sloid:10"): ("Basel SBB", "", "basel"),
    ("delfi", "ch:1:sloid:7492"): ("Interlaken Ost", "", "interlaken_ost"),
})
CAL279 = ("12352", "20261121", "20270331", "0000000", (("20261220", "1"),))
CAL100 = ("11595", "20261121", "20270331", "1111111", ())


def _capture(service, trip, route, agency, cal, block, start, end, origin, dest):
    source, digest, run, artifact = FEEDS["delfi"]
    return dict(feed="delfi", service=service, trip_id=trip, route_id=route,
                agency_id=agency, route_type="101", calendar=cal,
                block_id=block, initial_sequence=start, terminal_sequence=end,
                origin=origin, destination=dest, frequency_templates=[],
                source_url=source, feed_sha256=digest, run_id=run, artifact_id=artifact,
                access_method="reviewed_gtfs_rows", service_date=DAY)


CAPTURES = dict(PRIOR_CAPTURES)
CAPTURES.update({
    "ice279off-de": _capture("ICE 279", "3506040368", "162290_101", "12681", CAL279, "221975", 0, 14,
        ("de:08317:14506:1:1", 11, "12:31", "0", "0"), ("ch:1:sloid:10", 14, "13:47", "0", "0")),
    "ice279kar-de": _capture("ICE 279", "3506040368", "162290_101", "12681", CAL279, "221975", 0, 14,
        ("de:08212:90:2:2", 9, "12:01", "0", "0"), ("ch:1:sloid:10", 14, "13:47", "0", "0")),
    "ice279-ch": _capture("ICE 279", "3506006812", "162244_101", "10785", CAL279, "221975", 0, 7,
        ("ch:1:sloid:10", 0, "13:58", "0", "0"), ("ch:1:sloid:7492", 7, "15:59", "0", "0")),
    "ice100-ch": _capture("ICE 100", "3506006951", "162244_101", "10785", CAL100, "220727", 0, 7,
        ("ch:1:sloid:7492", 0, "16:59", "0", "0"), ("ch:1:sloid:10", 7, "19:00", "0", "0")),
    "ice100-de": _capture("ICE 100", "3506048503", "162309_101", "12681", CAL100, "220727", 0, 15,
        ("ch:1:sloid:10", 0, "19:16", "0", "0"), ("de:08317:14506:1:3", 3, "20:26", "0", "0")),
})
HIGH_SPEED_TRIPS = {
    ("delfi", "3506040368", "162290_101", "12681"),
    ("delfi", "3506006812", "162244_101", "10785"),
    ("delfi", "3506006951", "162244_101", "10785"),
    ("delfi", "3506048503", "162309_101", "12681"),
}
THROUGH = {
    "ice279off": ("ice279off-de", "ice279-ch"),
    "ice279kar": ("ice279kar-de", "ice279-ch"),
    "ice100off": ("ice100-ch", "ice100-de"),
}
CONNECTIONS = dict(PRIOR_CONNECTIONS)
CONNECTIONS.update({
    ("ice279off", "r177"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("ice279kar", "r177"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("r160", "ice100off"): ("Interlaken Ost", "interlaken_ost", 20, 5),
})
CHAINS = {
    ("offenburg", "wengen"): ("ice279off", "r177", "wab379"),
    ("karlsruhe", "lauterbrunnen"): ("ice279kar", "r177"),
    ("lauterbrunnen", "offenburg"): ("r160", "ice100off"),
    ("wengen", "offenburg"): ("wab358", "r160", "ice100off"),
}
ROLES = {key: "base_to_destination" if key[0] in ("offenburg", "karlsruhe") else "destination_to_base"
         for key in CHAINS}
RACK_BY_CHAIN = {
    ("offenburg", "wengen"): PRIOR_RACK["haguenau", "wengen"],
    ("wengen", "offenburg"): PRIOR_RACK["wengen", "haguenau"],
}


def composition_id(origin, destination):
    return f"data54-delfi-gtfs-{origin}-{destination}-{DAY}"
