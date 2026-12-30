import sqlite3
import os
from .postgres import Connection, table_info
from contextlib import closing
import json
from pathlib import Path

from .security import hash_password


# ============================================================
# PATHS
# ============================================================

# backend/app/database.py
# .parent      -> backend/app
# .parent.parent -> backend

BASE_DIR = Path(__file__).resolve().parent.parent

DB_FILE = BASE_DIR / "smarthire.db"
DATA_FILE = BASE_DIR / "data" / "Input_Data.json"


# ============================================================
# SQLITE CONNECTION
# ============================================================

def create_connection():
    """Open a configured SQLite connection."""
    url = os.getenv('DATABASE_URL', '').strip()
    if url:
        if not url.startswith(('postgresql://', 'postgres://')):
            raise RuntimeError('DATABASE_URL must be a PostgreSQL URL or empty for SQLite')
        return Connection(url)
    db = sqlite3.connect(str(DB_FILE), check_same_thread=False, timeout=30)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 30000")
        db.execute("PRAGMA journal_mode = WAL")
        return db
    except Exception:
        db.close()
        raise


def get_request_db():
    """Provide one connection per request; callers commit successful writes."""
    db = create_connection()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ============================================================
# CREATE TABLES
# ============================================================

def create_tables():
    with closing(create_connection()) as db, db:
        _validate_existing_schema(db)
        _create_tables(db)
        _migrate(db)


def _create_tables(db):
    cursor = db.cursor()

    # --------------------------------------------------------
    # USERS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    # --------------------------------------------------------
    # CANDIDATES
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id TEXT PRIMARY KEY,
            user_id TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            experience_years REAL DEFAULT 0,
            education TEXT,
            location TEXT,
            profile_type TEXT,
            resume TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(username)
        )
    """)

    # --------------------------------------------------------
    # JOB DESCRIPTIONS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS job_descriptions (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            location TEXT,
            experience_years REAL,
            education TEXT,
            must_have TEXT,
            nice_to_have TEXT,
            resume_weight REAL,
            qa_weight REAL,
            pass_threshold REAL,
            confidence_cutoff REAL,
            summary TEXT
        )
    """)

    # --------------------------------------------------------
    # QUESTIONS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id TEXT PRIMARY KEY,
            jd_id TEXT NOT NULL,
            question_number INTEGER,
            question_text TEXT NOT NULL,
            reference_answer TEXT,
            rubric TEXT,

            FOREIGN KEY (jd_id)
                REFERENCES job_descriptions(id)
        )
    """)

    # --------------------------------------------------------
    # APPLICATIONS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id TEXT PRIMARY KEY,
            candidate_id TEXT NOT NULL,
            job_id TEXT NOT NULL,
            status TEXT NOT NULL,
            applied_at TEXT DEFAULT CURRENT_TIMESTAMP,

            resume_score REAL,
            resume_passed INTEGER DEFAULT 0,

            qa_score REAL,
            assessment_passed INTEGER DEFAULT 0,

            combined_score REAL,
            result_band TEXT,

            last_updated TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (candidate_id)
                REFERENCES candidates(id),

            FOREIGN KEY (job_id)
                REFERENCES job_descriptions(id)
        )
    """)

    # --------------------------------------------------------
    # ASSESSMENTS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id TEXT PRIMARY KEY,
            application_id TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL DEFAULT 'NOT_STARTED',
            started_at TEXT,
            completed_at TEXT,
            current_question INTEGER DEFAULT 0,
            total_questions INTEGER DEFAULT 0,
            time_limit_seconds INTEGER DEFAULT 120,

            FOREIGN KEY (application_id)
                REFERENCES applications(id)
        )
    """)

    # --------------------------------------------------------
    # ANSWERS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessment_answers (
            id TEXT PRIMARY KEY,
            assessment_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            answer_text TEXT,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            time_taken_seconds INTEGER,

            score REAL,
            confidence REAL,
            justification TEXT,
            rubric_hits TEXT,

            FOREIGN KEY (assessment_id)
                REFERENCES assessments(id),

            FOREIGN KEY (question_id)
                REFERENCES questions(id),

            UNIQUE (
                assessment_id,
                question_id
            )
        )
    """)

    # --------------------------------------------------------
    # INTERVIEWS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interviews (
            id TEXT PRIMARY KEY,
            application_id TEXT UNIQUE NOT NULL,
            interviewer_username TEXT,
            scheduled_date TEXT,
            scheduled_time TEXT,
            status TEXT DEFAULT 'SCHEDULED',
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (application_id)
                REFERENCES applications(id)
        )
    """)

    # --------------------------------------------------------
    # ANTI-CHEAT EVENTS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS anti_cheat_events (
            id TEXT PRIMARY KEY,
            assessment_id TEXT NOT NULL,
            question_id TEXT,
            tab_switch_count INTEGER DEFAULT 0,
            paste_count INTEGER DEFAULT 0,
            copy_question_count INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # --------------------------------------------------------
    # AUDIT LOGS
    # --------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            application_id TEXT,
            action TEXT,
            old_value TEXT,
            new_value TEXT,
            timestamp TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)



# ============================================================
# SEED DATASET
# ============================================================

def seed_database():
    with closing(create_connection()) as db:
        _seed_database(db)


def _seed_database(db):
    cursor = db.cursor()

    # --------------------------------------------------------
    # CHECK DATASET
    # --------------------------------------------------------

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}"
        )

    with open(
        DATA_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    print(
        "Dataset loaded:",
        list(data.keys())
    )

    # Commit all seed writes together, or roll back if any fails.
    with db:
        # ========================================================
        # USERS
        # ========================================================

        for user in data["users"]:
            # Preserve existing accounts and avoid rehashing on startup.
            existing_user = cursor.execute("""
                SELECT username FROM users WHERE username = ?
            """, (user["username"],)).fetchone()

            if existing_user:
                continue

            cursor.execute("""
                INSERT INTO users (
                    username,
                    password,
                    role
                )
                VALUES (?, ?, ?)
                ON CONFLICT(username) DO NOTHING
            """, (
                user["username"],
                hash_password(user["password"]),
                user["role"]
            ))

        # ========================================================
        # JOB DESCRIPTIONS
        # ========================================================

        for jd in data["job_descriptions"]:

            weights = jd["weights"]

            cursor.execute("""
                INSERT INTO job_descriptions (
                    id,
                    title,
                    location,
                    experience_years,
                    education,
                    must_have,
                    nice_to_have,
                    resume_weight,
                    qa_weight,
                    pass_threshold,
                    confidence_cutoff,
                    summary
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?
                )
                ON CONFLICT(id) DO NOTHING
            """, (
                jd["id"],
                jd["title"],
                jd["location"],
                jd["experience_years"],
                jd["education"],
                json.dumps(jd["must_have"]),
                json.dumps(jd["nice_to_have"]),
                weights["resume"],
                weights["qa"],
                jd["pass_threshold"],
                jd["confidence_cutoff"],
                jd["summary"]
            ))

        # ========================================================
        # QUESTIONS
        # ========================================================

        # The dataset does not contain question_number,
        # so it is generated separately for each job.

        question_numbers = {}

        for question in data["questions"]:

            jd_id = question["jd_id"]

            if jd_id not in question_numbers:
                question_numbers[jd_id] = 1
            else:
                question_numbers[jd_id] += 1

            question_number = question_numbers[jd_id]

            cursor.execute("""
                INSERT INTO questions (
                    id,
                    jd_id,
                    question_number,
                    question_text,
                    reference_answer,
                    rubric
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO NOTHING
            """, (
                question["id"],
                question["jd_id"],
                question_number,
                question["text"],
                question["reference_answer"],
                json.dumps(question["rubric"])
            ))

        # ========================================================
        # CANDIDATES
        # ========================================================

        for candidate in data["candidates"]:

            cursor.execute("""
                INSERT INTO candidates (
                    id,
                    user_id,
                    full_name,
                    email,
                    phone,
                    experience_years,
                    education,
                    location,
                    profile_type,
                    resume
                )
                VALUES (
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?
                )
                ON CONFLICT(id) DO NOTHING
            """, (
                candidate["id"],
                candidate["user"],
                candidate["name"],
                candidate["email"],
                None,
                candidate["experience_years"],
                candidate["education"],
                candidate["location"],
                candidate["profile_type"],
                candidate["resume"]
            ))

        # ========================================================
        # APPLICATIONS
        # ========================================================

        for candidate in data["candidates"]:

            application_id = (
                f"application-{candidate['id']}"
            )

            cursor.execute("""
                INSERT INTO applications (
                    id,
                    candidate_id,
                    job_id,
                    status
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO NOTHING
            """, (
                application_id,
                candidate["id"],
                candidate["applied_jd"],
                "RESUME_SCREENING"
            ))

        # ========================================================
        # ASSESSMENTS
        # ========================================================

        for candidate in data["candidates"]:

            application_id = (
                f"application-{candidate['id']}"
            )

            question_count = cursor.execute("""
                SELECT COUNT(*)
                FROM questions
                WHERE jd_id = (SELECT job_id FROM applications WHERE id = ?)
            """, (
                application_id,
            )).fetchone()[0]

            cursor.execute("""
                INSERT INTO assessments (
                    id,
                    application_id,
                    status,
                    total_questions
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(application_id) DO NOTHING
            """, (
                f"assessment-{candidate['id']}",
                application_id,
                "NOT_STARTED",
                question_count
            ))

    print("Database seeded successfully.")
    print("Candidates:", len(data["candidates"]))
    print("Questions:", len(data["questions"]))
    print("Job descriptions:", len(data["job_descriptions"]))


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def initialize_database():
    """
    Create tables and insert missing seed records without overwriting existing data.
    """

    create_tables()
    if DATA_FILE.exists():
        seed_database()
    else:
        print("No local seed file; existing database retained.")

    print("SmartHire PostgreSQL initialized." if os.getenv("DATABASE_URL") else f"SmartHire SQLite initialized: {DB_FILE}")


def _migrate(db):
    for table, columns in {
        'applications': {'resume_snapshot':'TEXT','screening_details':'TEXT','decision':'TEXT','application_details':'TEXT'},
         'interviews': {'score':'REAL','recommendation':'TEXT','meet_url':'TEXT'},
         'assessments': {'deadline_at':'TEXT'},
         'job_descriptions': {'is_active':'INTEGER NOT NULL DEFAULT 1'}
    }.items():
        existing={r['name'] for r in table_info(db, table)}
        for name, kind in columns.items():
            if name not in existing:
                db.execute(f'ALTER TABLE {table} ADD COLUMN {name} {kind}')
    db.execute('CREATE TABLE IF NOT EXISTS application_resumes (application_id TEXT PRIMARY KEY REFERENCES applications(id) ON DELETE CASCADE, pdf BLOB NOT NULL)')
    db.execute("""CREATE TABLE IF NOT EXISTS notification_outbox (
        id TEXT PRIMARY KEY, recipient TEXT NOT NULL, subject TEXT NOT NULL,
        body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PENDING',
        attempts INTEGER NOT NULL DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        last_error TEXT
    )""")
    db.execute('CREATE UNIQUE INDEX IF NOT EXISTS unique_candidate_job ON applications(candidate_id,job_id)')


def _validate_existing_schema(db):
    """Stop before changing a legacy SQLAlchemy database or unknown layout."""
    required = {
        'users': {'username','password','role'},
        'candidates': {'id','user_id','resume'},
        'applications': {'id','candidate_id','job_id','status','resume_score','qa_score','combined_score'},
        'assessments': {'id','application_id','total_questions','started_at','current_question'},
        'assessment_answers': {'id','assessment_id','question_id','answer_text','score','confidence','rubric_hits'},
        'audit_logs': {'id','user_id','application_id','action','old_value','new_value'},
        'job_descriptions': {'id','must_have','nice_to_have','resume_weight','qa_weight','pass_threshold'},
        'questions': {'id','jd_id','question_text','reference_answer','rubric'},
        'interviews': {'id','application_id','interviewer_username','scheduled_date','scheduled_time','status'},
    }
    for table, cols in required.items():
        info = table_info(db, table)
        if info and not cols.issubset({r['name'] for r in info}):
            raise RuntimeError(f'Unsupported legacy database schema: {table}. Keep your backup; this backend requires the newer SmartHire schema.')
    users = table_info(db, 'users')
    if users and not any(r['name']=='username' and r['pk'] for r in users):
        raise RuntimeError('Unsupported legacy users schema. Username must be the primary key.')
