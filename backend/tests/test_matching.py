"""Risk-based tests for the matching engine (business rule: 50/30/10/10 weighting)."""
from datetime import date, time

from app.services.matching import MatchQuery, RideView, place_similarity, score_ride

D = date(2030, 9, 30)


def q(**kw):
    base = dict(source="Panaji", destination="Goa University", ride_date=D, ride_time=time(8, 15), seats=1, window_minutes=30)
    return MatchQuery(**{**base, **kw})


def ride(**kw):
    base = dict(source="Panaji", destination="Goa University", ride_date=D, ride_time=time(8, 15), available_seats=2)
    return RideView(**{**base, **kw})


def test_perfect_match_scores_100():
    assert score_ride(q(), ride()).score == 100


def test_weights_are_50_30_10_10():
    assert score_ride(q(), ride()).breakdown == {"route": 50, "time": 30, "date": 10, "seats": 10}


def test_case_and_spacing_do_not_matter():
    assert place_similarity("  goa   UNIVERSITY ", "Goa University") == 1.0


def test_wrong_destination_is_a_poor_match():
    assert score_ride(q(), ride(destination="Margao Railway Station")).score == 0  # route is a gate


def test_time_inside_window_is_full_points_and_far_time_is_zero():
    assert score_ride(q(), ride(ride_time=time(8, 40))).breakdown["time"] == 30
    far = score_ride(q(), ride(ride_time=time(11, 0)))
    assert far.breakdown["time"] == 0 and far.score == 0  # unusable, not "70% compatible"


def test_time_just_outside_window_loses_some_points():
    t = score_ride(q(), ride(ride_time=time(9, 15))).breakdown["time"]  # 60 min away, 30 min window
    assert 0 < t < 30


def test_next_day_gets_partial_date_points_and_far_date_none():
    assert score_ride(q(), ride(ride_date=date(2030, 10, 1))).breakdown["date"] == 3
    assert score_ride(q(), ride(ride_date=date(2030, 10, 5))).score == 0


def test_not_enough_seats_loses_seat_points():
    assert score_ride(q(seats=3), ride(available_seats=2)).score == 0


def test_score_never_exceeds_100():
    assert 0 <= score_ride(q(), ride()).score <= 100


def test_nickname_and_partial_names_still_match():
    assert score_ride(q(), ride(source="Panjim")).score >= 85
    assert score_ride(q(), ride(destination="Goa University Campus")).score >= 90
