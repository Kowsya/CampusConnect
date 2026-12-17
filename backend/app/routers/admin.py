from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import admin_user
from ..errors import DomainError
from ..models import Complaint, Feedback, MentorRequest, User
from ..schemas import STATUSES, ComplaintAdminOut, ComplaintUpdateIn, ReviewReport, RoleUpdateIn, UserOut
from ..services import mentoring
from ..services.review import run_review

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_user)])

MIN_GROUP = 3  # k-anonymity: hide free-text comments until >= 3 students have given feedback for a course


@router.get("/complaints", response_model=list[ComplaintAdminOut])
def list_complaints(status: str | None = Query(None), db: Session = Depends(get_db)):
    q = select(Complaint).order_by(Complaint.id.desc())
    if status:
        if status not in STATUSES:
            raise HTTPException(422, "Invalid status")
        q = q.where(Complaint.status == status)
    return db.scalars(q).all()


@router.patch("/complaints/{complaint_id}", response_model=ComplaintAdminOut)
def update_complaint(complaint_id: int, data: ComplaintUpdateIn, db: Session = Depends(get_db)):
    c = db.get(Complaint, complaint_id)
    if not c:
        raise HTTPException(404, "Complaint not found")
    c.status = data.status
    c.admin_note = data.admin_note
    db.commit()
    return c


@router.get("/feedback/summary")
def feedback_summary(db: Session = Depends(get_db)):
    rows = db.scalars(select(Feedback)).all()
    groups: dict[str, list[Feedback]] = defaultdict(list)
    for f in rows:
        groups[f.course].append(f)
    out = []
    for course, items in sorted(groups.items()):
        n = len(items)
        avg = lambda attr: round(sum(getattr(i, attr) for i in items) / n, 2)  # noqa: E731
        entry = {"course": course, "responses": n, "overall": avg("overall"), "clarity": avg("clarity"),
                 "pace": avg("pace"), "examples": avg("examples"), "practical": avg("practical"), "comments": []}
        if n >= MIN_GROUP:
            entry["comments"] = [{"clear": i.what_clear, "improve": i.what_improve} for i in items if i.what_clear or i.what_improve]
        out.append(entry)
    return out


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    by_status = dict(db.execute(select(Complaint.status, func.count()).group_by(Complaint.status)).all())
    return {"complaints_by_status": by_status, "feedback_total": db.scalar(select(func.count()).select_from(Feedback))}


# ---------------- user / role management (admin has full access everywhere) ----------------
@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.name)).all()


@router.patch("/users/{user_id}/role", response_model=UserOut)
def set_role(user_id: int, data: RoleUpdateIn, db: Session = Depends(get_db)):
    """Promote/demote a user: student <-> staff (mentor/teacher) <-> admin. This is the ONLY
    place a role can change - never self-selected at registration (see routers/auth.py)."""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "User not found")
    user.role = data.role
    db.commit()
    return user


# ---------------- mentoring overview (admin sees and can act on everything) ----------------
@router.get("/mentoring")
def mentoring_overview(db: Session = Depends(get_db)):
    rows = db.scalars(select(MentorRequest)).all()
    return [{"id": r.id, "category": r.category, "status": r.status,
            "student": r.student.name, "staff": r.staff.name if r.staff else None,
            "created_at": r.created_at} for r in rows]


@router.post("/mentoring/{request_id}/assign")
def assign_mentoring(request_id: int, staff_id: int, admin: User = Depends(admin_user), db: Session = Depends(get_db)):
    try:
        mentoring.reassign(db, admin, request_id, staff_id)
    except DomainError as exc:
        raise HTTPException(exc.status, exc.message)
    return {"ok": True}


# ---------------- AI Review (rule-based system health check, no LLM) ----------------
@router.get("/review", response_model=ReviewReport)
def system_review(db: Session = Depends(get_db)):
    return run_review(db)
