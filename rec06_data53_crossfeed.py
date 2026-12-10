"""DATA53: reviewed Sunday evening GTFS source rows; not operating guarantees.

Run 48639797464, artifacts 16451993351 (Swiss) and 16452851768 (SNCF).
Source rows were reproduced with calendar, station identity, boarding/alighting
flags and conservative transfer review. Only the exact six chains are admitted.
Kandersteg is the station endpoint for catalog identity oeschinen, not the lake.
"""
DAY = "2026-12-20"
RUN = 48639797464
FEEDS = {
    "swiss": ("https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020", "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", RUN, 16451993351),
    "sncf": ("https://transport.data.gouv.fr/datasets/horaires-sncf", "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", RUN, 16452851768),
}
ARTIFACT_SHA256 = {"swiss": "cc436c2f6d33284996e6ca5ecb5ce215adeddeb2261c66ec6fa6cebf07467ae2",
                   "sncf": "fc46103a06a4b55ed085bfdf537ed6aec802dc332b1ba87b88b767c4dfa4a9ce"}
STOPS = {
    ("swiss", "ch:1:sloid:7475:0:384658"): ("Kandersteg", "Parentch:1:sloid:7475", "oeschinen"),
    ("swiss", "ch:1:sloid:7483:0:792557"): ("Spiez", "Parentch:1:sloid:7483", "spiez"),
    ("swiss", "ch:1:sloid:7483:0:341164"): ("Spiez", "Parentch:1:sloid:7483", "spiez"),
    ("swiss", "ch:1:sloid:10:4:8"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("swiss", "ch:1:sloid:10:4:7"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("swiss", "ch:1:sloid:10:3:6"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("swiss", "ch:1:sloid:7372:0:156963"): ("Wengen", "Parentch:1:sloid:7372", "wengen"),
    ("swiss", "ch:1:sloid:7384:0:326658"): ("Lauterbrunnen", "Parentch:1:sloid:7384", "lauterbrunnen"),
    ("swiss", "ch:1:sloid:7384:0:556843"): ("Lauterbrunnen", "Parentch:1:sloid:7384", "lauterbrunnen"),
    ("swiss", "ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:7492:0:581416"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:7492:0:460848"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("sncf", "StopPoint:OCETrain TER-85000109"): ("Basel SBB", "StopArea:OCE85000109", "basel"),
    ("sncf", "StopPoint:OCETrain TER-87182063"): ("Mulhouse", "StopArea:OCE87182063", "mulhouse"),
    ("sncf", "StopPoint:OCETrain TER-87182014"): ("Colmar", "StopArea:OCE87182014", "colmar"),
    ("sncf", "StopPoint:OCETrain TER-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("sncf", "StopPoint:OCETGV INOUI-87182063"): ("Mulhouse", "StopArea:OCE87182063", "mulhouse"),
    ("sncf", "StopPoint:OCETGV INOUI-87192039"): ("Metz", "StopArea:OCE87192039", "metz"),
}

# Exact Swiss type 116: rack railway, not a cable car or bus.
# https://opentransportdata.swiss/en/cookbook/timetable-cookbook/gtfs/
RACK_TRIP = ("swiss", ".ojp-93-63.1.TA.142.j27", "93-63-j27-1", "157")


def _capture(feed, service, trip, route, agency, kind, sid, weekdays, origin, dest):
    calendar = ((sid, "20261213", "20271211", weekdays, ()) if feed == "swiss"
                else (sid, None, None, None, (("20261220", "1"),)))
    source, digest, run, artifact = FEEDS[feed]
    return dict(feed=feed, service=service, trip_id=trip, route_id=route,
                agency_id=agency, route_type=kind, calendar=calendar,
                origin=origin, destination=dest, frequency_templates=[],
                source_url=source, feed_sha256=digest, run_id=run, artifact_id=artifact,
                access_method="reviewed_gtfs_rows", service_date=DAY)


CAPTURES = {
    "re4274": _capture("swiss", "RE1 4274", ".ojp-91-1-N.1.TA.159.j27", "91-1-N-j27-1", "33", "106", "TA+w4200", "0000011",
        ("ch:1:sloid:7475:0:384658", 13, "15:14", "0", "0"), ("ch:1:sloid:7483:0:792557", 17, "15:44", "0", "0")),
    "ic978": _capture("swiss", "IC6 978", ".ojp-91-6-H.1.TA.146.j27", "91-6-H-j27-1", "11", "102", "TA+eu200", "0000111",
        ("ch:1:sloid:7483:0:792557", 4, "16:22", "0", "0"), ("ch:1:sloid:10:4:8", 10, "18:00", "0", "0")),
    "re4278": _capture("swiss", "RE1 4278", ".ojp-91-1-N.1.TA.141.j27", "91-1-N-j27-1", "33", "106", "TA+o5l00", "1111101",
        ("ch:1:sloid:7475:0:384658", 13, "17:14", "0", "0"), ("ch:1:sloid:7483:0:792557", 17, "17:44", "0", "0")),
    "ic982": _capture("swiss", "IC6 982", ".ojp-91-6-H.1.TA.139.j27", "91-6-H-j27-1", "11", "102", "TA+ff600", "0000111",
        ("ch:1:sloid:7483:0:792557", 4, "18:22", "0", "0"), ("ch:1:sloid:10:4:7", 10, "20:00", "0", "0")),
    "rack366": _capture("swiss", "WAB 366", ".ojp-93-63.1.TA.142.j27", "93-63-j27-1", "157", "116", "TA+5o", "1111111",
        ("ch:1:sloid:7372:0:156963", 4, "17:11", "0", "0"), ("ch:1:sloid:7384:0:326658", 6, "17:25", "0", "0")),
    "r168": _capture("swiss", "R62 168", ".ojp-91-62.1.TA.39.j27", "91-62-j27-1", "35", "106", "TA", "1111111",
        ("ch:1:sloid:7384:0:556843", 1, "18:01", "0", "0"), ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 5, "18:24", "0", "0")),
    "ic984": _capture("swiss", "IC61 984", ".ojp-91-61-A.1.TA.368.j27", "91-61-A-j27-1", "11", "102", "TA+92e00", "0000111",
        ("ch:1:sloid:7492:0:581416", 1, "18:59", "0", "0"), ("ch:1:sloid:10:3:6", 9, "21:00", "0", "0")),
    "r162": _capture("swiss", "R62 162", ".ojp-91-62.1.TA.59.j27", "91-62-j27-1", "35", "106", "TA", "1111111",
        ("ch:1:sloid:7384:0:556843", 1, "16:31", "0", "0"), ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 5, "16:54", "0", "0")),
    "re4231": _capture("swiss", "RE9 4231", ".ojp-91-9-L.1.TA.14.j27", "91-9-L-j27-1", "33", "106", "TA+9y", "0000001",
        ("ch:1:sloid:7492:0:460848", 1, "17:29", "0", "0"), ("ch:1:sloid:7483:0:341164", 3, "17:48", "0", "0")),
    "ter38m": _capture("sncf", "TER 96238", "OCESN96238F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:1939:20261220", "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", "001244", None,
        ("StopPoint:OCETrain TER-85000109", 0, "18:21", "0", "1"), ("StopPoint:OCETrain TER-87182063", 2, "18:43", "0", "0")),
    "ter38c": _capture("sncf", "TER 96238", "OCESN96238F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:1939:20261220", "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", "001244", None,
        ("StopPoint:OCETrain TER-85000109", 0, "18:21", "0", "1"), ("StopPoint:OCETrain TER-87182014", 3, "19:04", "0", "0")),
    "ter38s": _capture("sncf", "TER 96238", "OCESN96238F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:1939:20261220", "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", "001244", None,
        ("StopPoint:OCETrain TER-85000109", 0, "18:21", "0", "1"), ("StopPoint:OCETrain TER-87212027", 5, "19:39", "1", "0")),
    "ter42": _capture("sncf", "TER 96242", "OCESN96242F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87182063:3:2044:20261220", "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", "000161", None,
        ("StopPoint:OCETrain TER-85000109", 0, "20:21", "0", "1"), ("StopPoint:OCETrain TER-87182063", 2, "20:44", "1", "0")),
    "ter50": _capture("sncf", "TER 96250", "OCESN96250F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:2239:20261220", "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", "000161", None,
        ("StopPoint:OCETrain TER-85000109", 0, "21:21", "0", "1"), ("StopPoint:OCETrain TER-87182014", 3, "22:04", "0", "0")),
    "tgv9896": _capture("sncf", "TGV INOUI 9896", "OCESN9896F1187_F:OUI:FR:Line::19ea029b-6782-421a-8481-7470f5718e47::87751008:82001000:14:2350:20270228", "FR:Line::19ea029b-6782-421a-8481-7470f5718e47:", "1187", "2", "011477", None,
        ("StopPoint:OCETGV INOUI-87182063", 9, "21:12", "0", "0"), ("StopPoint:OCETGV INOUI-87192039", 11, "23:01", "0", "0")),
}
# Published exact stop-pair minimum where retained; other connections
# rely on 20-minute editorial margin, not protected commercial transfer.
CONNECTIONS = {
    ("re4274", "ic978"): ("Spiez", "spiez", 20, None),
    ("re4278", "ic982"): ("Spiez", "spiez", 20, None),
    ("ic978", "ter38m"): ("Basel SBB", "basel", 20, None),
    ("ic978", "ter38c"): ("Basel SBB", "basel", 20, None),
    ("ic978", "ter38s"): ("Basel SBB", "basel", 20, None),
    ("ic982", "ter42"): ("Basel SBB", "basel", 20, None),
    ("ter42", "tgv9896"): ("Mulhouse", "mulhouse", 20, None),
    ("rack366", "r168"): ("Lauterbrunnen", "lauterbrunnen", 20, None),
    ("r168", "ic984"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("ic984", "ter50"): ("Basel SBB", "basel", 20, None),
    ("r162", "re4231"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("re4231", "ic982"): ("Spiez", "spiez", 20, 4),
}
CHAINS = {
    ("oeschinen", "mulhouse"): ("re4274", "ic978", "ter38m"),
    ("oeschinen", "colmar"): ("re4274", "ic978", "ter38c"),
    ("oeschinen", "strasbourg"): ("re4274", "ic978", "ter38s"),
    ("oeschinen", "metz"): ("re4278", "ic982", "ter42", "tgv9896"),
    ("wengen", "colmar"): ("rack366", "r168", "ic984", "ter50"),
    ("lauterbrunnen", "metz"): ("r162", "re4231", "ic982", "ter42", "tgv9896"),
}


def composition_id(origin, destination):
    return f"data53-gtfs-{origin}-{destination}-{DAY}"
