"""Exams / answer-key / marks module. Staff creates an exam (with an answer key - pasted text,
or text extracted from an uploaded PDF using the existing, LLM-free pdf extraction service),
then enters marks per student by email. Students can then see their mark + the answer key."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import DomainError
from ..models import Exam, ExamMark, User


def create_exam(db: Session, staff: User, subject: str, title: str, max_marks: int, answer_key_text: str) -> Exam:
    exam = Exam(staff_id=staff.id, subject=subject, title=title, max_marks=max_marks, answer_key_text=answer_key_text)
    db.add(exam)
    db.commit()
    return exam


def my_exams(db: Session, staff: User) -> list[Exam]:
    return db.scalars(select(Exam).where(Exam.staff_id == staff.id).order_by(Exam.created_at.desc())).all()


def set_mark(db: Session, staff: User, exam_id: int, student_email: str, marks_obtained: int, remarks: str) -> ExamMark:
    exam = db.get(Exam, exam_id)
    if not exam or (staff.role != "admin" and exam.staff_id != staff.id):
        raise DomainError("Exam not found", 404)
    if marks_obtained > exam.max_marks:
        raise DomainError(f"Marks cannot exceed max_marks ({exam.max_marks})", 422)
    student = db.scalar(select(User).where(User.email == student_email))
    if not student:
        raise DomainError("No student is registered with that email", 404)
    existing = db.scalar(select(ExamMark).where(ExamMark.exam_id == exam_id, ExamMark.student_id == student.id))
    if existing:
        existing.marks_obtained, existing.remarks = marks_obtained, remarks
        mark = existing
    else:
        mark = ExamMark(exam_id=exam_id, student_id=student.id, marks_obtained=marks_obtained, remarks=remarks)
        db.add(mark)
    db.commit()
    return mark


def my_marks(db: Session, student: User) -> list[ExamMark]:
    return db.scalars(
        select(ExamMark).where(ExamMark.student_id == student.id).order_by(ExamMark.created_at.desc())
    ).all()
