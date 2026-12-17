"""Mentoring module. One rule, kept simple and deterministic (no AI needed to assign a mentor):
a new request goes to whichever staff member currently has the FEWEST open/in-progress requests.
If there is no staff member yet, the request is left Unassigned and shows up for an admin to assign."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..errors import DomainError
from ..models import MentorRequest, User


def _least_loaded_staff(db: Session) -> User | None:
    # Only role == "staff" are auto-assigned mentoring work - admin is for oversight/management,
    # not for soaking up every unassigned request just by existing. Admin can still respond to
    # or manually (re)assign ANY request - see respond()/reassign() below.
    staff = db.scalars(select(User).where(User.role == "staff")).all()
    if not staff:
        return None
    open_counts = dict(db.execute(
        select(MentorRequest.assigned_staff_id, func.count())
        .where(MentorRequest.status.in_(("Open", "In Progress")))
        .group_by(MentorRequest.assigned_staff_id)
    ).all())
    return min(staff, key=lambda s: open_counts.get(s.id, 0))


def submit(db: Session, student: User, category: str, description: str) -> MentorRequest:
    mentor = _least_loaded_staff(db)
    req = MentorRequest(
        student_id=student.id, category=category, description=description,
        status="Open" if mentor else "Unassigned",
        assigned_staff_id=mentor.id if mentor else None,
    )
    db.add(req)
    db.commit()
    return req


def respond(db: Session, staff: User, request_id: int, status: str, response: str) -> MentorRequest:
    req = db.get(MentorRequest, request_id)
    # 404 (not 403) for someone else's assigned request - admin may act on any request though
    if not req or (staff.role != "admin" and req.assigned_staff_id != staff.id):
        raise DomainError("Mentoring request not found", 404)
    req.status = status
    req.response = response
    if staff.role == "admin" and req.assigned_staff_id is None:
        req.assigned_staff_id = staff.id
    db.commit()
    return req


def reassign(db: Session, admin: User, request_id: int, staff_id: int) -> MentorRequest:
    """Admin-only manual (re)assignment - used for Unassigned requests, or to rebalance."""
    req = db.get(MentorRequest, request_id)
    staff = db.get(User, staff_id)
    if not req:
        raise DomainError("Mentoring request not found", 404)
    if not staff or staff.role not in ("staff", "admin"):
        raise DomainError("Target user is not a staff member", 422)
    req.assigned_staff_id = staff.id
    if req.status == "Unassigned":
        req.status = "Open"
    db.commit()
    return req
