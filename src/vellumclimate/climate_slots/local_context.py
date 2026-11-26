from collections import defaultdict
from statistics import mean


def _change(item):
    v = item.record.reported
    if None in (v["current_rh"], v["setpoint"], v["ambient"]):
        return None
    return (v["current_rh"] - v["setpoint"]) * (
        1 + abs(v["ambient"] - v["setpoint"]) / 35
    )


def context(current, neighbors, old, score):
    weekday = defaultdict(list)
    for record in old:
        drift = _change(record)
        if drift is not None:
            weekday[record.record.day % 7].append(drift)
    seasonal = weekday[current.record.day % 7]
    life = current.record.reported["buffer_days"]
    cabinet = _change(current)
    shared = [
        case
        for case in neighbors
        if case.record.reported["fragile"] == 1
        and abs(case.record.day - current.record.day) < 2
        and abs(case.record.clock - current.record.clock) < 8
    ]
    overdue = life is not None and life > 64 and len(shared) > 2
    return {
        "decision": "保护员同班需求冲突，先处理馆藏转移许可" if overdue else "",
        "support": len(seasonal),
        "relative_delta": cabinet,
        "weekday_average": mean(seasonal) if seasonal else None,
        "staff_shared": len(shared),
        "planned_buffer_excursion": score,
    }
