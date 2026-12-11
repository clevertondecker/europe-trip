"""DATA60 bounded official rail research for bilateral gaps; no automatic admission."""
import argparse
import json
from pathlib import Path
from tools import data56_directed_scan as scan
from tools.data37_gtfs_candidates import batch_endpoint_allowed, near_stop

PLAN=Path(__file__).resolve().parents[1]/"docs/audits/data60_pair_plan.json"
def scope(payload):
    if payload["schema_version"]!=1 or payload["source"]["main"]!="c1c06be31ea23259a612fac2bfc8d19a065eece9" or payload["service_date"]!=scan.DAY.isoformat() or payload["promotion_count"]!=0:
        raise ValueError("Unexpected DATA60 scope")
    out={"outbound":set(),"inbound":set()}
    seen=set()
    for p in payload["pairs"]:
        a,b=p["base_id"],p["destination_id"]
        role=p["role"]
        expected=(a,b) if role=="outbound" else (b,a)
        key=p["origin"],p["destination"]
        if role not in ("outbound","return") or key!=expected or key in seen or not 0<p["opposite_reference_min"]<=180:
            raise ValueError("Unexpected DATA60 pair")
        seen.add(key)
        out["outbound" if role=="outbound" else "inbound"].add(key)
    if (len(out["outbound"]),len(out["inbound"]))!=(4,16):
        raise ValueError("Unexpected DATA60 counts")
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--feed",choices=scan.FEEDS,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    payload=json.loads(PLAN.read_text(encoding="utf-8"))
    requested=scope(payload)
    # Restrict candidate endpoint identities to named station areas. No city-wide
    # merge, no station equivalence inferred from geographic proximity.
    points=payload["station_reference_points"]
    original=scan.endpoint_inventory
    scan.ALIASES={**scan.ALIASES,
        "stuttgart":["Stuttgart Hbf","Stuttgart Hauptbahnhof"],
        "lausanne":["Lausanne","Lausanne Gare"],
        "interlaken":["Interlaken Ost"],
        "lorrach":["Lörrach Hbf","Lörrach Hauptbahnhof","Lörrach Bahnhof","Lörrach"],
        "basel":["Basel SBB"],
        "belfort":["Belfort","Belfort-Ville"],
        "besancon":["Besançon Viotte","Besancon Viotte"],
        "saint_louis":["Saint-Louis","Saint-Louis (Haut-Rhin)"],
        "saarbrucken":["Saarbrücken Hbf","Sarrebruck","Saarbrücken Hauptbahnhof"],
        "freiburg":["Freiburg(Breisgau) Hbf","Freiburg (Breisgau) Hbf","Freiburg Hauptbahnhof","Freiburg, Hauptbahnhof"],
        "lucerne":["Luzern","Luzern Bahnhof"],
        "esch":["Esch-sur-Alzette, Gare","Esch-sur-Alzette","Esch/Alzette"]}
    def inventory(feed,stops):
        return {sid:ident for sid,ident in original(feed,stops).items()
                if ident in points and batch_endpoint_allowed(ident,stops[sid])
                and near_stop(stops[sid],*points[ident],0.006)}
    scan.endpoint_inventory=inventory
    result=scan.scan(a.feed,requested)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DATA60_RESULT",json.dumps({k:{"mapped":len(v["mapped_scope"]),
             "candidates":len(v["candidates"])} for k,v in result["roles"].items()}))
if __name__=="__main__":
    main()
