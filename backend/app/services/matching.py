"""Ride matching - a DEEP module: one small public function, all scoring rules hidden inside.

Score = route 50% + time 30% + date 10% + seats 10%   (spec from the project brief)
Decision: route, date, time and seats are also GATES - weights only rank the feasible rides.
"""
import re
from dataclasses import dataclass
from datetime import date, time
from difflib import SequenceMatcher

WEIGHTS = {"route": 50, "time": 30, "date": 10, "seats": 10}
MIN_SCORE = 50
ROUTE_GATE = 0.6  # below this the trip is simply a different route, however well time/date/seats line up


@dataclass(frozen=True)
class MatchQuery:
    source: str
    destination: str
    ride_date: date
    ride_time: time
    seats: int = 1
    window_minutes: int = 30


@dataclass(frozen=True)
class RideView:
    source: str
    destination: str
    ride_date: date
    ride_time: time
    available_seats: int


@dataclass(frozen=True)
class MatchResult:
    score: int
    breakdown: dict


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", text.lower())).strip()


def place_similarity(a: str, b: str) -> float:
    a, b = _norm(a), _norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    ta, tb = set(a.split()), set(b.split())
    jaccard = len(ta & tb) / len(ta | tb)
    contained = 0.9 if (a in b or b in a) else 0.0
    return max(jaccard, contained, SequenceMatcher(None, a, b).ratio())


def _minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def route_score(q: MatchQuery, r: RideView) -> float:
    s, d = place_similarity(q.source, r.source), place_similarity(q.destination, r.destination)
    return (s * d) ** 0.5  # geometric mean: a wrong end of the trip drags the score down hard


def time_score(q: MatchQuery, r: RideView) -> float:
    diff = abs(_minutes(q.ride_time) - _minutes(r.ride_time))
    if diff <= q.window_minutes:
        return 1.0
    return max(0.0, 1.0 - (diff - q.window_minutes) / 60)  # fades to 0 an hour beyond the window


def date_score(q: MatchQuery, r: RideView) -> float:
    gap = abs((q.ride_date - r.ride_date).days)
    return {0: 1.0, 1: 0.3}.get(gap, 0.0)


def seats_score(q: MatchQuery, r: RideView) -> float:
    return 1.0 if r.available_seats >= q.seats else 0.0


def score_ride(q: MatchQuery, r: RideView) -> MatchResult:
    parts = {
        "route": route_score(q, r),
        "time": time_score(q, r),
        "date": date_score(q, r),
        "seats": seats_score(q, r),
    }
    points = {k: round(WEIGHTS[k] * v) for k, v in parts.items()}
    # Hard requirements (found via evals/run_evals.py: precision was 0.57 without them). A ride on the wrong
    # route, day, time or with no free seat is not "70% compatible" - it is not usable at all.
    if parts["route"] < ROUTE_GATE or parts["date"] == 0 or parts["time"] == 0 or parts["seats"] == 0:
        return MatchResult(score=0, breakdown=points)
    return MatchResult(score=min(100, sum(points.values())), breakdown=points)
