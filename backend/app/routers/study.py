from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..config import settings
from ..database import get_db
from ..deps import current_user
from ..errors import DomainError
from ..models import Document, Summary, User
from ..ratelimit import limiter
from ..schemas import NoteOut
from ..services import pdf, summarizer

router = APIRouter(prefix="/api/study", tags=["study"])


def note_out(d: Document) -> NoteOut:
    s = d.summary
    return NoteOut(id=d.id, filename=d.filename, pages=d.pages, summary=s.summary, important_points=s.important_points,
                   keywords=s.keywords, provider=s.provider, latency_ms=s.latency_ms, uploaded_at=d.uploaded_at)


@router.post("/upload", response_model=NoteOut, status_code=201)
def upload(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    limiter.check(f"upload:{user.id}", 10, 3600)
    data = file.file.read(settings.max_pdf_bytes + 1)  # bounded read
    if len(data) > settings.max_pdf_bytes:
        raise DomainError(f"File too large (max {settings.max_pdf_bytes // 1024 // 1024} MB)", 413)
    pdf.validate_pdf_bytes(file.filename, data)
    text, pages = pdf.extract_text(data)
    result = summarizer.summarize(text)
    doc = Document(user_id=user.id, filename=pdf.safe_filename(file.filename), size_bytes=len(data), pages=pages)
    doc.summary = Summary(summary=result.summary, important_points=result.important_points, keywords=result.keywords,
                          provider=result.provider, latency_ms=result.latency_ms)
    db.add(doc)
    db.commit()
    return note_out(doc)


@router.get("/documents", response_model=list[NoteOut])
def list_notes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    docs = db.scalars(select(Document).options(joinedload(Document.summary)).where(Document.user_id == user.id)
                      .order_by(Document.uploaded_at.desc())).unique().all()
    return [note_out(d) for d in docs]


@router.get("/documents/{doc_id}", response_model=NoteOut)
def get_note(doc_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d or d.user_id != user.id:  # owner check; 404 hides existence
        raise HTTPException(404, "Not found")
    return note_out(d)
