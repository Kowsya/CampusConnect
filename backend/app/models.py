"""Database tables. NOTE: `complaints` and `feedback` deliberately have NO user column."""
from datetime import date, datetime, time, timezone

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, LargeBinary, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(10), default="student")  # student | staff | admin
    # "staff" covers both mentors (Mentoring module) and teachers (Exams module) - one role,
    # kept simple on purpose. Promoted by an admin; never self-selected at registration.
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


# ---------------- Carpool ----------------
class Ride(Base):
    __tablename__ = "rides"
    id: Mapped[int] = mapped_column(primary_key=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    source: Mapped[str] = mapped_column(String(100))
    destination: Mapped[str] = mapped_column(String(100))
    ride_date: Mapped[date] = mapped_column(Date, index=True)
    ride_time: Mapped[time] = mapped_column(Time)
    available_seats: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(12), default="open")  # open | full | cancelled
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    driver: Mapped[User] = relationship()
    requests: Mapped[list["RideRequest"]] = relationship(back_populates="ride")


class RideRequest(Base):
    __tablename__ = "ride_requests"
    __table_args__ = (UniqueConstraint("ride_id", "passenger_id", name="uq_request_once"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    ride_id: Mapped[int] = mapped_column(ForeignKey("rides.id"), index=True)
    passenger_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    seats: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending|accepted|rejected|cancelled
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    ride: Mapped[Ride] = relationship(back_populates="requests")
    passenger: Mapped[User] = relationship()


class Rating(Base):
    __tablename__ = "ratings"
    __table_args__ = (UniqueConstraint("ride_id", "from_user_id", "to_user_id", name="uq_rating_once"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    ride_id: Mapped[int] = mapped_column(ForeignKey("rides.id"))
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    rating: Mapped[int] = mapped_column(Integer)
    review: Mapped[str] = mapped_column(String(300), default="")


# ---------------- Student Voice (anonymous by design) ----------------
class Complaint(Base):
    __tablename__ = "complaints"
    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(15), default="Pending")
    tracking_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # sha256(tracking code)
    created_on: Mapped[date] = mapped_column(Date, default=lambda: _now().date())  # date only, no timestamp
    admin_note: Mapped[str | None] = mapped_column(Text, nullable=True)


class Feedback(Base):
    __tablename__ = "feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    course: Mapped[str] = mapped_column(String(100), index=True)
    lecture_topic: Mapped[str] = mapped_column(String(150), default="")
    overall: Mapped[int] = mapped_column(Integer)
    clarity: Mapped[int] = mapped_column(Integer)
    pace: Mapped[int] = mapped_column(Integer)
    examples: Mapped[int] = mapped_column(Integer)
    practical: Mapped[int] = mapped_column(Integer)
    what_clear: Mapped[str] = mapped_column(Text, default="")
    what_improve: Mapped[str] = mapped_column(Text, default="")
    created_on: Mapped[date] = mapped_column(Date, default=lambda: _now().date())


# ---------------- Study assistant ----------------
class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    filename: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer)
    pages: Mapped[int] = mapped_column(Integer)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    summary: Mapped["Summary"] = relationship(back_populates="document", uselist=False)


class Summary(Base):
    __tablename__ = "summaries"
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), unique=True)
    summary: Mapped[str] = mapped_column(Text)
    important_points: Mapped[list] = mapped_column(JSON)
    keywords: Mapped[list] = mapped_column(JSON)
    provider: Mapped[str] = mapped_column(String(60))
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    document: Mapped[Document] = relationship(back_populates="summary")


# ---------------- Mentoring ----------------
class MentorRequest(Base):
    __tablename__ = "mentor_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    category: Mapped[str] = mapped_column(String(30))  # e.g. "Cannot Code", "Career Guidance", "Other"
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="Open")  # Open | In Progress | Resolved | Unassigned
    assigned_staff_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    response: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
    student: Mapped[User] = relationship(foreign_keys=[student_id])
    staff: Mapped[User | None] = relationship(foreign_keys=[assigned_staff_id])


# ---------------- Exams / answer keys / marks ----------------
class Exam(Base):
    __tablename__ = "exams"
    id: Mapped[int] = mapped_column(primary_key=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    subject: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(150))
    max_marks: Mapped[int] = mapped_column(Integer)
    answer_key_text: Mapped[str] = mapped_column(Text, default="")  # pasted, or extracted from an uploaded PDF
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    staff: Mapped[User] = relationship()
    marks: Mapped[list["ExamMark"]] = relationship(back_populates="exam")


class ExamMark(Base):
    __tablename__ = "exam_marks"
    __table_args__ = (UniqueConstraint("exam_id", "student_id", name="uq_one_mark_per_student"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    marks_obtained: Mapped[int] = mapped_column(Integer)
    remarks: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    exam: Mapped[Exam] = relationship(back_populates="marks")
    student: Mapped[User] = relationship()


# ---------------- Question paper repository ----------------
class QuestionPaper(Base):
    __tablename__ = "question_papers"
    id: Mapped[int] = mapped_column(primary_key=True)
    uploader_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    program: Mapped[str] = mapped_column(String(30), index=True)  # the "folder" - fixed list, see schemas.PROGRAMS
    subject: Mapped[str] = mapped_column(String(100))
    semester: Mapped[str] = mapped_column(String(20), default="")
    title: Mapped[str] = mapped_column(String(150))
    filename: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer)
    file_blob: Mapped[bytes] = mapped_column(LargeBinary)  # stored IN the database - works the same on
    # SQLite or Postgres and needs no separate file storage/bucket, unlike the Study module's PDFs
    # (which are intentionally never kept - see services/pdf.py). Question papers are meant to be
    # shared and re-downloaded, so keeping them is the point here.
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    uploader: Mapped[User] = relationship()
