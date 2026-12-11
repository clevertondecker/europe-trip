"""DATA54 exact endpoints of the same reviewed DATA53 Sunday Wengen chain."""
from copy import deepcopy
from rec06_data53_crossfeed import DAY, FEEDS as PRIOR_FEEDS, STOPS as PRIOR_STOPS, CAPTURES as PRIOR_CAPTURES, CONNECTIONS as PRIOR_CONNECTIONS, RACK_TRIP

RUN = 48664056038
ARTIFACT = 16462938072
ARTIFACT_SHA256 = "25144ab827dc87e4b3e066d9a404dab3b93821c789297b4b85b215d1bf835445"
FEEDS = {**PRIOR_FEEDS, "sncf_data54": (PRIOR_FEEDS["sncf"][0], PRIOR_FEEDS["sncf"][1], RUN, ARTIFACT)}
STOPS = dict(PRIOR_STOPS)
CAPTURES = dict(PRIOR_CAPTURES)
CONNECTIONS = dict(PRIOR_CONNECTIONS)
CHAINS = {}
# Original stop_times, calendar_dates, route and parent rows in the retained ZIP.
STOPS[("sncf_data54", "StopPoint:OCETrain TER-85000109")] = ("Basel SBB", "StopArea:OCE85000109", "basel")
for dest, name, code, seq, arrival, pickup in (
    ("mulhouse", "Mulhouse", "87182063", 2, "21:43", "0"),
    ("strasbourg", "Strasbourg", "87212027", 5, "22:39", "1"),
    ("selestat", "Sélestat", "87214056", 4, "22:17", "0"),
    ("saint_louis", "Saint-Louis", "87182139", 1, "21:29", "0"),
):
    stop = "StopPoint:OCETrain TER-" + code
    STOPS[("sncf_data54", stop)] = (name, "StopArea:OCE" + code, dest)
    key = "ter50_" + dest
    capture = deepcopy(PRIOR_CAPTURES["ter50"])
    capture.update(feed="sncf_data54", run_id=RUN, artifact_id=ARTIFACT,
                   destination=(stop, seq, arrival, pickup, "0"))
    CAPTURES[key] = capture
    CONNECTIONS[("ic984", key)] = PRIOR_CONNECTIONS[("ic984", "ter50")]
    CHAINS[("wengen", dest)] = ("rack366", "r168", "ic984", key)


# Same original service rows; R62 pickup at Lauterbrunnen was explicitly retained.
for dest in ("selestat", "saint_louis"):
    CHAINS[("lauterbrunnen", dest)] = ("r168", "ic984", "ter50_" + dest)
CHAINS[("lauterbrunnen", "colmar")] = ("r168", "ic984", "ter50")


def composition_id(origin, destination):
    return f"data54-gtfs-{origin}-{destination}-{DAY}"
