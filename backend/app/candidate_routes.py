import sqlite3
import uuid
import json
from datetime import datetime, timezone, timedelta
from .scoring import screen, evaluate, finalize

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from pydantic import ValidationError
from .resume_pdf import extract_resume
from pydantic import BaseModel, Field

from .database import get_request_db
from .auth_dependencies import require_candidate_owner

from .schemas import AnswerSubmission

from .status_service import (
    process_resume_score,
    ASSESSMENT_AVAILABLE,
    ASSESSMENT_IN_PROGRESS,
    ASSESSMENT_COMPLETED,
    update_application_status
)


router = APIRouter(
    prefix="/api/candidate",
    tags=["Candidate"],
    dependencies=[Depends(require_candidate_owner)]
)


# ============================================================
# DASHBOARD
# ============================================================

@router.get("/{username}/dashboard")
def candidate_dashboard(
    username: str,
    db: sqlite3.Connection = Depends(get_request_db),
    application_id: str | None = None
):



    # --------------------------------------------------------
    # Candidate
    # --------------------------------------------------------

    candidate = db.execute("""
        SELECT
            c.*,
            u.username

        FROM candidates c

        JOIN users u

        ON c.user_id = u.username

        WHERE u.username = ?

    """, (
        username,
    )).fetchone()


    if not candidate:

        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )


    # --------------------------------------------------------
    # Application
    # --------------------------------------------------------

    application = db.execute("""
        SELECT
            a.*,

            jd.title AS job_title,

            jd.location AS job_location

        FROM applications a

        JOIN job_descriptions jd

        ON a.job_id = jd.id

        WHERE a.candidate_id = ? AND (CAST(? AS TEXT) IS NULL OR a.id = ?)

        ORDER BY a.applied_at DESC, a.rowid DESC

        LIMIT 1

    """, (
        candidate["id"], application_id, application_id,
    )).fetchone()


    # --------------------------------------------------------
    # New candidate with no application
    # --------------------------------------------------------

    if not application and application_id is not None:
        raise HTTPException(404, "Application not found")

    if not application:

        return {

            "candidate": {

                "username":
                    candidate["username"],

                "name":
                    candidate["full_name"],

                "email":
                    candidate["email"],

                "phone":
                    candidate["phone"],

                "location":
                    candidate["location"],

                "education":
                    candidate["education"],

                "experience_years":
                    candidate["experience_years"]

            },

            "application": None,

            "assessment": None,

            "interview": None,

            "result": None

        }


    # --------------------------------------------------------
    # Assessment
    # --------------------------------------------------------

    assessment = db.execute("""
        SELECT *

        FROM assessments

        WHERE application_id = ?

    """, (
        application["id"],
    )).fetchone()


    # --------------------------------------------------------
    # Interview
    # --------------------------------------------------------

    interview = db.execute("""
        SELECT *

        FROM interviews

        WHERE application_id = ?

    """, (
        application["id"],
    )).fetchone()


    # --------------------------------------------------------
    # Result
    # --------------------------------------------------------

    result = None


    if application["combined_score"] is not None or application["decision"] is not None:

        result = {

            "score":
                application["combined_score"],

            "band": application["result_band"],
            "decision": application["decision"]

        }


    # --------------------------------------------------------
    # Return
    # --------------------------------------------------------

    return {

        "candidate": {

            "username":
                candidate["username"],

            "name":
                candidate["full_name"],

            "email":
                candidate["email"],

            "phone":
                candidate["phone"],

            "location":
                candidate["location"],

            "education":
                candidate["education"],

            "experience_years":
                candidate["experience_years"]

        },


        "application": {

            "id":
                application["id"],

            "job_title":
                application["job_title"],

            "location":
                application["job_location"],

            "status":
                application["status"],

            "applied_at": application["applied_at"],
            "resume_score": application["resume_score"],
            "screening_details": application["screening_details"],
            "qa_score": application["qa_score"],
            "combined_score": application["combined_score"],
            "decision": application["decision"]

        },


        "assessment": {

            "id":
                assessment["id"]
                if assessment
                else None,

            "status":
                assessment["status"]
                if assessment
                else "NOT_AVAILABLE",

            "available":
                application["status"]
                in [
                    ASSESSMENT_AVAILABLE,
                    ASSESSMENT_IN_PROGRESS
                ] and bool(assessment) and not (assessment["deadline_at"] and datetime.now(timezone.utc) > datetime.fromisoformat(assessment["deadline_at"])),

            "deadline_at": assessment["deadline_at"] if assessment else None,

            "total_questions":
                assessment["total_questions"]
                if assessment
                else 0,

            "current_question":
                assessment["current_question"]
                if assessment
                else 0

        },


        "interview":
            {

                "interviewer_name":
                    interview["interviewer_username"],

                "date":
                    interview["scheduled_date"],

                "time":
                    interview["scheduled_time"],

                "status":
                    interview["status"],

                "id": interview["id"],
                "meet_url": interview["meet_url"],
                "score": interview["score"]

            }
            if interview
            else None,


        "result":
            result

    }



# ============================================================
# APPLY FOR JOB
# ============================================================

class JobApplicationRequest(BaseModel):
    job_id: str
    resume_text: str = Field(default="", max_length=50000)
    technical_skills: str | list[str] = Field(default="", max_length=10000)
    experience_years: float | None = Field(default=None, ge=0, le=80)
    education: str = Field(default="", max_length=2000)
    relevant_experience: str = Field(default="", max_length=10000)
    projects: str = Field(default="", max_length=10000)
    certifications: str = Field(default="", max_length=5000)
    other_information: str = Field(default="", max_length=10000)


@router.post("/{username}/applications")
def apply_for_job(
    username: str,
    request: JobApplicationRequest,
    db: sqlite3.Connection = Depends(get_request_db)
):
    return _apply_for_job(username, request, db)

@router.post("/{username}/applications/pdf")
def apply_pdf(username: str, application: str = Form(...), resume: UploadFile = File(...), db: sqlite3.Connection = Depends(get_request_db)):
    try:
        request = JobApplicationRequest.model_validate_json(application)
    except ValidationError:
        raise HTTPException(422, "Invalid application details") from None
    try:
        data = resume.file.read(5 * 1024 * 1024 + 1)
    finally:
        resume.file.close()
    request.resume_text = extract_resume(data)
    return _apply_for_job(username, request, db, data)

def _apply_for_job(username, request, db, pdf=None):
    # --------------------------------------------------------
    # Find candidate
    # --------------------------------------------------------

    db.execute("BEGIN IMMEDIATE")
    candidate = db.execute("""
        SELECT *
        FROM candidates
        WHERE user_id = ?
    """, (
        username,
    )).fetchone()

    if not candidate:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )

    resume = request.resume_text.strip() or "\n".join(str(v) for v in [
        request.technical_skills,
         request.education,
         request.relevant_experience,
         request.projects,
         request.certifications,
         request.other_information
    ] if v)
    if len(resume) > 50000:
        raise HTTPException(400, "Resume exceeds 50000 characters")
    if not resume.strip():
        raise HTTPException(
            status_code=400,
            detail="Resume text is required."
        )

    # --------------------------------------------------------
    # Check job
    # --------------------------------------------------------

    job = db.execute("""
        SELECT *
        FROM job_descriptions
        WHERE id = ?
    """, (
        request.job_id,
    )).fetchone()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    if not job["is_active"]:
        raise HTTPException(409,"Job is closed")

    # --------------------------------------------------------
    # Prevent duplicate application
    # --------------------------------------------------------

    existing = db.execute("""
        SELECT id
        FROM applications
        WHERE candidate_id = ?
        AND job_id = ?
    """, (
        candidate["id"],
        request.job_id,
    )).fetchone()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="You have already applied for this job."
        )

    # Keep a current profile resume; each application also stores its own snapshot.
    db.execute("""
        UPDATE candidates
        SET resume = ?
        WHERE id = ?
    """, (
        resume,
        candidate["id"],
    ))

    # --------------------------------------------------------
    # Create application
    # --------------------------------------------------------

    application_id = f"application-{uuid.uuid4()}"

    db.execute("""
        INSERT INTO applications
        (
            id,
            candidate_id,
            job_id,
            status
        )
        VALUES (?, ?, ?, ?)
    """, (
        application_id,
        candidate["id"],
        request.job_id,
        "RESUME_SCREENING"
    ))

    # --------------------------------------------------------
    # Create assessment record
    # --------------------------------------------------------

    question_count = db.execute("""
        SELECT COUNT(*)
        FROM questions
        WHERE jd_id = ?
    """, (
        request.job_id,
    )).fetchone()[0]

    db.execute("""
        INSERT INTO assessments
        (
            id,
            application_id,
            status,
            total_questions
        )
        VALUES (?, ?, ?, ?)
    """, (
        f"assessment-{uuid.uuid4()}",
        application_id,
        "NOT_STARTED",
        question_count
    ))

    score, details = screen(job, resume, request.experience_years if request.experience_years is not None else candidate['experience_years'])
    db.execute(
        'UPDATE applications SET resume_snapshot=?, screening_details=?, application_details=? WHERE id=?',
         (resume,json.dumps(details),json.dumps(request.model_dump(exclude={'resume_text','job_id'})),application_id)
    )
    outcome = process_resume_score(application_id, score, db)
    if pdf is not None:
        db.execute("INSERT INTO application_resumes(application_id,pdf) VALUES (?,?)", (application_id,pdf))
    db.commit()

    return {
        "success": True,
        "message": "Application submitted successfully.",
        "application": {
            "id": application_id,
            "job_id": job["id"],
            "job_title": job["title"],
            "location": job["location"],
            "status": outcome["status"], "resume_score": score
        }
    }


# ============================================================
# START ASSESSMENT
# ============================================================

@router.post("/{username}/assessment/start")
def start_assessment(
    username: str,
    db: sqlite3.Connection = Depends(get_request_db),
    application_id: str | None = None
):



    db.execute("BEGIN IMMEDIATE")
    candidate = db.execute("""
        SELECT id

        FROM candidates

        WHERE user_id = ?

    """, (
        username,
    )).fetchone()


    if not candidate:

        raise HTTPException(
            status_code=404,
            detail="Candidate not found"
        )


    application = db.execute("""
        SELECT *

        FROM applications

        WHERE candidate_id = ? AND (CAST(? AS TEXT) IS NULL OR id = ?)

        ORDER BY applied_at DESC, rowid DESC

        LIMIT 1

    """, (
        candidate["id"], application_id, application_id,
    )).fetchone()


    if not application:

        raise HTTPException(
            status_code=404,
            detail="No application found"
        )


    if application["status"] not in [

        ASSESSMENT_AVAILABLE,

        ASSESSMENT_IN_PROGRESS

    ]:

        raise HTTPException(
            status_code=403,
            detail="Assessment is not available"
        )


    assessment = db.execute("""
        SELECT *

        FROM assessments

        WHERE application_id = ?

    """, (
        application["id"],
    )).fetchone()


    if not assessment:

        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )


    # --------------------------------------------------------
    # Start assessment
    # --------------------------------------------------------

    if assessment["status"] == "NOT_STARTED":

        db.execute("""
            UPDATE assessments

            SET
                status = ?,
                started_at = CURRENT_TIMESTAMP,
                current_question = 0

            WHERE id = ?

        """, (

            ASSESSMENT_IN_PROGRESS,

            assessment["id"]

        ))


        update_application_status(
            application["id"],
            ASSESSMENT_IN_PROGRESS,
            db=db
        )


        db.execute(
            'UPDATE assessments SET deadline_at=? WHERE id=?',
             ((datetime.now(timezone.utc)+timedelta(seconds=assessment['time_limit_seconds']*max(1,assessment['total_questions']))).isoformat(),assessment['id'])
        )
        db.commit()


    if assessment['deadline_at'] is None:
        # Legacy active assessments get a new deadline on first resume.
        db.execute(
            'UPDATE assessments SET deadline_at=COALESCE(deadline_at,?) WHERE id=?',
             ((datetime.now(timezone.utc)+timedelta(seconds=assessment['time_limit_seconds']*max(1,assessment['total_questions']))).isoformat(),assessment['id'])
        )
        db.commit()
    deadline = db.execute('SELECT deadline_at FROM assessments WHERE id=?',(assessment['id'],)).fetchone()[0]
    if datetime.now(timezone.utc)>datetime.fromisoformat(deadline):
        raise HTTPException(403, 'Assessment deadline exceeded')
    # --------------------------------------------------------
    # Questions
    # --------------------------------------------------------

    questions = db.execute("""
        SELECT
            id,
            question_number,
            question_text

        FROM questions

        WHERE jd_id = ?

        ORDER BY question_number

    """, (
        application["job_id"],
    )).fetchall()


    return {

        "assessment_id":
            assessment["id"],
        "deadline_at": deadline,
        "answered_question_ids": [row[0] for row in db.execute("SELECT question_id FROM assessment_answers WHERE assessment_id=?", (assessment["id"],))],

        "status":
            ASSESSMENT_IN_PROGRESS,

        "time_limit_seconds":
            assessment["time_limit_seconds"],

        "current_question":
            assessment["current_question"],

        "questions": [

            {

                "id":
                    question["id"],

                "question_number":
                    question["question_number"],

                "question_text":
                    question["question_text"]

            }

            for question in questions

        ]

    }


# ============================================================
# SUBMIT ANSWER
# ============================================================

@router.post(
    "/{username}/assessment/{assessment_id}/answer"
)
def submit_answer(

    username: str,

    assessment_id: str,

    answer: AnswerSubmission,
    db: sqlite3.Connection = Depends(get_request_db)

):



    db.execute("BEGIN IMMEDIATE")
    assessment = db.execute("""
        SELECT
            a.*,

            app.id AS application_id,

            app.job_id

        FROM assessments a

        JOIN applications app

        ON a.application_id = app.id

        JOIN candidates c

        ON app.candidate_id = c.id

        WHERE a.id = ?

        AND c.user_id = ?

    """, (
        assessment_id,
        username
    )).fetchone()


    if not assessment:

        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )


    if assessment["status"] != \
        ASSESSMENT_IN_PROGRESS:

        raise HTTPException(
            status_code=400,
            detail="Assessment is not in progress"
        )


    # Validate the question before writing any answer or event.
    question = db.execute("""
        SELECT *
        FROM questions
        WHERE id = ?
    """, (answer.question_id,)).fetchone()

    if not question:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    if question["jd_id"] != assessment["job_id"]:
        raise HTTPException(
            status_code=400,
            detail="Question does not belong to this assessment"
        )


    if not assessment['deadline_at']:
        raise HTTPException(409, "Resume assessment first to initialize deadline")
    if assessment['deadline_at'] and datetime.now(timezone.utc) > datetime.fromisoformat(assessment['deadline_at']):
        raise HTTPException(403, 'Assessment deadline exceeded')
    if db.execute('SELECT 1 FROM assessment_answers WHERE assessment_id=? AND question_id=?',(assessment_id,answer.question_id)).fetchone():
        raise HTTPException(409, 'Answer already submitted')
    if not answer.answer_text.strip():
        raise HTTPException(400, 'Answer is required')
    score, confidence, hits, justification = evaluate(question, answer.answer_text)
    # --------------------------------------------------------
    # Save answer
    # --------------------------------------------------------

    db.execute("""
        INSERT INTO assessment_answers
        (
            id,
            assessment_id,
            question_id,
            answer_text,
            time_taken_seconds
        )

        VALUES (?, ?, ?, ?, ?)

    """, (

        str(uuid.uuid4()),

        assessment_id,

        answer.question_id,

        answer.answer_text,

        answer.time_taken_seconds

    ))


    db.execute(
        'UPDATE assessment_answers SET score=?, confidence=?, rubric_hits=?, justification=? WHERE assessment_id=? AND question_id=?',
        (score,confidence,hits,justification,assessment_id,answer.question_id)
    )
    # --------------------------------------------------------
    # Anti-cheat
    # --------------------------------------------------------

    db.execute("""
        INSERT INTO anti_cheat_events
        (
            id,
            assessment_id,
            question_id,
            tab_switch_count,
            paste_count,
            copy_question_count
        )

        VALUES (?, ?, ?, ?, ?, ?)

    """, (

        str(uuid.uuid4()),

        assessment_id,

        answer.question_id,

        answer.tab_switch_count,

        answer.paste_count,

        answer.copy_question_count

    ))


    # --------------------------------------------------------
    # Count answers
    # --------------------------------------------------------

    answered_count = db.execute("""
        SELECT COUNT(*)

        FROM assessment_answers

        WHERE assessment_id = ?

    """, (
        assessment_id,
    )).fetchone()[0]


    total_questions = \
        assessment["total_questions"]


    # --------------------------------------------------------
    # Finished
    # --------------------------------------------------------

    if answered_count >= total_questions:

        db.execute("""
            UPDATE assessments

            SET
                status = ?,
                completed_at = CURRENT_TIMESTAMP,
                current_question = ?

            WHERE id = ?

        """, (

            ASSESSMENT_COMPLETED,

            total_questions,

            assessment_id

        ))


        update_application_status(
            assessment["application_id"],
            ASSESSMENT_COMPLETED,
            db=db
        )


        # Re-evaluate historical answers that predate the scoring implementation.
        for old in db.execute(
            'SELECT aa.id AS answer_id, aa.answer_text, q.* FROM assessment_answers aa JOIN questions q ON q.id=aa.question_id WHERE aa.assessment_id=? AND aa.score IS NULL',
            (assessment_id,)
        ).fetchall():
            sc, cf, rh, js = evaluate(old,old['answer_text'])
            db.execute('UPDATE assessment_answers SET score=?,confidence=?,rubric_hits=?,justification=? WHERE id=?',(sc,cf,rh,js,old['answer_id']))
        result = finalize(db,assessment_id)
        db.commit()


        return {

            "completed": True,
            **result,

            "status":
                ASSESSMENT_COMPLETED

        }


    # --------------------------------------------------------
    # Next question
    # --------------------------------------------------------

    next_question = answered_count


    db.execute("""
        UPDATE assessments

        SET current_question = ?

        WHERE id = ?

    """, (

        next_question,

        assessment_id

    ))


    db.commit()


    return {

        "completed": False,

        "status":
            ASSESSMENT_IN_PROGRESS,

        "current_question":
            next_question,

        "remaining_questions":
            total_questions -
            answered_count

    }

@router.get('/{username}/applications')
def list_applications(username: str, db: sqlite3.Connection = Depends(get_request_db)):
    return [dict(r) for r in db.execute(
        'SELECT a.id,a.job_id,j.title,a.status,a.resume_score,a.qa_score,a.combined_score,a.decision,(SELECT i.score FROM interviews i WHERE i.application_id=a.id LIMIT 1) AS interview_score FROM applications a JOIN candidates c ON c.id=a.candidate_id JOIN job_descriptions j ON j.id=a.job_id WHERE c.user_id=? ORDER BY a.applied_at DESC,a.rowid DESC',
        (username,)
    )]
