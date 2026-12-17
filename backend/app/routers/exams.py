from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..config import settings
from ..database import get_db
from ..deps import current_user, staff_user
from ..errors import DomainError
from ..models import Exam, ExamMark, User
from ..schemas import ExamIn, ExamOut, MarkIn, MarkOut
from ..services import exams
from ..services.pdf import extract_text, validate_pdf_bytes

router = APIRouter(prefix="/api/exams", tags=["exams"])


def _exam_out(e: Exam) -> ExamOut:
    return ExamOut(id=e.id, subject=e.subject, title=e.title, max_marks=e.max_marks,
                   answer_key_text=e.answer_key_text, created_at=e.created_at, marks_entered=len(e.marks))


@router.post("", response_model=ExamOut, status_code=201)
def create_exam(data: ExamIn, staff: User = Depends(staff_user), db: Session = Depends(get_db)):
    exam = exams.create_exam(db, staff, data.subject, data.title, data.max_marks, data.answer_key_text)
    return _exam_out(exam)


@router.post("/from-pdf", response_model=ExamOut, status_code=201)
def create_exam_from_pdf(subject: str = Form(..., min_length=2, max_length=100),
                         title: str = Form(..., min_length=2, max_length=150),
                         max_marks: int = Form(..., ge=1, le=1000),
                         file: UploadFile = File(...),
                         staff: User = Depends(staff_user), db: Session = Depends(get_db)):
    """Same as POST /api/exams, but the answer key text is extracted from an uploaded PDF
    (pure text extraction, no LLM call - the same pdf.py used by the Study module)."""
    data = file.file.read(settings.max_pdf_bytes + 1)
    if len(data) > settings.max_pdf_bytes:
        raise DomainError(f"File too large (max {settings.max_pdf_bytes // 1024 // 1024} MB)", 413)
    validate_pdf_bytes(file.filename, data)
    text, _pages = extract_text(data)
    exam = exams.create_exam(db, staff, subject, title, max_marks, text)
    return _exam_out(exam)


@router.get("/mine", response_model=list[ExamOut])
def my_created_exams(staff: User = Depends(staff_user), db: Session = Depends(get_db)):
    return [_exam_out(e) for e in exams.my_exams(db, staff)]


@router.get("/marks/mine", response_model=list[MarkOut])
def my_marks(user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Declared BEFORE /{exam_id}/marks on purpose: FastAPI matches routes in order, and a
    # static path like this one must come before a dynamic path at the same depth, or
    # "marks/mine" would be swallowed as an attempted (and invalid) exam_id.
    rows = exams.my_marks(db, user)
    return [MarkOut(id=m.id, exam_id=m.exam.id, exam_subject=m.exam.subject, exam_title=m.exam.title,
                    max_marks=m.exam.max_marks, marks_obtained=m.marks_obtained, remarks=m.remarks,
                    answer_key_text=m.exam.answer_key_text) for m in rows]


@router.post("/{exam_id}/marks", status_code=201)
def set_mark(exam_id: int, data: MarkIn, staff: User = Depends(staff_user), db: Session = Depends(get_db)):
    exams.set_mark(db, staff, exam_id, data.student_email, data.marks_obtained, data.remarks)
    return {"ok": True}


@router.get("/{exam_id}/marks", response_model=list[MarkOut])
def list_marks(exam_id: int, staff: User = Depends(staff_user), db: Session = Depends(get_db)):
    exam = db.get(Exam, exam_id)
    if not exam or (staff.role != "admin" and exam.staff_id != staff.id):
        raise DomainError("Exam not found", 404)
    rows = db.scalars(select(ExamMark).options(joinedload(ExamMark.student)).where(ExamMark.exam_id == exam_id)).all()
    return [MarkOut(id=m.id, exam_id=exam.id, exam_subject=exam.subject, exam_title=exam.title,
                    max_marks=exam.max_marks, marks_obtained=m.marks_obtained, remarks=m.remarks,
                    student_name=m.student.name, student_email=m.student.email) for m in rows]
