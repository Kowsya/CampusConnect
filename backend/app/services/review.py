"""'AI Review' - a rule-based system health reviewer, NOT an LLM.

Your sir asked for "AI that checks if everything is working fine" - since this project
deliberately uses no LLM/external AI for anything except the optional study-notes summariser,
this is implemented the way a classic "expert system" works: a fixed battery of deterministic
rules that inspect the live database and report pass/warn/fail, exactly like an automated
code reviewer checks a pull request against a checklist. No API key, no internet call, no
randomness - the same data always produces the same report, which is also easier to defend
in a viva than "the AI said so".

Add a new rule = add one function below and register it in RULES. Each rule takes the DB
session and returns a ReviewCheck-shaped dict.
"""
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import (Complaint, Document, Exam, ExamMark, Feedback, MentorRequest, QuestionPaper,
                      Rating, Ride, RideRequest, User)


def _check(check: str, status: str, detail: str) -> dict:
    return {"check": check, "status": status, "detail": detail}


# ---------------- structural / data-integrity rules ----------------
def rule_anonymity_schema(db: Session) -> dict:
    """The complaints/feedback tables must still have no column that could identify a student."""
    bad_cols = {"user_id", "student_id", "author_id", "email", "ip"}
    for model in (Complaint, Feedback):
        cols = {c.name for c in model.__table__.columns}
        if cols & bad_cols:
            return _check("Anonymity schema", "fail", f"{model.__tablename__} has an identifying column: {cols & bad_cols}")
    return _check("Anonymity schema", "pass", "complaints/feedback have no user-identifying column")


def rule_password_hashes(db: Session) -> dict:
    """Every stored password must look like a bcrypt hash, never plain text."""
    bad = db.scalars(select(User.email).where(~User.password_hash.like("$2%"))).all()
    if bad:
        return _check("Password hashing", "fail", f"{len(bad)} account(s) do not have a bcrypt hash")
    return _check("Password hashing", "pass", "all stored passwords are bcrypt hashes")


def rule_orphan_ride_requests(db: Session) -> dict:
    orphans = db.scalar(select(func.count()).select_from(RideRequest).outerjoin(Ride, RideRequest.ride_id == Ride.id).where(Ride.id.is_(None)))
    if orphans:
        return _check("Carpool referential integrity", "fail", f"{orphans} ride_request row(s) point at a missing ride")
    return _check("Carpool referential integrity", "pass", "every ride request points at a real ride")


def rule_seat_accounting(db: Session) -> dict:
    """A ride's available_seats must never have gone negative."""
    bad = db.scalar(select(func.count()).select_from(Ride).where(Ride.available_seats < 0))
    if bad:
        return _check("Seat accounting", "fail", f"{bad} ride(s) have negative available_seats")
    return _check("Seat accounting", "pass", "no ride has negative available seats")


def rule_question_papers_are_pdfs(db: Session) -> dict:
    papers = db.scalars(select(QuestionPaper)).all()
    bad = [p.id for p in papers if not p.file_blob.startswith(b"%PDF-")]
    if bad:
        return _check("Question paper integrity", "fail", f"paper id(s) {bad} do not start with a valid PDF header")
    return _check("Question paper integrity", "pass", f"{len(papers)} question paper(s) checked, all valid PDFs")


# ---------------- workflow / "is anything stuck" rules ----------------
def rule_stale_complaints(db: Session) -> dict:
    cutoff = date.today() - timedelta(days=7)
    stale = db.scalar(select(func.count()).select_from(Complaint).where(Complaint.status == "Pending", Complaint.created_on < cutoff))
    if stale:
        return _check("Complaint response time", "warn", f"{stale} complaint(s) still Pending after 7+ days")
    return _check("Complaint response time", "pass", "no complaint has been Pending for more than 7 days")


def rule_mentoring_coverage(db: Session) -> dict:
    unassigned = db.scalar(select(func.count()).select_from(MentorRequest).where(MentorRequest.status == "Unassigned"))
    staff_count = db.scalar(select(func.count()).select_from(User).where(User.role == "staff"))
    if unassigned and staff_count == 0:
        return _check("Mentoring coverage", "warn", f"{unassigned} request(s) unassigned - no staff accounts exist yet; promote one in Admin")
    if unassigned:
        return _check("Mentoring coverage", "warn", f"{unassigned} request(s) left unassigned despite staff existing - check manually")
    return _check("Mentoring coverage", "pass", "every mentoring request has an assigned staff member")


def rule_mentoring_response_time(db: Session) -> dict:
    cutoff = date.today() - timedelta(days=5)
    stale = db.scalars(select(MentorRequest).where(MentorRequest.status.in_(("Open", "In Progress")))).all()
    slow = [r for r in stale if r.created_at.date() < cutoff]
    if slow:
        return _check("Mentoring response time", "warn", f"{len(slow)} request(s) open 5+ days without resolution")
    return _check("Mentoring response time", "pass", "no mentoring request has been open for more than 5 days")


def rule_exams_without_marks(db: Session) -> dict:
    exams = db.scalars(select(Exam)).all()
    empty = [e.id for e in exams if db.scalar(select(func.count()).select_from(ExamMark).where(ExamMark.exam_id == e.id)) == 0]
    if empty:
        return _check("Exams without marks", "warn", f"exam id(s) {empty} have an answer key but no marks entered yet")
    return _check("Exams without marks", "pass", f"{len(exams)} exam(s) checked, all have at least one mark entered" if exams else "no exams created yet")


def rule_unrated_completed_rides(db: Session) -> dict:
    accepted_requests = db.scalar(select(func.count()).select_from(RideRequest).where(RideRequest.status == "accepted"))
    ratings_given = db.scalar(select(func.count()).select_from(Rating))
    if accepted_requests and ratings_given == 0:
        return _check("Carpool rating uptake", "warn", f"{accepted_requests} accepted ride(s) but zero ratings given so far")
    return _check("Carpool rating uptake", "pass", f"{ratings_given} rating(s) recorded")


def rule_study_usage(db: Session) -> dict:
    docs = db.scalar(select(func.count()).select_from(Document))
    return _check("Study module usage", "pass" if docs else "warn",
                  f"{docs} lecture PDF(s) summarised so far" if docs else "no PDFs uploaded yet - try the Study module")


RULES = [
    rule_anonymity_schema, rule_password_hashes, rule_orphan_ride_requests, rule_seat_accounting,
    rule_question_papers_are_pdfs, rule_stale_complaints, rule_mentoring_coverage,
    rule_mentoring_response_time, rule_exams_without_marks, rule_unrated_completed_rides, rule_study_usage,
]


def run_review(db: Session) -> dict:
    checks = [rule(db) for rule in RULES]
    statuses = {c["status"] for c in checks}
    overall = "fail" if "fail" in statuses else "warn" if "warn" in statuses else "pass"
    return {"overall": overall, "checks": checks}
