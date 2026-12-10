"""DATA54 lot 3: exact active original GTFS rows, not routed guarantees."""
DAY = "2026-12-20"
FEEDS = {
    "germany_regional": ("https://mobilitydatabase.org/feeds/gtfs/mdb-1089", "5b8c8d3a9a93b55748a257f4ef74f567cb4213ba638ba2122ed066c630be99e3", 48675150727, 16469681027),
    "sncf": ("https://transport.data.gouv.fr/datasets/horaires-sncf", "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", 48673607656, 16468527565),
    "swiss": ("https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020", "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", 48673607656, 16469137371),
}
ARTIFACT_SHA256 = {
    "germany_regional": "94cb9a80e47e3c1b2143945dc68fd14e7dc7b28913e02bc82bed4e8e135f2e11",
    "sncf": "d12a8fde8418aec7647c480881ab018b5a3754124e5000bd74664b756b5063c8",
    "swiss": "42cada5f0d95fefc472f33e2259408912379aa1fb8184cacab96ff3149669de9",
}
STOPS = {
    ("germany_regional", "523j"): ("Kehl", "1clt", "kehl"),
    ("germany_regional", "8sir"): ("Strasbourg", "83sy", "strasbourg"),
    ("sncf", "StopPoint:OCEOUIGO-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("sncf", "StopPoint:OCEOUIGO-87182063"): ("Mulhouse", "StopArea:OCE87182063", "mulhouse"),
    ("sncf", "StopPoint:OCETGV INOUI-87191007"): ("Thionville", "StopArea:OCE87191007", "thionville"),
    ("sncf", "StopPoint:OCETGV INOUI-87182063"): ("Mulhouse", "StopArea:OCE87182063", "mulhouse"),
    ("swiss", "ch:1:sloid:7372:0:667002"): ("Wengen", "Parentch:1:sloid:7372", "wengen"),
    ("sncf", "StopPoint:OCETrain TER-87213058"): ("Haguenau", "StopArea:OCE87213058", "haguenau"),
    ("sncf", "StopPoint:OCETrain TER-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("sncf", "StopPoint:OCETrain TER-87182063"): ("Mulhouse", "StopArea:OCE87182063", "mulhouse"),
    ("sncf", "StopPoint:OCETGV INOUI-87212225"): ("Saverne", "StopArea:OCE87212225", "saverne"),
    ("sncf", "StopPoint:OCETGV INOUI-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("sncf", "StopPoint:OCELyria-87182063"): ("Mulhouse", "StopArea:OCE87182063", "mulhouse"),
    ("sncf", "StopPoint:OCELyria-85000109"): ("Basel SBB", "StopArea:OCE85000109", "basel"),
    ("sncf", "StopPoint:OCELyria-87713040"): ("Dijon", "StopArea:OCE87713040", "dijon"),
    ("sncf", "StopPoint:OCETrain TER-85000109"): ("Basel SBB", "StopArea:OCE85000109", "basel"),
    ("sncf", "StopPoint:OCETrain TER-87212225"): ("Saverne", "StopArea:OCE87212225", "saverne"),
    ("swiss", "ch:1:sloid:10:2:4"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("swiss", "ch:1:sloid:7492:0:581416"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:10:3:6"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("swiss", "ch:1:sloid:7492:0:460848"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A"): ("Interlaken Ost", "Parentch:1:sloid:7492", "interlaken_ost"),
    ("swiss", "ch:1:sloid:7384:0:556843"): ("Lauterbrunnen", "Parentch:1:sloid:7384", "lauterbrunnen"),
    ("swiss", "ch:1:sloid:7384:0:326658"): ("Lauterbrunnen", "Parentch:1:sloid:7384", "lauterbrunnen"),
    ("swiss", "ch:1:sloid:7372:0:185358"): ("Wengen", "Parentch:1:sloid:7372", "wengen"),
    ("swiss", "ch:1:sloid:7372:0:156963"): ("Wengen", "Parentch:1:sloid:7372", "wengen"),
    ("swiss", "ch:1:sloid:10:5:10"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
}


def _capture(feed, service, trip, route, agency, kind, calendar, origin, destination):
    source, digest, run, artifact = FEEDS[feed]
    return dict(feed=feed, service=service, trip_id=trip, route_id=route,
                agency_id=agency, route_type=kind, calendar=calendar,
                origin=origin, destination=destination, frequency_templates=[],
                source_url=source, feed_sha256=digest, run_id=run, artifact_id=artifact,
                access_method="reviewed_gtfs_rows", service_date=DAY)


CAPTURES = {
    # Empty pickup/dropoff in the retained German GTFS means regular service
    # (GTFS default 0), normalized only for these two endpoint fields.
    "rs4": _capture("germany_regional", "RS4", "f2g3", "ig", "4d", "2",
        ("18s", "20261218", "20261220", "0000111", ()),
        ("523j", 0, "12:54", "0", "1"), ("8sir", 3, "13:04", "1", "0")),
    "ouigo7701": _capture("sncf", "OUIGO 7701", "OCESN7701F1187_F:OGO:FR:Line::1742229F-2537-44C3-AECF-56329802E847::87212027:87751008:10:1949:20270502",
        "FR:Line::1742229F-2537-44C3-AECF-56329802E847:", "1187", "2", ("004797", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCEOUIGO-87212027", 0, "13:37", "0", "1"), ("StopPoint:OCEOUIGO-87182063", 2, "14:33", "0", "0")),
    "tgv9879": _capture("sncf", "TGV INOUI 9879", "OCESN9879F1187_F:OUI:FR:Line::4FA25873-A63A-4A2D-B62F-EF950E45D8A9::82001000:87773002:13:1903:20270228", "FR:Line::4FA25873-A63A-4A2D-B62F-EF950E45D8A9:", "1187", "2", ("011454", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETGV INOUI-87191007", 1, "11:43", "0", "0"), ("StopPoint:OCETGV INOUI-87182063", 4, "13:54", "0", "0")),
    "lyria9213m": _capture("sncf", "TGV Lyria 9213", "OCESN9213F1187_F:LYR:FR:Line::68841c81-3ddf-4568-b525-6e7110d66727::87686006:85030007:5:1626:20270303", "FR:Line::68841c81-3ddf-4568-b525-6e7110d66727:", "1187", "2", ("010920", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCELyria-87182063", 2, "15:05", "0", "0"), ("StopPoint:OCELyria-85000109", 3, "15:26", "1", "0")),
    "wab387": _capture("swiss", "WAB 387", ".ojp-93-63.1.TA.55.j27", "93-63-j27-1", "157", "116", ("TA+5x", "20261213", "20271211", "1111111", ()),
        ("ch:1:sloid:7384:0:326658", 1, "19:30", "0", "0"), ("ch:1:sloid:7372:0:667002", 3, "19:41", "0", "0")),
    "h832943": _capture("sncf", "TER 832943", "OCESN832943F1187_F:TER:FR:Line::3849d1e2-7f65-45ab-8a4e-d53d608086c1::87213256:87212027:8:1129:20270530", "FR:Line::3849d1e2-7f65-45ab-8a4e-d53d608086c1:", "1187", "2", ("002392", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETrain TER-87213058", 5, "11:04", "0", "0"), ("StopPoint:OCETrain TER-87212027", 7, "11:29", "1", "0")),
    "ter96219": _capture("sncf", "TER 96219", "OCESN96219F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:87182139:5:1300:20261220", "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", ("001244", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETrain TER-87212027", 0, "11:51", "0", "1"), ("StopPoint:OCETrain TER-87182063", 3, "12:44", "0", "0")),
    "tgv2587": _capture("sncf", "TGV INOUI 2587", "OCESN2587F1187_F:OUI:FR:Line::7B49D18D-9775-42E3-9A17-CD0356432A4F::87113001:87212027:7:1114:20270523", "FR:Line::7B49D18D-9775-42E3-9A17-CD0356432A4F:", "1187", "2", ("001527", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETGV INOUI-87212225", 5, "10:51", "0", "0"), ("StopPoint:OCETGV INOUI-87212027", 6, "11:14", "1", "0")),
    "ter20101": _capture("sncf", "TER 20101", "OCESN20101F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::87212027:87182063:4:1238:20261220", "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", ("001244", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETrain TER-87212027", 0, "11:42", "0", "1"), ("StopPoint:OCETrain TER-87182063", 3, "12:38", "1", "0")),
    "lyria9211": _capture("sncf", "TGV Lyria 9211", "OCESN9211F1187_F:LYR:FR:Line::68841c81-3ddf-4568-b525-6e7110d66727::87686006:85030007:5:1426:20270228", "FR:Line::68841c81-3ddf-4568-b525-6e7110d66727:", "1187", "2", ("010915", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCELyria-87182063", 2, "13:05", "0", "0"), ("StopPoint:OCELyria-85000109", 3, "13:26", "1", "0")),
    "lyria9213d": _capture("sncf", "TGV Lyria 9213", "OCESN9213F1187_F:LYR:FR:Line::68841c81-3ddf-4568-b525-6e7110d66727::87686006:85030007:5:1626:20270303", "FR:Line::68841c81-3ddf-4568-b525-6e7110d66727:", "1187", "2", ("010920", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCELyria-87713040", 1, "14:01", "0", "0"), ("StopPoint:OCELyria-85000109", 3, "15:26", "1", "0")),
    "ter96248": _capture("sncf", "TER 96248", "OCESN96248F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:2109:20261220", "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "1187", "2", ("000161", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETrain TER-85000109", 0, "19:51", "0", "1"), ("StopPoint:OCETrain TER-87212027", 5, "21:09", "1", "0")),
    "ter830570": _capture("sncf", "TER 830570", "OCESN830570F1187_F:TER:FR:Line::EB0A92AC-D640-4DFC-B422-FD8B63EAC402::87212027:87213058:9:2223:20270530", "FR:Line::EB0A92AC-D640-4DFC-B422-FD8B63EAC402:", "1187", "2", ("005123", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETrain TER-87212027", 0, "21:46", "0", "1"), ("StopPoint:OCETrain TER-87213058", 8, "22:23", "1", "0")),
    "ter832056": _capture("sncf", "TER 832056", "OCESN832056F1187_F:TER:FR:Line::04343a9d-34d6-4020-b500-2501e4609400::87214056:87212225:21:2238:20270530", "FR:Line::04343a9d-34d6-4020-b500-2501e4609400:", "1187", "2", ("005082", None, None, None, (("20261220", "1"),)),
        ("StopPoint:OCETrain TER-87212027", 10, "21:54", "0", "0"), ("StopPoint:OCETrain TER-87212225", 20, "22:38", "1", "0")),
    "ice279": _capture("swiss", "ICE 279", ".ojp-91-3-Y.1.TA.8.j27", "91-3-Y-j27-1", "11", "102", ("TA+w6", "20261213", "20271211", "1111100", (("20261220", "1"),)),
        ("ch:1:sloid:10:2:4", 2, "13:58", "0", "0"), ("ch:1:sloid:7492:0:581416", 10, "15:59", "0", "0")),
    "ic977": _capture("swiss", "IC61 977", ".ojp-91-61-A.1.TA.126.j27", "91-61-A-j27-1", "11", "102", ("TA+tE", "20261213", "20271211", "0000111", ()),
        ("ch:1:sloid:10:3:6", 1, "15:58", "0", "0"), ("ch:1:sloid:7492:0:460848", 9, "17:59", "0", "0")),
    "r177": _capture("swiss", "R62 177", ".ojp-91-62.1.TA.30.j27", "91-62-j27-1", "35", "106", ("TA", "20261213", "20271211", "1111111", ()),
        ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 1, "16:34", "0", "0"), ("ch:1:sloid:7384:0:556843", 5, "16:56", "0", "0")),
    "r185": _capture("swiss", "R62 185", ".ojp-91-62.1.TA.17.j27", "91-62-j27-1", "35", "106", ("TA", "20261213", "20271211", "1111111", ()),
        ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 1, "18:34", "0", "0"), ("ch:1:sloid:7384:0:556843", 5, "18:56", "0", "0")),
    "wab379": _capture("swiss", "WAB 379", ".ojp-93-63.1.TA.61.j27", "93-63-j27-1", "157", "116", ("TA+rh", "20261213", "20271211", "1111111", ()),
        ("ch:1:sloid:7384:0:326658", 1, "17:30", "0", "0"), ("ch:1:sloid:7372:0:185358", 3, "17:41", "0", "0")),
    "wab358": _capture("swiss", "WAB 358", ".ojp-93-63.1.TA.152.j27", "93-63-j27-1", "157", "116", ("TA+5o", "20261213", "20271211", "1111111", ()),
        ("ch:1:sloid:7372:0:156963", 4, "15:11", "0", "0"), ("ch:1:sloid:7384:0:326658", 6, "15:25", "0", "0")),
    "r160": _capture("swiss", "R62 160", ".ojp-91-62.1.TA.54.j27", "91-62-j27-1", "35", "106", ("TA", "20261213", "20271211", "1111111", ()),
        ("ch:1:sloid:7384:0:556843", 1, "16:01", "0", "0"), ("ch:1:sloid:7492_gen:ch:1:sloid:7492:0:94927_pf:2A", 5, "16:24", "0", "0")),
    "ice100": _capture("swiss", "ICE 100", ".ojp-91-3-Y.1.TA.34.j27", "91-3-Y-j27-1", "11", "102", ("TA+oA", "20261213", "20271211", "0000111", ()),
        ("ch:1:sloid:7492:0:581416", 1, "16:59", "0", "0"), ("ch:1:sloid:10:5:10", 9, "19:00", "0", "0")),
}
CONNECTIONS = {
    # Strasbourg main station: German parent 83sy at 48.58534,7.734067;
    # SNCF parent OCE87212027 at 48.58511,7.733882. Same physical main
    # station, ~29 m between parent coordinates, no retained prohibition.
    ("rs4", "ouigo7701"): ("Strasbourg", "strasbourg", 20, None),
    ("ouigo7701", "lyria9213m"): ("Mulhouse", "mulhouse", 20, None),
    ("tgv9879", "lyria9213m"): ("Mulhouse", "mulhouse", 20, None),
    ("lyria9213m", "ic977"): ("Basel SBB", "basel", 20, None),
    ("r185", "wab387"): ("Lauterbrunnen", "lauterbrunnen", 20, None),
    ("h832943", "ter96219"): ("Strasbourg", "strasbourg", 20, None),
    ("ter96219", "lyria9211"): ("Mulhouse", "mulhouse", 20, None),
    ("lyria9211", "ice279"): ("Basel SBB", "basel", 20, None),
    ("ice279", "r177"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("r177", "wab379"): ("Lauterbrunnen", "lauterbrunnen", 20, None),
    ("tgv2587", "ter20101"): ("Strasbourg", "strasbourg", 20, None),
    ("ter20101", "lyria9211"): ("Mulhouse", "mulhouse", 20, None),
    ("lyria9213d", "ic977"): ("Basel SBB", "basel", 20, None),
    ("ic977", "r185"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("r160", "ice100"): ("Interlaken Ost", "interlaken_ost", 20, 5),
    ("ice100", "ter96248"): ("Basel SBB", "basel", 20, None),
    ("ter96248", "ter830570"): ("Strasbourg", "strasbourg", 20, None),
    ("wab358", "r160"): ("Lauterbrunnen", "lauterbrunnen", 20, None),
    ("ter96248", "ter832056"): ("Strasbourg", "strasbourg", 20, None),
}
CHAINS = {
    ("kehl", "lauterbrunnen"): ("rs4", "ouigo7701", "lyria9213m", "ic977", "r185"),
    ("kehl", "wengen"): ("rs4", "ouigo7701", "lyria9213m", "ic977", "r185", "wab387"),
    ("thionville", "lauterbrunnen"): ("tgv9879", "lyria9213m", "ic977", "r185"),
    ("thionville", "wengen"): ("tgv9879", "lyria9213m", "ic977", "r185", "wab387"),
    ("haguenau", "lauterbrunnen"): ("h832943", "ter96219", "lyria9211", "ice279", "r177"),
    ("haguenau", "wengen"): ("h832943", "ter96219", "lyria9211", "ice279", "r177", "wab379"),
    ("saverne", "lauterbrunnen"): ("tgv2587", "ter20101", "lyria9211", "ice279", "r177"),
    ("saverne", "wengen"): ("tgv2587", "ter20101", "lyria9211", "ice279", "r177", "wab379"),
    ("dijon", "lauterbrunnen"): ("lyria9213d", "ic977", "r185"),
    ("lauterbrunnen", "haguenau"): ("r160", "ice100", "ter96248", "ter830570"),
    ("wengen", "haguenau"): ("wab358", "r160", "ice100", "ter96248", "ter830570"),
    ("lauterbrunnen", "saverne"): ("r160", "ice100", "ter96248", "ter832056"),
    ("wengen", "saverne"): ("wab358", "r160", "ice100", "ter96248", "ter832056"),
}
ROLES = {
    ("kehl", "lauterbrunnen"): "base_to_destination",
    ("kehl", "wengen"): "base_to_destination",
    ("thionville", "lauterbrunnen"): "base_to_destination",
    ("thionville", "wengen"): "base_to_destination",
    ("haguenau", "lauterbrunnen"): "base_to_destination",
    ("haguenau", "wengen"): "base_to_destination",
    ("saverne", "lauterbrunnen"): "base_to_destination",
    ("saverne", "wengen"): "base_to_destination",
    ("dijon", "lauterbrunnen"): "base_to_destination",
    ("lauterbrunnen", "haguenau"): "destination_to_base",
    ("wengen", "haguenau"): "destination_to_base",
    ("lauterbrunnen", "saverne"): "destination_to_base",
    ("wengen", "saverne"): "destination_to_base",
}
# Type 116 allowed only for these exact reviewed rack-rail trips.
RACK_BY_CHAIN = {
    ("kehl", "wengen"): ("swiss", ".ojp-93-63.1.TA.55.j27", "93-63-j27-1", "157"),
    ("thionville", "wengen"): ("swiss", ".ojp-93-63.1.TA.55.j27", "93-63-j27-1", "157"),
    ("haguenau", "wengen"): ("swiss", ".ojp-93-63.1.TA.61.j27", "93-63-j27-1", "157"),
    ("saverne", "wengen"): ("swiss", ".ojp-93-63.1.TA.61.j27", "93-63-j27-1", "157"),
    ("wengen", "haguenau"): ("swiss", ".ojp-93-63.1.TA.152.j27", "93-63-j27-1", "157"),
    ("wengen", "saverne"): ("swiss", ".ojp-93-63.1.TA.152.j27", "93-63-j27-1", "157"),
}


def composition_id(origin, destination):
    return f"data54-lot3-gtfs-{origin}-{destination}-{DAY}"
