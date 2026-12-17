from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..deps import current_user, staff_user
from ..models import MentorRequest, User
from ..schemas import MentorRequestIn, MentorRequestOut, MentorRespondIn
from ..services import mentoring

router = APIRouter(prefix="/api/mentoring", tags=["mentoring"])


def _out(r: MentorRequest, *, with_names: bool) -> MentorRequestOut:
    return MentorRequestOut(
        id=r.id, category=r.category, description=r.description, status=r.status,
        student_name=r.student.name if with_names else None,
        staff_name=(r.staff.name if r.staff else None) if with_names else None,
        response=r.response, created_at=r.created_at, updated_at=r.updated_at,
    )


@router.post("/requests", response_model=MentorRequestOut, status_code=201)
def submit(data: MentorRequestIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    req = mentoring.submit(db, user, data.category, data.description)
    db.refresh(req)
    return _out(req, with_names=True)


@router.get("/requests/mine", response_model=list[MentorRequestOut])
def mine(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(MentorRequest).options(joinedload(MentorRequest.staff), joinedload(MentorRequest.student))
                      .where(MentorRequest.student_id == user.id).order_by(MentorRequest.created_at.desc())).unique().all()
    return [_out(r, with_names=True) for r in rows]


@router.get("/assigned", response_model=list[MentorRequestOut])
def assigned(staff: User = Depends(staff_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(MentorRequest).options(joinedload(MentorRequest.student), joinedload(MentorRequest.staff))
                      .where(MentorRequest.assigned_staff_id == staff.id).order_by(MentorRequest.created_at.desc())).unique().all()
    return [_out(r, with_names=True) for r in rows]


@router.post("/requests/{request_id}/respond", response_model=MentorRequestOut)
def respond(request_id: int, data: MentorRespondIn, staff: User = Depends(staff_user), db: Session = Depends(get_db)):
    req = mentoring.respond(db, staff, request_id, data.status, data.response)
    db.refresh(req)
    return _out(req, with_names=True)
