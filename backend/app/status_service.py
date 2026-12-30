import sqlite3
import uuid
from .notifications import enqueue_status



RESUME_SCREENING = "RESUME_SCREENING"

ASSESSMENT_AVAILABLE = "ASSESSMENT_AVAILABLE"

ASSESSMENT_IN_PROGRESS = "ASSESSMENT_IN_PROGRESS"

ASSESSMENT_COMPLETED = "ASSESSMENT_COMPLETED"

INTERVIEW_PENDING = "INTERVIEW_PENDING"

INTERVIEW_SCHEDULED = "INTERVIEW_SCHEDULED"

FINAL_DECISION = "FINAL_DECISION"

REJECTED = "REJECTED"


def update_application_status(
    application_id: str,
    new_status: str,
    db: sqlite3.Connection
):



    application = db.execute("""
        SELECT status

        FROM applications

        WHERE id = ?

    """, (
        application_id,
    )).fetchone()


    if not application:

        return False


    old_status = application["status"]


    db.execute("""
        UPDATE applications

        SET
            status = ?,
            last_updated = CURRENT_TIMESTAMP

        WHERE id = ?

    """, (

        new_status,

        application_id

    ))


    db.execute("""
        INSERT INTO audit_logs
        (
            id,
            application_id,
            action,
            old_value,
            new_value
        )

        VALUES (?, ?, ?, ?, ?)

    """, (

        str(uuid.uuid4()),

        application_id,

        "STATUS_CHANGED",

        old_status,

        new_status

    ))




    if old_status != new_status:
        enqueue_status(db, application_id, new_status)

    return True


def process_resume_score(
    application_id: str,
    resume_score: float,
    db: sqlite3.Connection
):



    application = db.execute("""
        SELECT
            a.job_id,
            jd.pass_threshold

        FROM applications a

        JOIN job_descriptions jd

        ON a.job_id = jd.id

        WHERE a.id = ?

    """, (
        application_id,
    )).fetchone()


    if not application:

        return None


    threshold = application["pass_threshold"]


    passed = (
        resume_score >= threshold
    )


    status = (
        ASSESSMENT_AVAILABLE
        if passed
        else "RESUME_REVIEW"
    )


    db.execute("""
        UPDATE applications

        SET
            resume_score = ?,
            resume_passed = ?,
            last_updated = CURRENT_TIMESTAMP

        WHERE id = ?

    """, (

        resume_score,

        1 if passed else 0,

        application_id

    ))




    update_application_status(application_id, status, db)
    return {

        "resume_score":
            resume_score,

        "threshold":
            threshold,

        "passed":
            passed,

        "status":
            status

    }