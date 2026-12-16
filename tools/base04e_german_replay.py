"""Replay German priority corridors from pinned French and German artifacts.

Separate French publications; exact endpoints and reviewed interchange
hypotheses; never infer service on an uncovered date or admit results.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from tools.base04e_normal_week import BASES, DAYS, pair_samples
from tools.base04e_international_week import GERMAN
from tools.base04e_expanded_service_review import read as read_french
from tools.base04a_corridor_compose import compose_day, effective_rail, parent_identity

PINS={
    "germany_long":("29a9bf06f588089daab79ad41bfd4c531b8161eadd7f7a9ce0cfeaaa3fc8ee13",
                    "23cc700958b7ae2e00a6943c2496f71a3b30ccfba02daec91c52a3e65779bfbe",17026429619),
    "germany_regional":("7609239d4aaeffafeff9d27cca268232742637300d3b41e122ae4b2a41c0d96d",
                        "5569d76da16c48475228505f7a58023e9607ee59d7dc07dd4db1ff357a5e7338",17028615401),
}
# Exact parent records observed in the 14 December rolling edition.
# Bind only these pinned archives; never mutate BASE04A historical mappings.
PARENTS={
    "baden_baden":("16uj","Baden-Baden","48.7902","8.191036"),
    "basel":("80hk","Basel SBB","47.547413","7.589563"),
    "basel_bad_bf":("bngq","Basel Bad Bf","47.567287","7.607805"),
    "bern":("ddpt","Bern","46.948833","7.439131"),
    "freiburg":("6twj","Freiburg Hauptbahnhof","47.99746","7.840954"),
    "gengenbach":("ei66","Gengenbach Bahnhof","48.404625","8.010241"),
    "heidelberg":("elbd","Heidelberg, Hauptbahnhof","49.404316","8.676243"),
    "interlaken_ost":("co4k","Interlaken Ost","46.69112","7.870262"),
    "karlsruhe":("efzl","Karlsruhe Hauptbahnhof","48.993347","8.401036"),
    "kehl":("34pl","Kehl Bahnhof","48.576664","7.80689"),
    "mulhouse":("1ba6","Mulhouse Ville","47.741955","7.343048"),
    "offenburg":("2b7s","Offenburg Bahnhof","48.476498","7.946668"),
    "spiez":("c5ci","Spiez","46.686398","7.680103"),
    "strasbourg":("1adm","Strasbourg","48.58534","7.734067"),
    "titisee":("56eg","Titisee Bahnhof","47.90336","8.155598"),
    "triberg":("1acf","Triberg Bahnhof","48.140034","8.236886"),
    "zurich":("aul2","Zürich HB","47.378178","8.540212"),
}
WINDOWS=(("outbound",(21600,32400)),("outbound",(32400,43200)),
         ("inbound",(54000,64800)),("inbound",(64800,82800)))
DATES=[d.isoformat() for d in DAYS]
SCOPE={"base_ids":list(BASES),"destination_ids":list(GERMAN)}


def require(ok):
    if not ok:
        raise ValueError("Invalid German corridor evidence")


def read(path,feed):
    archive,sha,_=PINS[feed]
    require(hashlib.sha256(path.read_bytes()).hexdigest()==archive)
    with zipfile.ZipFile(path) as z:
        require(z.namelist()==["raw.json"])
        data=json.loads(z.read("raw.json"))
    require(data["feed"]==feed and data["sha256"]==sha
            and data["promotion_count"]==0 and data["valid_for_2027"] is False
            and data["return_verified"] is False
            and [r["service_date"] for r in data["days"]]==DATES)
    return data


def covered(report,day):
    sample=next(d for d in report["days"] if d["service_date"]==day)
    cal=sample["calendar"]
    return bool(cal["date_covered"] and cal["active_services"])


def edition_parent_check(reports,day):
    """Bind exact parent rows and actual platform IDs from both pinned feeds."""
    bound=set()
    for feed in PINS:
        report=reports[feed]
        require(report["sha256"]==PINS[feed][1])
        sample=next(s for s in report["days"] if s["service_date"]==day)
        raw={s["stop_id"]:s for s in sample["source_rows"]["stops"]}
        for segment in sample["segments"]:
            leg=segment["legs"][0]
            for side,identity in (("origin",segment["base_id"]),("destination",segment["destination_id"])):
                stop=raw[leg[side+"_stop_id"]]
                expected=PARENTS.get(identity)
                if expected is None or stop.get("parent_station")!=expected[0]:
                    continue
                parent=raw.get(expected[0],{})
                if (tuple(parent.get(k) for k in ("stop_id","stop_name","stop_lat","stop_lon"))==expected
                        and parent.get("location_type")=="1"
                        and stop.get("location_type") in ("0","",None)
                        and abs(float(stop["stop_lat"])-float(expected[2]))<=0.003
                        and abs(float(stop["stop_lon"])-float(expected[3]))<=0.005):
                    bound.add((feed,identity,stop["stop_id"],expected[0]))
    def check(feed,identity,stop):
        if feed in PINS:
            return (feed,identity,stop["stop_id"],stop.get("parent_station")) in bound
        return parent_identity(feed,identity,stop)
    return check


def pair_record(a,z,limit):
    p=pair_samples(a,z,limit)
    if p is None:
        return None
    return {"stay_seconds":p[0],"outbound":p[1],"inbound":p[2]}


def replay(french,long,regional, *, dates=DATES):
    require(french["feed"] in ("sncf","fluo_integrated"))
    reports={r["feed"]:r for r in (french,long,regional)}
    require(set(reports)=={french["feed"],*PINS})
    result=[]
    for day in dates:
        validity={f:covered(r,day) for f,r in reports.items()}
        all_covered=all(validity.values())
        pool=[]
        extrema={10800:[],14400:[]}
        if all_covered:
            check=edition_parent_check(reports,day)
            for role,window in WINDOWS:
                data=compose_day(reports,SCOPE,day,max_legs=4,windows={role:window},
                                 parent_check=check,pair_limits=(10800,14400))
                candidates=[(None,c) for c in data["candidates"]]
                candidates.extend((e["limit_seconds"],e["candidate"]) for e in data["paired_extremes"])
                for limit,c in candidates:
                    if c["duration_seconds"]>21600 or c["legs"][-1]["arrival_seconds"]>=86400:
                        continue
                    require(c["base_id"] in BASES and c["destination_id"] in GERMAN
                            and c["direction"]==role and not c["promoted"] and not c["return_verified"])
                    # The only retained nonrail allowance is the reviewed P811
                    # feeder. Any other bus or replacement coach is pending.
                    buses=[l for l in c["legs"] if not effective_rail(l)]
                    if buses and not (c["base_id"]=="chatenois" and len(buses)==1
                        and buses[0]["feed"]=="fluo_integrated"
                        and buses[0].get("route_short_name")=="P811"
                        and {buses[0]["origin_id"],buses[0]["destination_id"]}=={"chatenois","selestat"}):
                        continue
                    row=dict(c,rail_only=not buses,
                        uses_german_feed=any(l["feed"] in PINS for l in c["legs"]))
                    if limit is None:
                        pool.append(row)
                    else:
                        extrema[limit].append(row)
        for b in BASES:
            for d in GERMAN:
                rows=[c for c in pool if c["base_id"]==b and c["destination_id"]==d]
                a=[c for c in rows if c["direction"]=="outbound"]
                z=[c for c in rows if c["direction"]=="inbound"]
                def paired(limit):
                    x=[c for c in extrema[limit] if c["base_id"]==b and c["destination_id"]==d]
                    return pair_record(a+[c for c in x if c["direction"]=="outbound"],
                                       z+[c for c in x if c["direction"]=="inbound"],limit)
                result.append({"base_id":b,"destination_id":d,"service_date":day,
                    "calendar_by_feed":validity,
                    "status":"calendar_not_covered" if not all_covered else "bounded_samples" if rows else "no_sample",
                    "directions":{"outbound":a,"inbound":z},
                    "paired_180":paired(10800),"paired_240":paired(14400)})
        print("BASE04E_GERMAN_DAY",json.dumps({"french":french["feed"],"day":day,
            "calendar":validity,"candidates":len(pool),"paired_extrema":{str(k):len(v) for k,v in extrema.items()}}),flush=True)
    require(len(result)==len(BASES)*len(GERMAN)*len(dates))
    return {"french_feed":french["feed"],"rows":result,"admitted_count":0,
            "return_verified":False,"valid_for_2027":False,"independent_corroboration":False}


def summary(result):
    rows=result["rows"]
    return {b:{d:{
        "out_min":min((c["duration_seconds"]//60 for r in rows if r["base_id"]==b and r["destination_id"]==d
                       for c in r["directions"]["outbound"]),default=None),
        "in_min":min((c["duration_seconds"]//60 for r in rows if r["base_id"]==b and r["destination_id"]==d
                      for c in r["directions"]["inbound"]),default=None),
        "paired_180_days":sum(r["base_id"]==b and r["destination_id"]==d and r["paired_180"] is not None for r in rows),
        "paired_240_days":sum(r["base_id"]==b and r["destination_id"]==d and r["paired_240"] is not None for r in rows),
        "german_segment_days":sum(r["base_id"]==b and r["destination_id"]==d and
          any(c["uses_german_feed"] for cs in r["directions"].values() for c in cs) for r in rows),
        } for d in GERMAN} for b in BASES}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--french-feed",choices=("sncf","fluo_integrated"),required=True)
    for arg in ("french","long","regional","output"):
        p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    f=read_french(a.french,a.french_feed)
    g,r=read(a.long,"germany_long"),read(a.regional,"germany_regional")
    data=replay(f,g,r)
    data.update(schema_version=1,source_hashes={x["feed"]:x["sha256"] for x in (f,g,r)},
                german_artifacts={k:{"id":v[2],"sha256":v[0]} for k,v in PINS.items()},
                limitations=["Bounded fastest samples and terminal-specific visit extrema per window; not exhaustive.",
                    "Cross-network interchange is a reviewed physical hypothesis, not a guarantee.",
                    "Exact reversed endpoint feed/stop for pairs; four hours at destination.",
                    "Missing calendar dates are pending, not evidence of no service.",
                    "180/240 minute screens are exploratory, not REC10 gates."])
    a.output.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("BASE04E_GERMAN_REPLAY",json.dumps({"french":a.french_feed,"rows":summary(data)},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
