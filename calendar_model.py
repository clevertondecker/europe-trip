"""Non-booked travel calendar derived from wedding, departure and holiday assumptions."""
from __future__ import annotations
from datetime import date,timedelta

WEDDING=date(2027,9,4)
# The v1 stage key "França" identifies the post-Italy phase, not the country.
# It is retained for archive, assignments and calendar compatibility.
def calendar_plan(departure: date, total_days: int, italy_days: int,
                  initial_vacation_days: int, setup_days: int) -> list[dict]:
    if departure <= WEDDING:
        raise ValueError("Partida deve ser depois do casamento")
    # Exploratory simulations can combine 8 Italian and 30 European days;
    # the official TripPlan separately enforces 45–75 days.
    if not 38 <= total_days <= 100 or not 5 <= italy_days <= 20:
        raise ValueError("Duração fora da faixa planejada")
    if not italy_days < initial_vacation_days < total_days:
        raise ValueError("Férias iniciais devem incluir etapa italiana")
    if not 1 <= setup_days <= initial_vacation_days - italy_days:
        raise ValueError("Instalação excede férias na temporada europeia")
    result=[]
    for index in range(total_days):
        day=departure+timedelta(days=index)
        if index < italy_days:
            stage,kind="Itália","Férias · Itália"
        elif index < italy_days+setup_days:
            stage,kind="França","Instalação"
        elif index < initial_vacation_days:
            stage,kind="França","Férias · excursões possíveis"
        elif day.weekday()>=5:
            stage,kind="França","Fim de semana · passeios"
        else:
            stage,kind="França","Trabalho remoto · noite livre a verificar"
        result.append({"day":index+1,"date":day.isoformat(),"weekday":day.strftime("%a"),
                       "stage":stage,"activity":kind,"confirmed":False})
    return result


def french_full_day_available(row:dict,total_days:int)->bool:
    """Consumption on checkout is counted, but not a free full-day outing."""
    return (row["day"]<total_days and row["stage"]=="França"
            and row["activity"]!="Instalação" and "Trabalho remoto" not in row["activity"])


def italy_transfer_days(plan:dict)->set[str]:
    """Calendar dates reserved for arrival, departure or a change of lodging.

    A mismatched legacy proposal is not a reliable source of transfer dates.
    """
    proposal=plan.get("italy_proposal")
    if not proposal or proposal["days"]!=plan["italy_days"]:
        return set()
    indices={0,proposal["rome_nights"],proposal["days"]-1}
    if proposal["naples_nights"]:
        indices.add(proposal["rome_nights"]+proposal["coast_nights"])
    departure=date.fromisoformat(plan["departure_date"])
    return {(departure+timedelta(days=i)).isoformat() for i in indices}
