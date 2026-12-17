from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import User
from ..ratelimit import limiter
from ..schemas import PROGRAMS, PaperMeta, Program
from ..services import papers
from ..services.sanitize import clean_text

router = APIRouter(prefix="/api/papers", tags=["question-papers"])


def _meta(p) -> PaperMeta:
    return PaperMeta(id=p.id, program=p.program, subject=p.subject, semester=p.semester, title=p.title,
                     filename=p.filename, size_bytes=p.size_bytes, uploaded_by=p.uploader.name, uploaded_at=p.uploaded_at)


@router.post("/upload", response_model=PaperMeta, status_code=201)
def upload(program: Program = Form(...), subject: str = Form(..., min_length=2, max_length=100),
          semester: str = Form(default="", max_length=20), title: str = Form(..., min_length=2, max_length=150),
          file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    limiter.check(f"paper_upload:{user.id}", 20, 3600)
    data = file.file.read(papers.MAX_PAPER_BYTES + 1)
    paper = papers.upload(db, user, program, clean_text(subject), clean_text(semester), clean_text(title), file.filename, data)
    return _meta(paper)


@router.get("", response_model=list[PaperMeta])
def list_papers(program: str | None = Query(None), subject: str | None = Query(None),
                _user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [_meta(p) for p in papers.list_papers(db, program, subject)]


@router.get("/programs", response_model=list[str])
def list_programs(_user: User = Depends(current_user)):
    return list(PROGRAMS)


@router.get("/{paper_id}/download")
def download(paper_id: int, _user: User = Depends(current_user), db: Session = Depends(get_db)):
    paper = papers.get_for_download(db, paper_id)
    return Response(content=paper.file_blob, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{paper.filename}"'})


@router.delete("/{paper_id}")
def delete(paper_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    papers.delete(db, user, paper_id)
    return {"ok": True}
