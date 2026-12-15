"""Evaluación de una meta y escritura de la fila común a web y Discord."""
from typing import NamedTuple


class Score(NamedTuple):
    met: bool
    points: float
    units: int = 0
    rate: float = 0


def optional_number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def evaluate(rule, value):
    ascending = rule.get("Tipo", "+") == "+"
    target = float(rule.get("Meta") or 0)
    points = float(rule.get("Puntos") or 0)
    if (value >= target if ascending else value <= target):
        return Score(True, points)

    unit = optional_number(rule.get("PenaltyUnit"))
    rate = optional_number(rule.get("PenaltyPerUnit"))
    if unit and rate:
        deficit = target - value if ascending else value - target
        units = int(deficit // unit)
        if units > 0:
            return Score(False, -abs(units * rate), units, rate)

    limit = optional_number(rule.get("Antimeta"))
    exceeded = limit is not None and (value < limit if ascending else value > limit)
    return Score(False, -abs(points) if exceeded else 0)


def record_habit(sheet, user, day, habit, value, rule):
    score = evaluate(rule, value)
    sheet.append_row([user, day, habit.capitalize(), value, int(score.met), score.points])
    return score


def record_measurement(sheet, user, day, habit, value):
    sheet.append_row([user, day, habit.capitalize(), value, "", ""])


def adjusted_target(current, kind, condition):
    if kind in ("racha", "porcentaje", "efectividad"):
        return round(current*1.1, 2)
    if kind == "valor" and condition:
        return round(current*condition, 2)
    return None
