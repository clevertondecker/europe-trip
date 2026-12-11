"""DATA55 final reviewed chains. Fixed Sunday sample; no general routing admission."""
from copy import deepcopy
from datetime import date, time
import rec06_data52_crossfeed as rail
import rec06_data52_multimodal as multi
import rec06_data55_regional as regional

DAY = "2026-12-20"
CHECKED = "2026-12-10"
FEEDS = {
    "fluo": ("https://transport.data.gouv.fr/resources/83634", "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", 48691506427, 16477525412),
    "sncf": ("https://transport.data.gouv.fr/datasets/horaires-sncf", "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", 48691506427, 16476803086),
    "swiss": ("https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020", "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", 48691506427, 16475479224),
    "lu": ("https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", 48691506427, 16477022510),
}
STOPS = {
    ("fluo", "SNCF:OCETrainTER87214056"): ("Sélestat", "ST:8637", "selestat"),
    ("fluo", "SNCF:OCETrainTER85000109"): ("Basel SBB", "ST:166742", "basel"),
    ("swiss", "ch:1:sloid:10:4:8"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("swiss", "ch:1:sloid:7483:0:954324"): ("Spiez", "Parentch:1:sloid:7483", "spiez"),
    ("swiss", "ch:1:sloid:7483_gen:ch:1:sloid:7483:0:954324_pf:3E-H"): ("Spiez", "Parentch:1:sloid:7483", "spiez"),
    ("swiss", "ch:1:sloid:7475:0:362446"): ("Kandersteg", "Parentch:1:sloid:7475", "oeschinen"),
    ("fluo", "SNCF:OCETrainTER87212225"): ("Saverne", "ST:28337", "saverne"),
    ("swiss", "ch:1:sloid:10:3:6"): ("Basel SBB", "Parentch:1:sloid:10", "basel"),
    ("fluo", "CG68:575"): ("RIQUEWIHR - Poste", "ST:13580", "riquewihr"),
    ("fluo", "CG68:130"): ("COLMAR - Gare SNCF", "ST:139982", "colmar"),
    ("sncf", "StopPoint:OCETrain TER-87182014"): ("Colmar", "StopArea:OCE87182014", "colmar"),
    ("sncf", "StopPoint:OCETrain TER-87214056"): ("Sélestat", "StopArea:OCE87214056", "selestat"),
    ("fluo", "SNCF:OCETrainTER87182014"): ("Colmar", "ST:139982", "colmar"),
    ("fluo", "SNCF:OCETrainTER87212027"): ("Strasbourg", "ST:144528", "strasbourg"),
    ("sncf", "StopPoint:OCETrain TER-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("sncf", "StopPoint:OCETrain TER-87212225"): ("Saverne", "StopArea:OCE87212225", "saverne"),
    ("lu", "000130301006"): ("Vianden, Gare", "000130301006", "vianden"),
    ("lu", "000140701053"): ("Ettelbruck, Gare routière", "000140701053", "ettelbruck"),
    ("lu", "000140701022"): ("Ettelbruck, Gare", "000140701022", "ettelbruck"),
    ("lu", "000200405060"): ("Luxembourg, Gare Centrale", "000200405060", "luxembourg"),
    ("fluo", "SNCF:OCETrainTER82001000"): ("Luxembourg", "ST:171902", "luxembourg"),
    ("fluo", "SNCF:OCETrainTER87192039"): ("Metz", "ST:7334", "metz"),
    ("sncf", "StopPoint:OCETGV INOUI-87212027"): ("Strasbourg", "StopArea:OCE87212027", "strasbourg"),
    ("sncf", "StopPoint:OCETGV INOUI-87214056"): ("Sélestat", "StopArea:OCE87214056", "selestat"),
    ("sncf", "StopPoint:OCETrain TER-87192039"): ("Metz", "StopArea:OCE87192039", "metz"),
}
CAPTURES = {
    "selestat-oeschinen-1": {"feed": "fluo", "service": "TER 96151", "trip_id": "SNCF:OCESN096151F13134114:2619877", "route_id": "SNCF::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1276", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87214056", 2, "07:13", "0", "0"), "destination": ("SNCF:OCETrainTER85000109", 11, "08:20", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "selestat-oeschinen-2": {"feed": "swiss", "service": "IC6 963", "trip_id": ".ojp-91-6-H.1.TA.325.j27", "route_id": "91-6-H-j27-1", "agency_id": "11", "route_type": "102", "calendar": ("TA+4ij00", "20261213", "20271211", "1111100", (("20261220", "1"),)), "origin": ("ch:1:sloid:10:4:8", 1, "08:58", "0", "0"), "destination": ("ch:1:sloid:7483:0:954324", 7, "10:37", "0", "0"), "frequency_templates": [], "source_url": "https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020", "feed_sha256": "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", "run_id": 48691506427, "artifact_id": 16475479224, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "selestat-oeschinen-3": {"feed": "swiss", "service": "RE1 4267", "trip_id": ".ojp-91-1-N.1.TA.333.j27", "route_id": "91-1-N-j27-1", "agency_id": "33", "route_type": "106", "calendar": ("TA+9y", "20261213", "20271211", "0000001", ()), "origin": ("ch:1:sloid:7483_gen:ch:1:sloid:7483:0:954324_pf:3E-H", 1, "11:12", "0", "0"), "destination": ("ch:1:sloid:7475:0:362446", 5, "11:41", "0", "0"), "frequency_templates": [], "source_url": "https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020", "feed_sha256": "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", "run_id": 48691506427, "artifact_id": 16475479224, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "saverne-oeschinen-1": {"feed": "fluo", "service": "TER 832013", "trip_id": "SNCF:OCESN832013F13056630:2619918", "route_id": "SNCF::04343a9d-34d6-4020-b500-2501e4609400:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1057", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87212225", 1, "09:19", "0", "1"), "destination": ("SNCF:OCETrainTER87214056", 21, "10:50", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "saverne-oeschinen-2": {"feed": "fluo", "service": "TER 96217", "trip_id": "SNCF:OCESN096217F13486582:2619877", "route_id": "SNCF::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1259", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87214056", 2, "11:11", "0", "0"), "destination": ("SNCF:OCETrainTER85000109", 6, "12:08", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "saverne-oeschinen-3": {"feed": "swiss", "service": "EC 65", "trip_id": ".ojp-91-2W-Y.1.TA.92.j27", "route_id": "91-2W-Y-j27-1", "agency_id": "11", "route_type": "102", "calendar": ("TA+oA", "20261213", "20271211", "0000111", ()), "origin": ("ch:1:sloid:10:3:6", 1, "12:30", "0", "0"), "destination": ("ch:1:sloid:7483:0:954324", 6, "14:03", "0", "0"), "frequency_templates": [], "source_url": "https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020", "feed_sha256": "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", "run_id": 48691506427, "artifact_id": 16475479224, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "saverne-oeschinen-4": {"feed": "swiss", "service": "RE1 4275", "trip_id": ".ojp-91-1-N.1.TA.327.j27", "route_id": "91-1-N-j27-1", "agency_id": "33", "route_type": "106", "calendar": ("TA+o5l00", "20261213", "20271211", "1111101", ()), "origin": ("ch:1:sloid:7483_gen:ch:1:sloid:7483:0:954324_pf:3E-H", 1, "15:12", "0", "0"), "destination": ("ch:1:sloid:7475:0:362446", 5, "15:41", "0", "0"), "frequency_templates": [], "source_url": "https://data.opentransportdata.swiss/en/dataset/timetable-2027-gtfs2020", "feed_sha256": "dfb40cbdda78525aafb423cbcd2a10ea093cc8cfb3f0b3c5922ec0316d0d3736", "run_id": 48691506427, "artifact_id": 16475479224, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "riquewihr-selestat-1": {"feed": "fluo", "service": "Bus 816", "trip_id": "CG68:1008596-1010263:2617208", "route_id": "CG68:1003228", "agency_id": "CG68", "route_type": "204", "calendar": ("REGEN_1006", None, None, None, (("20261220", "1"),)), "origin": ("CG68:575", 6, "17:43:00", "0", "0"), "destination": ("CG68:130", 15, "18:10:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "riquewihr-selestat-2": {"feed": "sncf", "service": "TER 96236", "trip_id": "OCESN96236F1187_F:TER:FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1::85000109:87212027:6:1909:20261220", "route_id": "FR:Line::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "agency_id": "1187", "route_type": "2", "calendar": ("000161", None, None, None, (("20261220", "1"),)), "origin": ("StopPoint:OCETrain TER-87182014", 3, "18:36:00", "0", "0"), "destination": ("StopPoint:OCETrain TER-87214056", 4, "18:47:00", "0", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/datasets/horaires-sncf", "feed_sha256": "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", "run_id": 48691506427, "artifact_id": 16476803086, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "riquewihr-saverne-1": {"feed": "fluo", "service": "Bus 816", "trip_id": "CG68:1008596-1010263:2617208", "route_id": "CG68:1003228", "agency_id": "CG68", "route_type": "204", "calendar": ("REGEN_1006", None, None, None, (("20261220", "1"),)), "origin": ("CG68:575", 6, "17:43:00", "0", "0"), "destination": ("CG68:130", 15, "18:10:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "riquewihr-saverne-2": {"feed": "fluo", "service": "TER 96236", "trip_id": "SNCF:OCESN096236F13486520:2619877", "route_id": "SNCF::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_998", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87182014", 4, "18:36:00", "0", "0"), "destination": ("SNCF:OCETrainTER87212027", 6, "19:09:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "riquewihr-saverne-3": {"feed": "sncf", "service": "TER 835052", "trip_id": "OCESN835052F1187_F:TER:FR:Line::2C079CBF-7595-43CE-832C-579C8E86D6E5::87212027:87141002:7:2117:20270530", "route_id": "FR:Line::2C079CBF-7595-43CE-832C-579C8E86D6E5:", "agency_id": "1187", "route_type": "2", "calendar": ("005460", None, None, None, (("20261220", "1"),)), "origin": ("StopPoint:OCETrain TER-87212027", 0, "19:49:00", "0", "1"), "destination": ("StopPoint:OCETrain TER-87212225", 2, "20:13:00", "0", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/datasets/horaires-sncf", "feed_sha256": "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", "run_id": 48691506427, "artifact_id": 16476803086, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-selestat-1": {"feed": "lu", "service": "Bus 180", "trip_id": "24253491", "route_id": "2412", "agency_id": "1", "route_type": "3", "calendar": ("346", "20261209", "20270702", "1111111", ()), "origin": ("000130301006", 10, "15:11:40", "0", "0"), "destination": ("000140701053", 30, "15:37:27", "0", "0"), "frequency_templates": [], "source_url": "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "feed_sha256": "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", "run_id": 48691506427, "artifact_id": 16477022510, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-selestat-2": {"feed": "lu", "service": "RB 03640", "trip_id": "24978634", "route_id": "299", "agency_id": "11", "route_type": "2", "calendar": ("192", "20261209", "20270702", "1111111", ()), "origin": ("000140701022", 1, "15:58:00", "0", "0"), "destination": ("000200405060", 12, "16:38:00", "0", "0"), "frequency_templates": [], "source_url": "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "feed_sha256": "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", "run_id": 48691506427, "artifact_id": 16477022510, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-selestat-3": {"feed": "fluo", "service": "TER 88753", "trip_id": "SNCF:OCESN088753F12831301:2619975", "route_id": "SNCF::5728B123-A2A2-4344-9BA6-F78FFC42AE57:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_2358", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER82001000", 1, "17:15:00", "0", "1"), "destination": ("SNCF:OCETrainTER87192039", 10, "18:18:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-selestat-4": {"feed": "fluo", "service": "TER 830329", "trip_id": "SNCF:OCESN830329F12784581:2619954", "route_id": "SNCF::D3E2AC70-911E-45D3-BE45-9A2F846681A9:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1011", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87192039", 1, "18:42:00", "0", "1"), "destination": ("SNCF:OCETrainTER87212027", 7, "20:14:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-selestat-5": {"feed": "sncf", "service": "TGV 2377", "trip_id": "OCESN2377F1187_F:OUI:FR:Line::73D50859-5CA3-42BE-92D2-15B56125EF05::87113001:87182014:4:2121:20270103", "route_id": "FR:Line::73D50859-5CA3-42BE-92D2-15B56125EF05:", "agency_id": "1187", "route_type": "2", "calendar": ("001382", None, None, None, (("20261220", "1"),)), "origin": ("StopPoint:OCETGV INOUI-87212027", 1, "20:47:00", "0", "0"), "destination": ("StopPoint:OCETGV INOUI-87214056", 2, "21:06:00", "0", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/datasets/horaires-sncf", "feed_sha256": "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", "run_id": 48691506427, "artifact_id": 16476803086, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-saverne-1": {"feed": "lu", "service": "Bus 180", "trip_id": "24253491", "route_id": "2412", "agency_id": "1", "route_type": "3", "calendar": ("346", "20261209", "20270702", "1111111", ()), "origin": ("000130301006", 10, "15:11:40", "0", "0"), "destination": ("000140701053", 30, "15:37:27", "0", "0"), "frequency_templates": [], "source_url": "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "feed_sha256": "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", "run_id": 48691506427, "artifact_id": 16477022510, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-saverne-2": {"feed": "lu", "service": "RB 03640", "trip_id": "24978634", "route_id": "299", "agency_id": "11", "route_type": "2", "calendar": ("192", "20261209", "20270702", "1111111", ()), "origin": ("000140701022", 1, "15:58:00", "0", "0"), "destination": ("000200405060", 12, "16:38:00", "0", "0"), "frequency_templates": [], "source_url": "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "feed_sha256": "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", "run_id": 48691506427, "artifact_id": 16477022510, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-saverne-3": {"feed": "fluo", "service": "TER 88753", "trip_id": "SNCF:OCESN088753F12831301:2619975", "route_id": "SNCF::5728B123-A2A2-4344-9BA6-F78FFC42AE57:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_2358", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER82001000", 1, "17:15:00", "0", "1"), "destination": ("SNCF:OCETrainTER87192039", 10, "18:18:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "vianden-saverne-4": {"feed": "sncf", "service": "TER 830329", "trip_id": "OCESN830329F1187_F:TER:FR:Line::D3E2AC70-911E-45D3-BE45-9A2F846681A9::87192039:87212027:7:2014:20270530", "route_id": "FR:Line::D3E2AC70-911E-45D3-BE45-9A2F846681A9:", "agency_id": "1187", "route_type": "2", "calendar": ("005111", None, None, None, (("20261220", "1"),)), "origin": ("StopPoint:OCETrain TER-87192039", 0, "18:42:00", "0", "1"), "destination": ("StopPoint:OCETrain TER-87212225", 4, "19:47:00", "0", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/datasets/horaires-sncf", "feed_sha256": "f300665a0cba5a1e88ca6fc11a48d7117ba4230579141d9323f8e3b07a161350", "run_id": 48691506427, "artifact_id": 16476803086, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
}
RAIL_CHAINS = {
    ("selestat", "oeschinen"): ("selestat-oeschinen-1", "selestat-oeschinen-2", "selestat-oeschinen-3"),
    ("saverne", "oeschinen"): ("saverne-oeschinen-1", "saverne-oeschinen-2", "saverne-oeschinen-3", "saverne-oeschinen-4"),
}
RAIL_RULES = {
    ("selestat-oeschinen-1", "selestat-oeschinen-2"): ("Basel SBB", "basel", 20, None),
    ("selestat-oeschinen-2", "selestat-oeschinen-3"): ("Spiez", "spiez", 20, None),
    ("saverne-oeschinen-1", "saverne-oeschinen-2"): ("Sélestat", "selestat", 20, None),
    ("saverne-oeschinen-2", "saverne-oeschinen-3"): ("Basel SBB", "basel", 20, None),
    ("saverne-oeschinen-3", "saverne-oeschinen-4"): ("Spiez", "spiez", 20, None),
}
MULTI_CHAINS = {
    ("riquewihr", "selestat"): ("riquewihr-selestat-1", "riquewihr-selestat-2"),
    ("riquewihr", "saverne"): ("riquewihr-saverne-1", "riquewihr-saverne-2", "riquewihr-saverne-3"),
    ("vianden", "selestat"): ("vianden-selestat-1", "vianden-selestat-2", "vianden-selestat-3", "vianden-selestat-4", "vianden-selestat-5"),
    ("vianden", "saverne"): ("vianden-saverne-1", "vianden-saverne-2", "vianden-saverne-3", "vianden-saverne-4"),
    ("haut_koenigsbourg", "saverne"): ("hk-l500", "hk-96262", "hk-835052"),
}
MULTI_RULES = {
    ("riquewihr-selestat-1", "riquewihr-selestat-2"): ("colmar", 1200, "reviewed_interchange_pole_not_minimum"),
    ("riquewihr-saverne-1", "riquewihr-saverne-2"): ("colmar", 1200, "reviewed_interchange_pole_not_minimum"),
    ("riquewihr-saverne-2", "riquewihr-saverne-3"): ("strasbourg", 1200, "reviewed_interchange_pole_not_minimum"),
    ("vianden-selestat-1", "vianden-selestat-2"): ("ettelbruck", 1200, "reviewed_interchange_pole_not_minimum"),
    ("vianden-selestat-2", "vianden-selestat-3"): ("luxembourg", 1800, "reviewed_interchange_pole_not_minimum"),
    ("vianden-selestat-3", "vianden-selestat-4"): ("metz", 1200, "reviewed_interchange_pole_not_minimum"),
    ("vianden-selestat-4", "vianden-selestat-5"): ("strasbourg", 1200, "reviewed_interchange_pole_not_minimum"),
    ("vianden-saverne-1", "vianden-saverne-2"): ("ettelbruck", 1200, "reviewed_interchange_pole_not_minimum"),
    ("vianden-saverne-2", "vianden-saverne-3"): ("luxembourg", 1800, "reviewed_interchange_pole_not_minimum"),
    ("vianden-saverne-3", "vianden-saverne-4"): ("metz", 1200, "reviewed_interchange_pole_not_minimum"),
    ("hk-l500", "hk-96262"): ("selestat", 1800, "published_possible_interchange_not_minimum"),
    ("hk-96262", "hk-835052"): ("strasbourg", 1200, "same_stop_editorial_wait"),
}

# Exact bus-last chains reviewed with 30-minute Luxembourg threshold.
STOPS.update({
    ("fluo", "SNCF:OCETrainTER87214056"): ("Sélestat", "ST:8637", "selestat"),
    ("fluo", "SNCF:OCETrainTER87212027"): ("Strasbourg", "ST:144528", "strasbourg"),
    ("fluo", "SNCF:OCETrainTER87192039"): ("Metz", "ST:7334", "metz"),
    ("fluo", "SNCF:OCETrainTER82001000"): ("Luxembourg", "ST:171902", "luxembourg"),
    ("lu", "000200405060"): ("Luxembourg, Gare Centrale", "000200405060", "luxembourg"),
    ("lu", "000140701022"): ("Ettelbruck, Gare", "000140701022", "ettelbruck"),
    ("lu", "000140701053"): ("Ettelbruck, Gare routière", "000140701053", "ettelbruck"),
    ("lu", "000130301006"): ("Vianden, Gare", "000130301006", "vianden"),
    ("fluo", "SNCF:OCETrainTER87212225"): ("Saverne", "ST:28337", "saverne"),
})
CAPTURES.update({
    "selestat-vianden-1": {"feed": "fluo", "service": "TER 96210", "trip_id": "SNCF:OCESN096210F13363545:2619877", "route_id": "SNCF::297ec911-6fdb-4544-9c77-12ea9183d1b1:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1259", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87214056", 5, "08:19:00", "0", "0"), "destination": ("SNCF:OCETrainTER87212027", 6, "08:39:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "selestat-vianden-2": {"feed": "fluo", "service": "TER 830320", "trip_id": "SNCF:OCESN830320F13391260:2619954", "route_id": "SNCF::D3E2AC70-911E-45D3-BE45-9A2F846681A9:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1267", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87212027", 1, "09:49:00", "0", "1"), "destination": ("SNCF:OCETrainTER87192039", 7, "11:24:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "selestat-vianden-3": {"feed": "fluo", "service": "TER 88734", "trip_id": "SNCF:OCESN088734F12763926:2619975", "route_id": "SNCF::5728B123-A2A2-4344-9BA6-F78FFC42AE57:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1102", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87192039", 1, "11:44:00", "0", "1"), "destination": ("SNCF:OCETrainTER82001000", 10, "12:45:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "selestat-vianden-4": {"feed": "lu", "service": "IC 05335", "trip_id": "24978171", "route_id": "297", "agency_id": "11", "route_type": "2", "calendar": ("307", "20261209", "20270702", "1111111", ()), "origin": ("000200405060", 0, "13:16:00", "0", "0"), "destination": ("000140701022", 3, "13:43:00", "0", "0"), "frequency_templates": [], "source_url": "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "feed_sha256": "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", "run_id": 48691506427, "artifact_id": 16477022510, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "selestat-vianden-5": {"feed": "lu", "service": "Bus 181", "trip_id": "24254267", "route_id": "2872", "agency_id": "1", "route_type": "3", "calendar": ("346", "20261209", "20270702", "1111111", ()), "origin": ("000140701053", 0, "14:53:00", "0", "0"), "destination": ("000130301006", 21, "15:18:08", "0", "0"), "frequency_templates": [], "source_url": "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "feed_sha256": "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", "run_id": 48691506427, "artifact_id": 16477022510, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "saverne-vianden-1": {"feed": "fluo", "service": "TER 830320", "trip_id": "SNCF:OCESN830320F13391260:2619954", "route_id": "SNCF::D3E2AC70-911E-45D3-BE45-9A2F846681A9:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1267", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87212225", 3, "10:15:00", "0", "0"), "destination": ("SNCF:OCETrainTER87192039", 7, "11:24:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "saverne-vianden-2": {"feed": "fluo", "service": "TER 88734", "trip_id": "SNCF:OCESN088734F12763926:2619975", "route_id": "SNCF::5728B123-A2A2-4344-9BA6-F78FFC42AE57:", "agency_id": "SNCF", "route_type": "2", "calendar": ("REGEN_1102", None, None, None, (("20261220", "1"),)), "origin": ("SNCF:OCETrainTER87192039", 1, "11:44:00", "0", "1"), "destination": ("SNCF:OCETrainTER82001000", 10, "12:45:00", "1", "0"), "frequency_templates": [], "source_url": "https://transport.data.gouv.fr/resources/83634", "feed_sha256": "975d1216608b5da7b11e39581d55a91891c64bb93b639412580627698e784d22", "run_id": 48691506427, "artifact_id": 16477525412, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "saverne-vianden-3": {"feed": "lu", "service": "IC 05335", "trip_id": "24978171", "route_id": "297", "agency_id": "11", "route_type": "2", "calendar": ("307", "20261209", "20270702", "1111111", ()), "origin": ("000200405060", 0, "13:16:00", "0", "0"), "destination": ("000140701022", 3, "13:43:00", "0", "0"), "frequency_templates": [], "source_url": "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "feed_sha256": "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", "run_id": 48691506427, "artifact_id": 16477022510, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
    "saverne-vianden-4": {"feed": "lu", "service": "Bus 181", "trip_id": "24254267", "route_id": "2872", "agency_id": "1", "route_type": "3", "calendar": ("346", "20261209", "20270702", "1111111", ()), "origin": ("000140701053", 0, "14:53:00", "0", "0"), "destination": ("000130301006", 21, "15:18:08", "0", "0"), "frequency_templates": [], "source_url": "https://data.public.lu/fr/datasets/horaires-et-arrets-des-transport-publics-gtfs/", "feed_sha256": "ea3aa1ae63157246b275a350368951255ed5788feeb0ccdd90d78a767b23a9e1", "run_id": 48691506427, "artifact_id": 16477022510, "access_method": "reviewed_gtfs_rows", "service_date": "2026-12-20"},
})
MULTI_CHAINS.update({
    ("selestat", "vianden"): ("selestat-vianden-1", "selestat-vianden-2", "selestat-vianden-3", "selestat-vianden-4", "selestat-vianden-5"),
    ("saverne", "vianden"): ("saverne-vianden-1", "saverne-vianden-2", "saverne-vianden-3", "saverne-vianden-4"),
})
MULTI_RULES.update({
    ("selestat-vianden-1", "selestat-vianden-2"): ("strasbourg", 1200, "reviewed_interchange_pole_not_minimum"),
    ("selestat-vianden-2", "selestat-vianden-3"): ("metz", 1200, "reviewed_interchange_pole_not_minimum"),
    ("selestat-vianden-3", "selestat-vianden-4"): ("luxembourg", 1800, "reviewed_interchange_pole_not_minimum"),
    ("selestat-vianden-4", "selestat-vianden-5"): ("ettelbruck", 1200, "reviewed_interchange_pole_not_minimum"),
    ("saverne-vianden-1", "saverne-vianden-2"): ("metz", 1200, "reviewed_interchange_pole_not_minimum"),
    ("saverne-vianden-2", "saverne-vianden-3"): ("luxembourg", 1800, "reviewed_interchange_pole_not_minimum"),
    ("saverne-vianden-3", "saverne-vianden-4"): ("ettelbruck", 1200, "reviewed_interchange_pole_not_minimum"),
})
OUTBOUND_MULTI = {("selestat", "vianden"), ("saverne", "vianden")}

def composition_id(origin, dest):
    return f"data55-final-gtfs-{origin}-{dest}-{DAY}"

def require(condition):
    if not condition:
        raise ValueError("Invalid DATA55 final reviewed evidence")

def _seconds(clock):
    t = time.fromisoformat(clock)
    require(t.tzinfo is None and t.isoformat(timespec="seconds") == clock)
    return t.hour * 3600 + t.minute * 60 + t.second

def _multi_leg(cid):
    if cid in ("hk-l500", "hk-96262"):
        c = multi.CAPTURES[{"hk-l500": "l500", "hk-96262": "96262"}[cid]]
        a, b = multi.validate_capture(c, DAY)
        mode = "bus" if cid == "hk-l500" else "rail"
        start, end = c["origin"][2], c["destination"][2]
    elif cid == "hk-835052":
        c = regional.CAPTURES["strasbourg-saverne"]
        ra, rb = rail.validate_capture(c, date.fromisoformat(DAY),
                                      feeds=regional.FEEDS, stops=regional.STOPS)
        a, b = (ra[0], ra[2]), (rb[0], rb[2])
        mode = "rail"
        start, end = c["origin"][2]+":00", c["destination"][2]+":00"
    else:
        c = CAPTURES[cid]
        require((c["source_url"], c["feed_sha256"], c["run_id"], c["artifact_id"]) == FEEDS[c["feed"]]
                and c["service_date"] == DAY and c["frequency_templates"] == []
                and all(c[k] for k in ("trip_id", "route_id", "agency_id", "service")))
        sid, begin, endday, weekdays, exceptions = c["calendar"]
        key = DAY.replace("-", "")
        active = bool(begin and endday and weekdays and begin <= key <= endday
                      and weekdays[date.fromisoformat(DAY).weekday()] == "1")
        flags = [flag for d, flag in exceptions if d == key]
        require(sid and len(flags) <= 1 and all(x in ("1", "2") for x in flags))
        if flags:
            active = flags[0] == "1"
        x, y = c["origin"], c["destination"]
        require(active and x[1] < y[1] and x[3] == "0" and y[4] == "0")
        start, end = x[2], y[2]
        sa, sb = STOPS[(c["feed"], x[0])], STOPS[(c["feed"], y[0])]
        a, b = (sa[0], sa[2]), (sb[0], sb[2])
        mode = "rail" if c["route_type"] == "2" else "bus"
        require(mode == "rail" or (c["feed"], c["route_type"], c["service"]) in
                (("fluo", "204", "Bus 816"), ("lu", "3", "Bus 180"), ("lu", "3", "Bus 181")))
    require(_seconds(start) < _seconds(end))
    return dict(capture_id=cid, mode=mode, service=c["service"],
                origin_station=a[0], destination_station=b[0],
                origin_binding=a[1], destination_binding=b[1], departure=start,
                arrival=end, source_url=c["source_url"])

def validate_multimodal(row):
    try:
        key = row["base_id"], row["destination_id"]
        ids = MULTI_CHAINS[key]
        require(row["composition_id"] == f"data55-final-multimodal-{key[0]}-{key[1]}-{DAY}"
                and row["direction_scope"] == ("base_to_destination" if key in OUTBOUND_MULTI else "destination_to_base")
                and row["kind"] == multi.KIND and row["duration_kind"] == multi.DURATION
                and row["mode"] == "multimodal" and row["service_date"] == DAY
                and row["checked_at"] == CHECKED and row["valid_for_2027"] is False
                and row["return_verified"] is False and row["average_min"] is None
                and row["price_range_eur"] is None and row["price_scope"] is None
                and not any(k in row for k in ("source_crosscheck", "legacy_reconciliation",
                                              "connection_review", "capture_origin", "weekday_sample")))
        legs = [_multi_leg(cid) for cid in ids]
        if key in OUTBOUND_MULTI:
            require(legs[-1]["mode"] == "bus" and all(l["mode"] == "rail" for l in legs[:-1]))
        else:
            require(legs[0]["mode"] == "bus" and all(l["mode"] == "rail" for l in legs[1:]))
        links = []
        for a, b in zip(legs, legs[1:]):
            binding, minimum, basis = MULTI_RULES[(a["capture_id"], b["capture_id"])]
            wait = _seconds(b["departure"]) - _seconds(a["arrival"])
            require(a["destination_binding"] == b["origin_binding"] == binding
                    and wait >= minimum >= 1200)
            links.append(dict(station_id=binding, wait_seconds=wait,
                              editorial_minimum_seconds=minimum, basis=basis,
                              published_minimum_seconds=None, operation_verified=False))
        first, last = legs[0], legs[-1]
        elapsed = _seconds(last["arrival"]) - _seconds(first["departure"])
        minutes = (elapsed + 59)//60
        require(first["origin_binding"] == key[0] and last["destination_binding"] == key[1]
                and row["origin_station"] == first["origin_station"]
                and row["destination_station"] == last["destination_station"]
                and row["source_url"] == first["source_url"]
                and type(row["duration_min"]) is int and row["duration_min"] == minutes
                and type(row["duration_seconds"]) is int and row["duration_seconds"] == elapsed
                and row["service_sample"] == {"date": DAY, "departure_local": first["departure"],
                    "arrival_local": last["arrival"], "duration_min": minutes, "transfers": len(legs)-1}
                and type(row["service_sample"]["duration_min"]) is int
                and type(row["service_sample"]["transfers"]) is int)
        return dict(legs=deepcopy(legs), connections=links, duration_seconds=elapsed,
                    operation_verified=False, independent_crosscheck=False)
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError("Invalid DATA55 final reviewed evidence") from exc
