"""Student Voice. Authentication is required (to stop bot spam) but the user is NEVER stored or logged here."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Feedback
from ..ratelimit import client_ip, limiter
from ..schemas import ComplaintCreated, ComplaintIn, ComplaintTrackOut, FeedbackIn
from ..services import complaints

router = APIRouter(prefix="/api/voice", tags=["student-voice"])


@router.post("/complaints", response_model=ComplaintCreated, status_code=201)
def submit_complaint(data: ComplaintIn, request: Request, _=Depends(current_user), db: Session = Depends(get_db)):
    limiter.check(f"complaint:{client_ip(request)}", 5, 3600)  # keyed by IP, not by user id
    code = complaints.submit(db, data.category, data.description)  # note: no user passed in
    return ComplaintCreated(tracking_code=code, message="Save this code - it is the only way to track your complaint.")


@router.get("/complaints/track/{code}", response_model=ComplaintTrackOut)
def track_complaint(code: str, request: Request, db: Session = Depends(get_db)):
    limiter.check(f"track:{client_ip(request)}", 30, 900)
    c = complaints.track(db, code[:40])
    if not c:
        raise HTTPException(404, "No complaint found for that code")
    return ComplaintTrackOut(reference=c.id, category=c.category, status=c.status, created_on=c.created_on, admin_note=c.admin_note)


@router.post("/feedback", status_code=201)
def submit_feedback(data: FeedbackIn, request: Request, _=Depends(current_user), db: Session = Depends(get_db)):
    limiter.check(f"feedback:{client_ip(request)}", 20, 3600)
    db.add(Feedback(**data.model_dump()))
    db.commit()
    return {"ok": True, "message": "Thank you - your feedback is anonymous."}
