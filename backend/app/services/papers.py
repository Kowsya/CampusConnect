"""Question paper repository. Any logged-in user (student/staff/admin) can upload a PDF into a
fixed "folder" (program). Files are validated (magic bytes, size) exactly like the Study module's
uploads, but - unlike Study - are deliberately KEPT, because the whole point is other people
downloading them later. Stored as a BLOB in the same database (SQLite or Postgres), so no separate
file storage service is needed."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import DomainError
from ..models import QuestionPaper, User
from .pdf import safe_filename, validate_pdf_bytes

MAX_PAPER_BYTES = 15 * 1024 * 1024


def upload(db: Session, uploader: User, program: str, subject: str, semester: str, title: str,
           filename: str | None, data: bytes) -> QuestionPaper:
    if len(data) > MAX_PAPER_BYTES:
        raise DomainError(f"File too large (max {MAX_PAPER_BYTES // 1024 // 1024} MB)", 413)
    validate_pdf_bytes(filename, data)  # extension + %PDF- magic bytes, same check as Study uploads
    paper = QuestionPaper(uploader_id=uploader.id, program=program, subject=subject, semester=semester,
                          title=title, filename=safe_filename(filename), size_bytes=len(data), file_blob=data)
    db.add(paper)
    db.commit()
    return paper


def list_papers(db: Session, program: str | None, subject: str | None) -> list[QuestionPaper]:
    q = select(QuestionPaper).order_by(QuestionPaper.uploaded_at.desc())
    if program:
        q = q.where(QuestionPaper.program == program)
    if subject:
        q = q.where(QuestionPaper.subject.ilike(f"%{subject}%"))
    return db.scalars(q).all()


def get_for_download(db: Session, paper_id: int) -> QuestionPaper:
    paper = db.get(QuestionPaper, paper_id)
    if not paper:
        raise DomainError("Question paper not found", 404)
    return paper


def delete(db: Session, user: User, paper_id: int) -> None:
    paper = db.get(QuestionPaper, paper_id)
    if not paper:
        raise DomainError("Question paper not found", 404)
    if user.role != "admin" and paper.uploader_id != user.id:
        raise DomainError("Question paper not found", 404)  # hide existence from non-owners
    db.delete(paper)
    db.commit()
