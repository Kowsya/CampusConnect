from datetime import date, time

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Ride, RideRequest, User
from ..schemas import (DecisionIn, MatchOut, MyRideOut, RatingIn, RequestOut, RideIn, RideOut,
                       SearchIn, SeatRequestIn)
from ..services import carpool

router = APIRouter(prefix="/api/carpool", tags=["carpool"])


def ride_out(r: Ride) -> RideOut:
    return RideOut(id=r.id, driver_id=r.driver_id, driver_name=r.driver.name, source=r.source, destination=r.destination,
                   ride_date=r.ride_date, ride_time=r.ride_time, available_seats=r.available_seats, status=r.status)


def request_out(q: RideRequest) -> RequestOut:
    return RequestOut(id=q.id, ride=ride_out(q.ride), passenger_id=q.passenger_id, passenger_name=q.passenger.name,
                      seats=q.seats, status=q.status, created_at=q.created_at)


@router.post("/rides", response_model=RideOut, status_code=201)
def offer(data: RideIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return ride_out(carpool.offer_ride(db, user, data))


@router.get("/search", response_model=list[MatchOut])
def search(source: str = Query(min_length=2, max_length=100), destination: str = Query(min_length=2, max_length=100),
           ride_date: date = Query(), ride_time: time = Query(), seats: int = Query(1, ge=1, le=8),
           window_minutes: int = Query(30, ge=0, le=180),
           user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = SearchIn(source=source, destination=destination, ride_date=ride_date, ride_time=ride_time,
                 seats=seats, window_minutes=window_minutes)
    return [MatchOut(ride=ride_out(r), score=m.score, breakdown=m.breakdown) for r, m in carpool.search(db, user, q)]


@router.get("/rides/mine", response_model=list[MyRideOut])
def mine(user: User = Depends(current_user), db: Session = Depends(get_db)):
    out = []
    for r in carpool.my_rides(db, user):
        base = ride_out(r).model_dump()
        out.append(MyRideOut(**base, requests=[request_out(q) for q in r.requests]))
    return out


@router.post("/rides/{ride_id}/cancel", response_model=RideOut)
def cancel_ride(ride_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return ride_out(carpool.cancel_ride(db, user, ride_id))


@router.post("/rides/{ride_id}/request", response_model=RequestOut, status_code=201)
def request_seat(ride_id: int, data: SeatRequestIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return request_out(carpool.request_seat(db, user, ride_id, data.seats))


@router.get("/requests/mine", response_model=list[RequestOut])
def my_requests(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [request_out(q) for q in carpool.my_requests(db, user)]


@router.post("/requests/{request_id}/decision", response_model=RequestOut)
def decide(request_id: int, data: DecisionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return request_out(carpool.decide(db, user, request_id, data.accept))


@router.post("/requests/{request_id}/cancel", response_model=RequestOut)
def cancel_request(request_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return request_out(carpool.cancel_request(db, user, request_id))


@router.post("/ratings", status_code=201)
def rate(data: RatingIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    carpool.rate(db, user, data)
    return {"ok": True}
