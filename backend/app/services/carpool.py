"""Carpool use-cases. Routers call these; all business rules live here (deep module)."""
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..errors import DomainError
from ..models import Rating, Ride, RideRequest, User
from ..schemas import RatingIn, RideIn, SearchIn
from .matching import MIN_SCORE, MatchQuery, RideView, score_ride


def offer_ride(db: Session, driver: User, data: RideIn) -> Ride:
    ride = Ride(driver_id=driver.id, source=data.source, destination=data.destination,
                ride_date=data.ride_date, ride_time=data.ride_time, available_seats=data.seats)
    db.add(ride)
    db.commit()
    return ride


def search(db: Session, user: User, q: SearchIn) -> list[tuple[Ride, object]]:
    rides = db.scalars(
        select(Ride).options(joinedload(Ride.driver))
        .where(Ride.status == "open", Ride.driver_id != user.id,
               Ride.available_seats >= q.seats,
               Ride.ride_date >= max(date.today(), q.ride_date - timedelta(days=1)),
               Ride.ride_date <= q.ride_date + timedelta(days=1))
    ).all()
    query = MatchQuery(q.source, q.destination, q.ride_date, q.ride_time, q.seats, q.window_minutes)
    scored = [(r, score_ride(query, RideView(r.source, r.destination, r.ride_date, r.ride_time, r.available_seats)))
              for r in rides]
    scored = [(r, m) for r, m in scored if m.score >= MIN_SCORE]
    return sorted(scored, key=lambda pair: -pair[1].score)


def request_seat(db: Session, user: User, ride_id: int, seats: int) -> RideRequest:
    ride = db.get(Ride, ride_id)
    if not ride or ride.status != "open":
        raise DomainError("Ride not available", 404)
    if ride.driver_id == user.id:
        raise DomainError("You cannot request a seat on your own ride", 400)
    if seats > ride.available_seats:
        raise DomainError("Not enough seats available", 409)
    existing = db.scalar(select(RideRequest).where(RideRequest.ride_id == ride_id, RideRequest.passenger_id == user.id))
    if existing and existing.status in ("pending", "accepted"):
        raise DomainError("You already have an active request for this ride", 409)
    if existing:  # re-request after reject/cancel reuses the row (unique constraint)
        existing.status, existing.seats = "pending", seats
        req = existing
    else:
        req = RideRequest(ride_id=ride_id, passenger_id=user.id, seats=seats)
        db.add(req)
    db.commit()
    return req


def decide(db: Session, driver: User, request_id: int, accept: bool) -> RideRequest:
    req = db.get(RideRequest, request_id)
    ride = db.execute(select(Ride).where(Ride.id == req.ride_id).with_for_update()).scalar_one() if req else None
    # 404 (not 403) so drivers can't probe other people's request ids
    if not req or ride.driver_id != driver.id:
        raise DomainError("Request not found", 404)
    if req.status != "pending":
        raise DomainError("Request already handled", 409)
    if accept:
        if ride.status != "open" or req.seats > ride.available_seats:
            raise DomainError("Not enough seats left", 409)
        ride.available_seats -= req.seats
        if ride.available_seats == 0:
            ride.status = "full"
        req.status = "accepted"
    else:
        req.status = "rejected"
    db.commit()
    return req


def cancel_request(db: Session, user: User, request_id: int) -> RideRequest:
    req = db.get(RideRequest, request_id)
    if not req or req.passenger_id != user.id:
        raise DomainError("Request not found", 404)
    if req.status not in ("pending", "accepted"):
        raise DomainError("Request cannot be cancelled", 409)
    if req.status == "accepted":
        ride = db.execute(select(Ride).where(Ride.id == req.ride_id).with_for_update()).scalar_one()
        ride.available_seats += req.seats
        if ride.status == "full":
            ride.status = "open"
    req.status = "cancelled"
    db.commit()
    return req


def cancel_ride(db: Session, driver: User, ride_id: int) -> Ride:
    ride = db.get(Ride, ride_id)
    if not ride or ride.driver_id != driver.id:
        raise DomainError("Ride not found", 404)
    ride.status = "cancelled"
    for r in ride.requests:
        if r.status in ("pending", "accepted"):
            r.status = "cancelled"
    db.commit()
    return ride


def my_rides(db: Session, user: User) -> list[Ride]:
    return db.scalars(select(Ride).options(joinedload(Ride.driver), joinedload(Ride.requests).joinedload(RideRequest.passenger))
                      .where(Ride.driver_id == user.id).order_by(Ride.ride_date.desc())).unique().all()


def my_requests(db: Session, user: User) -> list[RideRequest]:
    return db.scalars(select(RideRequest).options(joinedload(RideRequest.ride).joinedload(Ride.driver), joinedload(RideRequest.passenger))
                      .where(RideRequest.passenger_id == user.id).order_by(RideRequest.created_at.desc())).unique().all()


def rate(db: Session, user: User, data: RatingIn) -> Rating:
    ride = db.get(Ride, data.ride_id)
    if not ride:
        raise DomainError("Ride not found", 404)
    accepted = {r.passenger_id for r in ride.requests if r.status == "accepted"}
    participants = accepted | {ride.driver_id}
    if user.id not in participants or data.to_user_id not in participants or user.id == data.to_user_id:
        raise DomainError("You can only rate other people who shared this ride", 403)
    if db.scalar(select(Rating).where(Rating.ride_id == ride.id, Rating.from_user_id == user.id, Rating.to_user_id == data.to_user_id)):
        raise DomainError("You already rated this person for this ride", 409)
    rating = Rating(ride_id=ride.id, from_user_id=user.id, to_user_id=data.to_user_id, rating=data.rating, review=data.review)
    db.add(rating)
    db.commit()
    return rating
