"""BASE04A: documentary interstation transfers, never a dated urban trip.

SNCF publishes nominal metro/RER itineraries in both directions. We retain
the actual train legs and check the available interval against an editorial
buffer. No synthetic departure/arrival time or GTFS service is created.
"""
from tools.base04a_corridor_compose import effective_rail, rule_floor, MAX_WAIT

SOURCE_EST="https://www.sncf-connect.com/aide/correspondances-depuis-gare-de-l-est"
SOURCE_MONTPARNASSE="https://www.sncf-connect.com/aide/correspondances-depuis-gare-montparnasse"
SOURCE_NORD="https://www.sncf-connect.com/fr-lu/aide/les-correspondances-depuis-gare-du-nord-paris"
SOURCE_LYON="https://www.sncf-connect.com/fr-lu/aide/les-correspondances-depuis-gare-de-lyon-paris?in-app=yes"
# Explicit directions, not reversed assumptions. Published approximate
# in-vehicle duration; editorial minimum includes access and boarding.
LINKS={
    ("paris_est","paris_montparnasse"):(15,60,"metro 4",SOURCE_EST),
    ("paris_montparnasse","paris_est"):(15,60,"metro 4",SOURCE_MONTPARNASSE),
    ("paris_est","paris_nord"):(2,45,"metro 4 or 5",SOURCE_EST),
    ("paris_nord","paris_est"):(1,45,"metro 4",SOURCE_NORD),
    ("paris_est","paris_lyon"):(12,60,"metro 4 + RER A",SOURCE_EST),
    ("paris_lyon","paris_est"):(14,60,"metro 1 + 5",SOURCE_LYON),
}
PARENTS={
    "sncf":{"paris_est":"StopArea:OCE87113001","paris_nord":"StopArea:OCE87271007",
            "paris_montparnasse":"StopArea:OCE87391003","paris_lyon":"StopArea:OCE87686006"},
    "fluo_integrated":{"paris_est":"ST:179165","paris_lyon":"ST:151839"},
    "swiss":{"paris_est":"Parent8711300","paris_lyon":"Parent8768600"},
}
ALTERNATE_HUBS={a:sorted(b for x,b in LINKS if x==a) for a,_ in LINKS}


def reviewed_connection(left,right,stops,rules):
    a,b=left["destination_id"],right["origin_id"]
    link=LINKS.get((a,b))
    if not link or not (effective_rail(left) and effective_rail(right)):
        return None
    f,g=left["feed"],right["feed"]
    x,y=left["destination_stop_id"],right["origin_stop_id"]
    sa,sb=stops[f][x],stops[g][y]
    pa,pb=sa.get("parent_station"),sb.get("parent_station")
    if not pa or not pb or pa!=PARENTS.get(f,{}).get(a) or pb!=PARENTS.get(g,{}).get(b):
        return None
    nominal,buffer,mode,url=link
    arrival,departure=left["arrival_seconds"],right["departure_seconds"]
    wait=departure-arrival
    # Daytime only. No inference of night service or specific metro clock.
    if not 6*3600<=arrival<departure<=22*3600 or not buffer*60<=wait<=MAX_WAIT:
        return None
    local=[]
    for feed,sid,parent in ((f,x,pa),(g,y,pb)):
        for u,v in {(sid,sid),(sid,parent),(parent,sid),(parent,parent)}:
            local.extend(rules[feed].get((u,v),()))
    if f==g:
        for u,v in {(x,y),(x,pb),(pa,y),(pa,pb)}:
            local.extend(rules[f].get((u,v),()))
    floor=rule_floor(local,buffer*60)
    if floor is None or wait<floor:
        return None
    return {"hub":a,"to_hub":b,"from_feed":f,"to_feed":g,"from_stop_id":x,
            "to_stop_id":y,"wait_seconds":wait,"minimum_seconds":floor,
            "nominal_urban_duration_seconds":nominal*60,"urban_mode":mode,
            "source_url":url,"status":"documentary_interstation_transfer_estimate",
            "urban_service_date_verified":False}
