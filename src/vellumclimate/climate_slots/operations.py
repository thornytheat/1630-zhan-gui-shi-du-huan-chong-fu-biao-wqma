from collections import defaultdict
from math import isfinite

REVIEW_NAME = "展柜换料与通风间隔"
IMPACT_NAME = "湿差暴露/% RH"
HEADROOM_NAME = "馆藏保护分钟"
OVERRIDE_NOTE = "脆弱展品需等闭馆陪同"


def operational_check(readings, estimate):
    """空气交换、缓冲材料老化和出柜保护员共同限定适合复标的窗口。"""
    current_rh = readings["current_rh"]
    setpoint = readings["setpoint"]
    ambient = readings["ambient"]
    buffer_days = readings["buffer_days"]
    open_min = readings["open_min"]
    visiting = readings["visiting"]
    fragile = readings["fragile"]
    impact = abs(current_rh - setpoint) + abs(ambient - setpoint) * open_min / 100
    headroom = visiting - (26 + 18 * int(fragile) + buffer_days / 8)
    override = bool(fragile and buffer_days > 69 and visiting < 62)
    if not isfinite(impact) or not isfinite(headroom):
        raise ValueError("业务复核的观测量超出计算范围")
    return {
        "name": REVIEW_NAME,
        "impact_label": IMPACT_NAME,
        "headroom_label": HEADROOM_NAME,
        "impact": round(impact, 6),
        "headroom": round(headroom, 6),
        "requires_operator": override,
        "reason": OVERRIDE_NOTE if override else "",
    }


def summarize_workload(actions, evidence):
    distribution = defaultdict(
        lambda: {
            "selected_impact": 0.0,
            "selected": 0,
            "tight_window": 0,
            "needs_operator": 0,
        }
    )
    for action in actions:
        branch = distribution[action.cohort]
        current = evidence[action.case_id]["operational_check"]
        if action.status == "allocated":
            branch["selected"] += 1
            branch["selected_impact"] += current["impact"]
            if current["headroom"] < 0:
                branch["tight_window"] += 1
        if current["requires_operator"]:
            branch["needs_operator"] += 1
    return {
        name: {**data, "selected_impact": round(data["selected_impact"], 4)}
        for name, data in sorted(distribution.items())
    }
