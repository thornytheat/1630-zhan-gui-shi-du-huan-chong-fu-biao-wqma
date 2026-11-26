from collections import defaultdict
from math import fsum
from statistics import median

from .linear_math import dot, penalized_fit


def _cabinet_curve(signal):
    return (1.0,) + signal.normalized


def _season(day):
    return day % 7


def train(rows):
    regressors = [_cabinet_curve(row.signal) for row in rows]
    outcomes = [row.y for row in rows]
    coefficients = penalized_fit(regressors, outcomes, [1.0] * len(rows), penalty=3.8)
    readings = defaultdict(lambda: defaultdict(list))
    days = defaultdict(list)
    for row, design in zip(rows, regressors):
        key = row.signal.record.group
        day = row.signal.record.day
        residual = row.y - dot(design, coefficients)
        readings[key][day].append(residual)
        days[_season(day)].append(residual)
    climate = {
        day: median(values) * len(values) / (len(values) + 10)
        for day, values in days.items()
    }
    levels = {}
    for name, history in readings.items():
        level, prior = 0.0, min(history)
        for day, residuals in sorted(history.items()):
            aging = 0.89 ** (day - prior)
            level = level * aging + 0.28 * (
                median(residuals) - climate[_season(day)] - level * aging
            )
            prior = day
        levels[name] = (level, prior)
    return {
        "cabinet_offsets": levels,
        "temperature_policy": coefficients,
        "weekday_bias": climate,
        "data_through": max(row.signal.record.day for row in rows),
    }


def infer(state, signal):
    level, last = state["cabinet_offsets"].get(
        signal.record.group, (0.0, signal.record.day)
    )
    gap = max(signal.record.day - last, 0)
    shift = state["weekday_bias"].get(_season(signal.record.day), 0.0)
    return fsum(
        (
            dot(_cabinet_curve(signal), state["temperature_policy"]),
            level * 0.89**gap,
            shift,
        )
    )


def explain(state):
    return {**state, "lag_decay": 0.89, "day_update": 0.28}
