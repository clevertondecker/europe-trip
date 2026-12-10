"""DATA54 outbound Sunday examples from exact retained French and Swiss rows.

Only gaps in the live expanded audit were admitted; no replacement of
previously classified Strasbourg, Mulhouse or Colmar outbound references.
"""
DAY = "2026-12-20"
RUN = 48669142501
FEEDS = {
    "sncf": ("https://transport.data.gouv.fr/datasets/horaires-sncf",
             "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", RUN, 16466706722),
    "swiss": ("https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020",
              "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", RUN, 16464944404),
}
ARTIFACT_SHA256 = {
    "sncf": "9c326f3b58ffe92650be779342d2cf63eb4c0583d602ddcb56a708b5eeb4ab8f",
    "swiss": "d5aa637235cd6638b9a383de05b204a07fae370629b2424f6e509189afec2c62",
}
STOPS = {
    ("sncf", "StopPoint:OCETrain TER-87214056"): ("Sélestat", "StopArea:OCE87214056", "selestat"),
    ("sncf", "StopPoint:OCETrain TER-87182139"): ("Saint-Louis", "StopArea:OCE87182139", "saint_louis"),
    ("sncf", "StopPoint:OCETrain TER-85000109"): ("Basel SBB", "StopArea:OCE85000109", "basel"),
    ("swiss", "ch:1:sloid:10:5:10"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("swiss", "ch:1:sloid:7492:0:581416"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:7384:0:556843"): ("Lauterbrunnen", "Parentch:1:sloid:7384", "lauterbrunnen"),
    ("swiss", "ch:1:sloid:7384:0:326658"): ("Lauterbrunnen", "Parentch:1:sloid:7384", "lauterbrunnen"),
    ("swiss", "ch:1:sloid:7372:0:185358"): ("Wengen", "Parentch:1:sloid:7372", "wengen"),
}
RACK_TRIP = ("swiss", ".ojp-93-63.1.TA.66.j27", "93-63-j27-1", "157")


def _capture(feed, service, trip, route, agency, kind, calendar, origin, destination):
    source, digest, run, artifact = FEEDS[feed]
    return dict(feed=feed, service=service, trip_id=trip, route_id=route,
                agency_id=agency, route_type=kind, calendar=calendar,
                origin=origin, destination=destination, frequency_templates=[],
                source_url=source, feed_sha256=digest, run_id=run, artifact_id=artifact,
                access_method="reviewed_gtfs_rows", service_date=DAY)


def _ter(origin):
    return _capture("sncf", "TER 96209",
        "OCESN96209F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:85000109:6:908:20261220",
        "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2",
        ("001244", None, None, None, (("20261220", "1"),)),
        origin, ("StopPoint:OCETrain TER-85000109", 5, "09:08", "1", "0"))


CAPTURES = {
    "ter_selestat": _ter(("StopPoint:OCETrain TER-87214056", 1, "08:11", "0", "0")),
    "ter_saint_louis": _ter(("StopPoint:OCETrain TER-87182139", 4, "09:01", "0", "0")),
    # Normally weekday-only, but exact positive Sunday exception is retained.
    "ic615": _capture("swiss", "IC61 615", ".ojp-91-61-A.1.TA.61.j27",
        "91-61-A-j27-1", "11", "102",
        ("TA+bso00", "20261213", "20271211", "1111100", (("20261220", "1"),)),
        ("ch:1:sloid:10:5:10", 1, "09:30", "0", "0"),
        ("ch:1:sloid:7492:0:581416", 8, "11:28", "0", "0")),
    "r159": _capture("swiss", "R62 159", ".ojp-91-62.1.TA.15.j27",
        "91-62-j27-1", "35", "106", ("TA", "20261213", "20271211", "1111111", ()),
        ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 1, "12:04", "0", "0"),
        ("ch:1:sloid:7384:0:556843", 5, "12:26", "0", "0")),
    # The alternate .49 trip has a negative Sunday exception; use .66 only.
    "wab361": _capture("swiss", "WAB 361", ".ojp-93-63.1.TA.66.j27",
        "93-63-j27-1", "157", "116", ("TA+5o", "20261213", "20271211", "1111111", ()),
        ("ch:1:sloid:7384:0:326658", 1, "13:00", "0", "0"),
        ("ch:1:sloid:7372:0:185358", 3, "13:11", "0", "0")),
}
CONNECTIONS = {
    ("ter_selestat", "ic615"): ("Basel SBB", "basel", 20, None),
    ("ter_saint_louis", "ic615"): ("Basel SBB", "basel", 20, None),
    ("ic615", "r159"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("r159", "wab361"): ("Lauterbrunnen", "lauterbrunnen", 20, None),
}
CHAINS = {
    ("selestat", "lauterbrunnen"): ("ter_selestat", "ic615", "r159"),
    ("selestat", "wengen"): ("ter_selestat", "ic615", "r159", "wab361"),
    ("saint_louis", "wengen"): ("ter_saint_louis", "ic615", "r159", "wab361"),
}


def composition_id(origin, destination):
    return f"data54-outbound-gtfs-{origin}-{destination}-{DAY}"
