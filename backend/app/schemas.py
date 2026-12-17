import re
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationInfo, field_validator, model_validator

from .services.sanitize import clean_text

CATEGORIES = ("Academic", "Infrastructure", "Hostel", "Transport", "Facilities", "Harassment", "Other")
STATUSES = ("Pending", "Under Review", "Resolved", "Rejected")
Category = Literal["Academic", "Infrastructure", "Hostel", "Transport", "Facilities", "Harassment", "Other"]
Status = Literal["Pending", "Under Review", "Resolved", "Rejected"]


class Clean(BaseModel):
    """Base class: every str field is sanitised and stripped automatically."""

    @field_validator("*", mode="before")
    @classmethod
    def _clean(cls, v, info: ValidationInfo):
        if info.field_name == "password":  # never alter secrets
            return v
        return clean_text(v) if isinstance(v, str) else v


# ---- auth ----
class RegisterIn(Clean):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)  # bcrypt limit is 72 bytes

    @field_validator("password")
    @classmethod
    def _strong(cls, v: str) -> str:
        if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
            raise ValueError("Password must contain letters and digits")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    role: str


class AuthOut(BaseModel):
    token: str
    user: UserOut


# ---- carpool ----
class RideIn(Clean):
    source: str = Field(min_length=2, max_length=100)
    destination: str = Field(min_length=2, max_length=100)
    ride_date: date
    ride_time: time
    seats: int = Field(ge=1, le=8)

    @field_validator("ride_date")
    @classmethod
    def _future(cls, v: date) -> date:
        if v < date.today():
            raise ValueError("Ride date cannot be in the past")
        return v

    @model_validator(mode="after")
    def _different(self):
        if self.source.lower() == self.destination.lower():
            raise ValueError("Source and destination must differ")
        return self


class SearchIn(Clean):
    source: str = Field(min_length=2, max_length=100)
    destination: str = Field(min_length=2, max_length=100)
    ride_date: date
    ride_time: time
    seats: int = Field(default=1, ge=1, le=8)
    window_minutes: int = Field(default=30, ge=0, le=180)


class SeatRequestIn(BaseModel):
    seats: int = Field(default=1, ge=1, le=8)


class DecisionIn(BaseModel):
    accept: bool


class RatingIn(Clean):
    ride_id: int
    to_user_id: int
    rating: int = Field(ge=1, le=5)
    review: str = Field(default="", max_length=300)


class RideOut(BaseModel):
    id: int
    driver_id: int
    driver_name: str
    source: str
    destination: str
    ride_date: date
    ride_time: time
    available_seats: int
    status: str


class MatchOut(BaseModel):
    ride: RideOut
    score: int
    breakdown: dict[str, int]


class RequestOut(BaseModel):
    id: int
    ride: RideOut
    passenger_id: int
    passenger_name: str
    seats: int
    status: str
    created_at: datetime


class MyRideOut(RideOut):
    requests: list[RequestOut]


# ---- student voice ----
class ComplaintIn(Clean):
    category: Category
    description: str = Field(min_length=10, max_length=2000)


class ComplaintCreated(BaseModel):
    tracking_code: str
    message: str


class ComplaintTrackOut(BaseModel):
    reference: int
    category: str
    status: str
    created_on: date
    admin_note: str | None


class FeedbackIn(Clean):
    course: str = Field(min_length=2, max_length=100)
    lecture_topic: str = Field(default="", max_length=150)
    overall: int = Field(ge=1, le=5)
    clarity: int = Field(ge=1, le=5)
    pace: int = Field(ge=1, le=5)
    examples: int = Field(ge=1, le=5)
    practical: int = Field(ge=1, le=5)
    what_clear: str = Field(default="", max_length=1000)
    what_improve: str = Field(default="", max_length=1000)


class ComplaintAdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category: str
    description: str
    status: str
    created_on: date
    admin_note: str | None


class ComplaintUpdateIn(Clean):
    status: Status
    admin_note: str | None = Field(default=None, max_length=1000)


# ---- study ----
class NoteOut(BaseModel):
    id: int
    filename: str
    pages: int
    summary: str
    important_points: list[str]
    keywords: list[str]
    provider: str
    latency_ms: int
    uploaded_at: datetime


# ---- mentoring ----
MENTOR_CATEGORIES = ("Cannot Code", "Concept Not Clear", "Project Help", "Career Guidance", "Personal", "Other")
MentorCategory = Literal["Cannot Code", "Concept Not Clear", "Project Help", "Career Guidance", "Personal", "Other"]
MENTOR_STATUSES = ("Open", "In Progress", "Resolved", "Unassigned")


class MentorRequestIn(Clean):
    category: MentorCategory
    description: str = Field(min_length=10, max_length=1000)


class MentorRespondIn(Clean):
    status: Literal["In Progress", "Resolved"]
    response: str = Field(default="", max_length=1500)


class MentorRequestOut(BaseModel):
    id: int
    category: str
    description: str
    status: str
    student_name: str | None = None   # only populated for staff/admin views
    staff_name: str | None = None
    response: str
    created_at: datetime
    updated_at: datetime


# ---- exams / marks ----
class ExamIn(Clean):
    subject: str = Field(min_length=2, max_length=100)
    title: str = Field(min_length=2, max_length=150)
    max_marks: int = Field(ge=1, le=1000)
    answer_key_text: str = Field(default="", max_length=20000)


class ExamOut(BaseModel):
    id: int
    subject: str
    title: str
    max_marks: int
    answer_key_text: str
    created_at: datetime
    marks_entered: int = 0


class MarkIn(Clean):
    student_email: EmailStr
    marks_obtained: int = Field(ge=0)
    remarks: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def _clean_email(self):
        self.student_email = self.student_email.lower()
        return self


class MarkOut(BaseModel):
    id: int
    exam_id: int
    exam_subject: str
    exam_title: str
    max_marks: int
    marks_obtained: int
    remarks: str
    answer_key_text: str = ""
    student_name: str | None = None
    student_email: str | None = None


# ---- question paper repository ----
PROGRAMS = ("MSc AI", "MCA", "MSc Data Science", "MBA", "Other")
Program = Literal["MSc AI", "MCA", "MSc Data Science", "MBA", "Other"]


class PaperMeta(BaseModel):
    id: int
    program: str
    subject: str
    semester: str
    title: str
    filename: str
    size_bytes: int
    uploaded_by: str
    uploaded_at: datetime


# ---- admin: role management + system review ----
class RoleUpdateIn(BaseModel):
    role: Literal["student", "staff", "admin"]


class ReviewCheck(BaseModel):
    check: str
    status: Literal["pass", "warn", "fail"]
    detail: str


class ReviewReport(BaseModel):
    overall: Literal["pass", "warn", "fail"]
    checks: list[ReviewCheck]
