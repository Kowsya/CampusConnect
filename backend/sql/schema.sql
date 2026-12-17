-- CampusConnect schema for PostgreSQL (Neon / Supabase / local).
-- The app also runs CREATE TABLE IF NOT EXISTS via SQLAlchemy on start-up, so this file is optional;
-- run it manually if you want to see/own the schema (recommended for your report).

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(80)  NOT NULL,
    email         VARCHAR(254) NOT NULL UNIQUE,
    password_hash VARCHAR(100) NOT NULL,
    role          VARCHAR(10)  NOT NULL DEFAULT 'student' CHECK (role IN ('student','admin')),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS rides (
    id              SERIAL PRIMARY KEY,
    driver_id       INTEGER NOT NULL REFERENCES users(id),
    source          VARCHAR(100) NOT NULL,
    destination     VARCHAR(100) NOT NULL,
    ride_date       DATE NOT NULL,
    ride_time       TIME NOT NULL,
    available_seats INTEGER NOT NULL CHECK (available_seats BETWEEN 0 AND 8),
    status          VARCHAR(12) NOT NULL DEFAULT 'open' CHECK (status IN ('open','full','cancelled')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_rides_driver ON rides(driver_id);
CREATE INDEX IF NOT EXISTS ix_rides_date   ON rides(ride_date);

CREATE TABLE IF NOT EXISTS ride_requests (
    id           SERIAL PRIMARY KEY,
    ride_id      INTEGER NOT NULL REFERENCES rides(id),
    passenger_id INTEGER NOT NULL REFERENCES users(id),
    seats        INTEGER NOT NULL DEFAULT 1 CHECK (seats BETWEEN 1 AND 8),
    status       VARCHAR(12) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','accepted','rejected','cancelled')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_request_once UNIQUE (ride_id, passenger_id)
);

CREATE TABLE IF NOT EXISTS ratings (
    id           SERIAL PRIMARY KEY,
    ride_id      INTEGER NOT NULL REFERENCES rides(id),
    from_user_id INTEGER NOT NULL REFERENCES users(id),
    to_user_id   INTEGER NOT NULL REFERENCES users(id),
    rating       INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    review       VARCHAR(300) NOT NULL DEFAULT '',
    CONSTRAINT uq_rating_once UNIQUE (ride_id, from_user_id, to_user_id)
);

-- ANONYMOUS BY DESIGN: no user_id / email / IP / timestamp-with-time column in these two tables.
CREATE TABLE IF NOT EXISTS complaints (
    id            SERIAL PRIMARY KEY,
    category      VARCHAR(20) NOT NULL,
    description   TEXT NOT NULL,
    status        VARCHAR(15) NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending','Under Review','Resolved','Rejected')),
    tracking_hash CHAR(64) NOT NULL UNIQUE,      -- sha256 of the code the student keeps
    created_on    DATE NOT NULL DEFAULT CURRENT_DATE,
    admin_note    TEXT
);

CREATE TABLE IF NOT EXISTS feedback (
    id            SERIAL PRIMARY KEY,
    course        VARCHAR(100) NOT NULL,
    lecture_topic VARCHAR(150) NOT NULL DEFAULT '',
    overall       INTEGER NOT NULL CHECK (overall   BETWEEN 1 AND 5),
    clarity       INTEGER NOT NULL CHECK (clarity   BETWEEN 1 AND 5),
    pace          INTEGER NOT NULL CHECK (pace      BETWEEN 1 AND 5),
    examples      INTEGER NOT NULL CHECK (examples  BETWEEN 1 AND 5),
    practical     INTEGER NOT NULL CHECK (practical BETWEEN 1 AND 5),
    what_clear    TEXT NOT NULL DEFAULT '',
    what_improve  TEXT NOT NULL DEFAULT '',
    created_on    DATE NOT NULL DEFAULT CURRENT_DATE
);
CREATE INDEX IF NOT EXISTS ix_feedback_course ON feedback(course);

CREATE TABLE IF NOT EXISTS documents (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    filename    VARCHAR(120) NOT NULL,
    size_bytes  INTEGER NOT NULL,
    pages       INTEGER NOT NULL,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_documents_user ON documents(user_id);

CREATE TABLE IF NOT EXISTS summaries (
    id               SERIAL PRIMARY KEY,
    document_id      INTEGER NOT NULL UNIQUE REFERENCES documents(id) ON DELETE CASCADE,
    summary          TEXT NOT NULL,
    important_points JSON NOT NULL,
    keywords         JSON NOT NULL,
    provider         VARCHAR(60) NOT NULL,
    latency_ms       INTEGER NOT NULL DEFAULT 0,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Optional: create the admin manually instead of using ADMIN_EMAIL/ADMIN_PASSWORD env vars.
-- Generate the hash locally:  python -c "import bcrypt;print(bcrypt.hashpw(b'YourPass123',bcrypt.gensalt()).decode())"
-- INSERT INTO users(name,email,password_hash,role) VALUES ('Administrator','admin@yourcampus.edu','<hash>','admin');

-- Sanity checks after setup:
-- SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY 1;
-- SELECT column_name FROM information_schema.columns WHERE table_name='complaints';  -- must show NO user column

-- ================== New modules: Mentoring, Exams/Marks, Question Papers ==================

CREATE TABLE IF NOT EXISTS mentor_requests (
    id                SERIAL PRIMARY KEY,
    student_id        INTEGER NOT NULL REFERENCES users(id),
    category          VARCHAR(30) NOT NULL,
    description       TEXT NOT NULL,
    status            VARCHAR(20) NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','In Progress','Resolved','Unassigned')),
    assigned_staff_id INTEGER REFERENCES users(id),
    response          TEXT NOT NULL DEFAULT '',
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_mentor_requests_student ON mentor_requests(student_id);
CREATE INDEX IF NOT EXISTS ix_mentor_requests_staff   ON mentor_requests(assigned_staff_id);

CREATE TABLE IF NOT EXISTS exams (
    id              SERIAL PRIMARY KEY,
    staff_id        INTEGER NOT NULL REFERENCES users(id),
    subject         VARCHAR(100) NOT NULL,
    title           VARCHAR(150) NOT NULL,
    max_marks       INTEGER NOT NULL CHECK (max_marks > 0),
    answer_key_text TEXT NOT NULL DEFAULT '',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_exams_staff ON exams(staff_id);

CREATE TABLE IF NOT EXISTS exam_marks (
    id             SERIAL PRIMARY KEY,
    exam_id        INTEGER NOT NULL REFERENCES exams(id),
    student_id     INTEGER NOT NULL REFERENCES users(id),
    marks_obtained INTEGER NOT NULL CHECK (marks_obtained >= 0),
    remarks        VARCHAR(500) NOT NULL DEFAULT '',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_one_mark_per_student UNIQUE (exam_id, student_id)
);
CREATE INDEX IF NOT EXISTS ix_exam_marks_student ON exam_marks(student_id);

CREATE TABLE IF NOT EXISTS question_papers (
    id          SERIAL PRIMARY KEY,
    uploader_id INTEGER NOT NULL REFERENCES users(id),
    program     VARCHAR(30) NOT NULL,   -- the "folder": MSc AI | MCA | MSc Data Science | MBA | Other
    subject     VARCHAR(100) NOT NULL,
    semester    VARCHAR(20) NOT NULL DEFAULT '',
    title       VARCHAR(150) NOT NULL,
    filename    VARCHAR(120) NOT NULL,
    size_bytes  INTEGER NOT NULL,
    file_blob   BYTEA NOT NULL,         -- the PDF itself, stored in the database (no file storage service needed)
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_question_papers_program ON question_papers(program);

-- Promote a user to staff (mentor/teacher) manually, e.g. for your first test account:
-- UPDATE users SET role = 'staff' WHERE email = 'someone@yourcampus.edu';
