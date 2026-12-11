"""DATA54: extend exact DATA53 Metz chains using newly retained source rows."""
from copy import deepcopy
from rec06_data53_crossfeed import (
    DAY, FEEDS as PRIOR_FEEDS, STOPS as PRIOR_STOPS,
    CAPTURES as PRIOR_CAPTURES, CONNECTIONS as PRIOR_CONNECTIONS,
)

RUN = 48671798171
FEEDS = {
    **PRIOR_FEEDS,
    "swiss_metz": (PRIOR_FEEDS["swiss"][0], PRIOR_FEEDS["swiss"][1], RUN, 16467507002),
    "sncf_metz": (PRIOR_FEEDS["sncf"][0], PRIOR_FEEDS["sncf"][1], RUN, 16467059881),
}
ARTIFACT_SHA256 = {
    "swiss_metz": "5f8412cb1a6b6e52238ef36f16977d86edd736a5e95fc7960764978be0ea3173",
    "sncf_metz": "bec2fd5650c1bdd3aa22a311035a493aa96e7620fca4ffa14fdb26d4902eb9e2",
}
STOPS = dict(PRIOR_STOPS)
for sid in ("ch:1:sloid:7372:0:156963", "ch:1:sloid:7384:0:326658"):
    STOPS["swiss_metz", sid] = STOPS["swiss", sid]
STOPS["sncf_metz", "StopPoint:OCETGV INOUI-87182063"] = STOPS["sncf", "StopPoint:OCETGV INOUI-87182063"]
STOPS["sncf_metz", "StopPoint:OCETGV INOUI-87191007"] = (
    "Thionville", "StopArea:OCE87191007", "thionville")
RACK_TRIP = ("swiss_metz", ".ojp-93-63.1.TA.150.j27", "93-63-j27-1", "157")
CAPTURES = dict(PRIOR_CAPTURES)
# The active Sunday WAB 360 shares the station identities with WAB 366.
rack = deepcopy(PRIOR_CAPTURES["rack366"])
rack.update(feed="swiss_metz", service="WAB 360", trip_id=RACK_TRIP[1],
            origin=("ch:1:sloid:7372:0:156963", 4, "15:41", "0", "0"),
            destination=("ch:1:sloid:7384:0:326658", 6, "15:55", "0", "0"),
            run_id=RUN, artifact_id=16467507002)
CAPTURES["rack360"] = rack
# The same dated TGV, with its actual Thionville stop and earlier arrival
# (23:23), not the inactive variants arriving at 23:30.
tgv = deepcopy(PRIOR_CAPTURES["tgv9896"])
tgv.update(feed="sncf_metz", run_id=RUN, artifact_id=16467059881,
           destination=("StopPoint:OCETGV INOUI-87191007", 12, "23:23", "0", "0"))
CAPTURES["tgv9896_thionville"] = tgv
CONNECTIONS = dict(PRIOR_CONNECTIONS)
CONNECTIONS["rack360", "r162"] = ("Lauterbrunnen", "lauterbrunnen", 20, None)
CONNECTIONS["ter42", "tgv9896_thionville"] = PRIOR_CONNECTIONS["ter42", "tgv9896"]
CHAINS = {
    ("wengen", "metz"): ("rack360", "r162", "re4231", "ic982", "ter42", "tgv9896"),
    ("wengen", "thionville"): ("rack360", "r162", "re4231", "ic982", "ter42", "tgv9896_thionville"),
    ("lauterbrunnen", "thionville"): ("r162", "re4231", "ic982", "ter42", "tgv9896_thionville"),
    ("oeschinen", "thionville"): ("re4278", "ic982", "ter42", "tgv9896_thionville"),
}


def composition_id(origin, destination):
    return f"data54-metz-gtfs-{origin}-{destination}-{DAY}"
