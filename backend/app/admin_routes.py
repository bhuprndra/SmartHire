import sqlite3, uuid, json, re
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from .database import get_request_db
from .auth_dependencies import require_admin, require_interviewer
from .status_service import update_application_status, process_resume_score
from .scoring import screen, evaluate, finalize
admin = APIRouter(prefix='/api/admin', tags=['Admin'], dependencies=[Depends(require_admin)])
interviewer = APIRouter(prefix='/api/interviewer', tags=['Interviewer'])

def application(db, aid):
    row = db.execute('SELECT * FROM applications WHERE id=?', (aid,)).fetchone()
    if not row:
        raise HTTPException(404, 'Application not found')
    return row

@admin.get('/applications')
def applications(db: sqlite3.Connection=Depends(get_request_db)):
    return [dict(r) for r in db.execute('SELECT a.*,c.full_name,c.user_id,j.title AS job_title FROM applications a JOIN candidates c ON a.candidate_id=c.id JOIN job_descriptions j ON a.job_id=j.id ORDER BY a.applied_at DESC')]

@admin.get('/candidates')
def candidates(db: sqlite3.Connection=Depends(get_request_db)):
    return [dict(r) for r in db.execute('SELECT * FROM candidates')]

@admin.get('/interviewers')
def interviewers(db: sqlite3.Connection=Depends(get_request_db)):
    return [dict(r) for r in db.execute("SELECT username FROM users WHERE role='interviewer'")]

@admin.get('/applications/{aid}/answers')
def answers(aid: str, db: sqlite3.Connection=Depends(get_request_db)):
    application(db, aid)
    return [dict(r) for r in db.execute(
        'SELECT aa.*,q.question_number,q.question_text,q.reference_answer,q.rubric FROM assessment_answers aa JOIN assessments s ON aa.assessment_id=s.id JOIN questions q ON q.id=aa.question_id WHERE s.application_id=? ORDER BY q.question_number',
         (aid,)
    )]

@admin.post('/applications/{aid}/screen')
def screening(aid: str, db: sqlite3.Connection=Depends(get_request_db)):
    db.execute('BEGIN IMMEDIATE')
    a = application(db, aid)
    if a['status'] != 'RESUME_SCREENING':
        raise HTTPException(409, 'Application is not awaiting screening')
    j = db.execute('SELECT * FROM job_descriptions WHERE id=?', (a['job_id'],)).fetchone()
    c = db.execute('SELECT * FROM candidates WHERE id=?', (a['candidate_id'],)).fetchone()
    resume = a['resume_snapshot'] or c['resume'] or ''
    score, details = screen(j, resume, c['experience_years'])
    db.execute('UPDATE applications SET resume_snapshot=?,screening_details=? WHERE id=?', (resume, json.dumps(details), aid))
    result = process_resume_score(aid, score, db)
    db.commit()
    return result

class Review(BaseModel):
    advance: bool
    reason: str = Field(min_length=1, max_length=5000)

@admin.post('/applications/{aid}/review')
def review(aid: str, body: Review, db: sqlite3.Connection=Depends(get_request_db), user: dict=Depends(require_admin)):
    db.execute('BEGIN IMMEDIATE')
    a = application(db, aid)
    if a['status'] not in ('ASSESSMENT_COMPLETED', 'RESUME_REVIEW', 'RESUME_SCREENING'):
        raise HTTPException(409, 'Application is not reviewable at this stage')
    if a['decision']:
        raise HTTPException(409, 'Final decision already recorded')
    target = ('INTERVIEW_PENDING' if a['status'] == 'ASSESSMENT_COMPLETED' else 'ASSESSMENT_AVAILABLE') if body.advance else 'REJECTED'
    if not body.advance:
        db.execute('UPDATE applications SET decision=? WHERE id=?', ('REJECTED', aid))
    update_application_status(aid, target, db)
    db.execute(
        'INSERT INTO audit_logs (id,user_id,application_id,action,new_value) VALUES (?,?,?,?,?)',
         (str(uuid.uuid4()), user['username'], aid, 'HUMAN_REVIEW', body.reason)
    )
    db.commit()
    return {'status': target}

def validated_meet_url(value: str | None):
    if value is None or not value.strip():
        return None
    value = value.strip()
    if not re.fullmatch('https://meet\\.google\\.com/[a-z]{3}-[a-z]{4}-[a-z]{3}', value):
        raise HTTPException(422, 'Use a Google Meet link in the format https://meet.google.com/abc-defg-hij')
    return value

class MeetLink(BaseModel):
    meet_url: str

@admin.patch('/interviews/{iid}/meet')
def update_meet(iid: str, body: MeetLink, db: sqlite3.Connection=Depends(get_request_db), user: dict=Depends(require_admin)):
    url = validated_meet_url(body.meet_url)
    if not url:
        raise HTTPException(422, 'Google Meet link required')
    db.execute('BEGIN IMMEDIATE')
    i = db.execute('SELECT * FROM interviews WHERE id=?', (iid,)).fetchone()
    if not i:
        raise HTTPException(404, 'Interview not found')
    if i['status'] != 'SCHEDULED':
        raise HTTPException(409, 'Interview is not scheduled')
    db.execute('UPDATE interviews SET meet_url=? WHERE id=?', (url, iid))
    db.execute(
        'INSERT INTO audit_logs (id,user_id,application_id,action,new_value) VALUES (?,?,?,?,?)',
         (str(uuid.uuid4()), user['username'], i['application_id'], 'MEET_LINK_UPDATED', iid)
    )
    db.commit()
    return {'meet_url': url}

class Schedule(BaseModel):
    interviewer_username: str
    scheduled_at: datetime
    meet_url: str | None = None

@admin.post('/applications/{aid}/interview', status_code=201)
def schedule(aid: str, body: Schedule, db: sqlite3.Connection=Depends(get_request_db)):
    db.execute('BEGIN IMMEDIATE')
    a = application(db, aid)
    if a['status'] != 'INTERVIEW_PENDING':
        raise HTTPException(409, 'Application must be approved for interview')
    if body.scheduled_at.tzinfo is None or body.scheduled_at <= datetime.now(timezone.utc):
        raise HTTPException(400, 'Future timezone-aware date required')
    if not db.execute("SELECT 1 FROM users WHERE username=? AND role='interviewer'", (body.interviewer_username,)).fetchone():
        raise HTTPException(404, 'Interviewer not found')
    iid = 'interview-' + str(uuid.uuid4())
    dt = body.scheduled_at.astimezone(timezone.utc)
    if db.execute(
        'SELECT 1 FROM interviews WHERE interviewer_username=? AND scheduled_date=? AND scheduled_time=? AND status=?',
         (body.interviewer_username, dt.date().isoformat(), dt.time().isoformat(), 'SCHEDULED')
    ).fetchone():
        raise HTTPException(409, 'Interviewer already booked at this time')
    db.execute(
        'INSERT INTO interviews (id,application_id,interviewer_username,scheduled_date,scheduled_time,meet_url) VALUES (?,?,?,?,?,?)',
         (iid, aid, body.interviewer_username, dt.date().isoformat(), dt.time().isoformat(), validated_meet_url(body.meet_url))
    )
    update_application_status(aid, 'INTERVIEW_SCHEDULED', db)
    db.commit()
    return {'id': iid, 'status': 'INTERVIEW_SCHEDULED', 'timezone': 'UTC'}

@interviewer.get('/interviews')
def assigned(db: sqlite3.Connection=Depends(get_request_db), user: dict=Depends(require_interviewer)):
    return [dict(r) for r in db.execute(
        'SELECT i.*,c.full_name,j.title AS job_title FROM interviews i JOIN applications a ON a.id=i.application_id JOIN candidates c ON c.id=a.candidate_id JOIN job_descriptions j ON j.id=a.job_id WHERE i.interviewer_username=?',
         (user['username'],)
    )]

@interviewer.get('/interviews/{iid}/panel')
def interview_panel(iid: str, db: sqlite3.Connection=Depends(get_request_db), user: dict=Depends(require_interviewer)):
    i = db.execute(
        'SELECT i.*,a.resume_snapshot,a.resume_score,a.qa_score,a.combined_score FROM interviews i JOIN applications a ON a.id=i.application_id WHERE i.id=? AND i.interviewer_username=?',
         (iid, user['username'])
    ).fetchone()
    if not i:
        raise HTTPException(404, 'Assigned interview not found')
    rows = db.execute(
        'SELECT q.question_text,aa.answer_text,aa.score FROM assessment_answers aa JOIN assessments s ON aa.assessment_id=s.id JOIN questions q ON q.id=aa.question_id WHERE s.application_id=?',
         (i['application_id'],)
    ).fetchall()
    return {
        'resume': i['resume_snapshot'],
         'resume_score': i['resume_score'],
         'assessment_score': i['qa_score'],
         'combined_score': i['combined_score'],
         'answers': [dict(r) for r in rows]
    }

class Feedback(BaseModel):
    score: float = Field(ge=0, le=100)
    notes: str = Field(min_length=1, max_length=10000)
    recommendation: Literal['SELECT', 'REJECT', 'REVIEW']

@interviewer.post('/interviews/{iid}/feedback')
def feedback(iid: str, body: Feedback, db: sqlite3.Connection=Depends(get_request_db), user: dict=Depends(require_interviewer)):
    db.execute('BEGIN IMMEDIATE')
    i = db.execute('SELECT * FROM interviews WHERE id=? AND interviewer_username=?', (iid, user['username'])).fetchone()
    if not i:
        raise HTTPException(404, 'Assigned interview not found')
    if i['status'] != 'SCHEDULED':
        raise HTTPException(409, 'Interview not open for feedback')
    db.execute("UPDATE interviews SET status='COMPLETED',score=?,notes=?,recommendation=? WHERE id=?", (body.score, body.notes, body.recommendation, iid))
    update_application_status(i['application_id'], 'FINAL_DECISION', db)
    db.commit()
    return {'status': 'FINAL_DECISION'}

class Decision(BaseModel):
    decision: Literal['SELECTED', 'REJECTED']
    reason: str = Field(min_length=1, max_length=5000)

@admin.post('/applications/{aid}/decision')
def decision(aid: str, body: Decision, db: sqlite3.Connection=Depends(get_request_db), user: dict=Depends(require_admin)):
    db.execute('BEGIN IMMEDIATE')
    a = application(db, aid)
    if a['status'] != 'FINAL_DECISION' or a['decision']:
        raise HTTPException(409, 'Application not ready for final decision')
    db.execute('UPDATE applications SET decision=? WHERE id=?', (body.decision, aid))
    update_application_status(aid, body.decision, db)
    db.execute(
        'INSERT INTO audit_logs (id,user_id,application_id,action,new_value) VALUES (?,?,?,?,?)',
         (str(uuid.uuid4()), user['username'], aid, 'FINAL_DECISION_REASON', body.reason)
    )
    db.commit()
    return {'status': body.decision}

@admin.get('/audit-logs')
def audit(db: sqlite3.Connection=Depends(get_request_db)):
    return [dict(r) for r in db.execute('SELECT * FROM audit_logs ORDER BY timestamp DESC')]

@admin.post('/applications/{aid}/assessment/close-expired')
def close_expired(aid: str, db: sqlite3.Connection=Depends(get_request_db)):
    db.execute('BEGIN IMMEDIATE')
    a = application(db, aid)
    s = db.execute('SELECT * FROM assessments WHERE application_id=?', (aid,)).fetchone()
    if a['status'] != 'ASSESSMENT_IN_PROGRESS' or not s or (not s['deadline_at']) or (datetime.fromisoformat(s['deadline_at']) > datetime.now(timezone.utc)):
        raise HTTPException(409, 'Assessment is not expired and in progress')
    for old in db.execute(
        'SELECT aa.id AS answer_id,aa.answer_text,q.* FROM assessment_answers aa JOIN questions q ON q.id=aa.question_id WHERE aa.assessment_id=? AND aa.score IS NULL',
         (s['id'],)
    ).fetchall():
        score, confidence, hits, justification = evaluate(old, old['answer_text'])
        db.execute(
            'UPDATE assessment_answers SET score=?,confidence=?,rubric_hits=?,justification=? WHERE id=?',
             (score, confidence, hits, justification, old['answer_id'])
        )
    db.execute("UPDATE assessments SET status='ASSESSMENT_COMPLETED',completed_at=CURRENT_TIMESTAMP WHERE id=?", (s['id'],))
    update_application_status(aid, 'ASSESSMENT_COMPLETED', db)
    result = finalize(db, s['id'])
    db.commit()
    return {'status': 'ASSESSMENT_COMPLETED', **result}

@admin.get('/dashboard')
def dashboard(db: sqlite3.Connection=Depends(get_request_db)):
    counts = {t: db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ('candidates', 'applications', 'job_descriptions', 'interviews')}
    counts['by_status'] = {r['status']: r['n'] for r in db.execute('SELECT status,COUNT(*) AS n FROM applications GROUP BY status')}
    return counts

@admin.get('/interviews')
def all_interviews(db: sqlite3.Connection=Depends(get_request_db)):
    return [dict(r) for r in db.execute('SELECT i.*,c.full_name,j.title AS job_title FROM interviews i JOIN applications a ON a.id=i.application_id JOIN candidates c ON c.id=a.candidate_id JOIN job_descriptions j ON j.id=a.job_id ORDER BY i.scheduled_date,i.scheduled_time')]
from .resume_pdf import pdf_response

@admin.get('/applications/{aid}/resume-pdf')
def admin_resume_pdf(aid: str, db: sqlite3.Connection=Depends(get_request_db)):
    return pdf_response(db, aid)

@interviewer.get('/interviews/{iid}/resume-pdf')
def interviewer_resume_pdf(iid: str, db: sqlite3.Connection=Depends(get_request_db), user: dict=Depends(require_interviewer)):
    row = db.execute('SELECT application_id FROM interviews WHERE id=? AND interviewer_username=?', (iid, user['username'])).fetchone()
    if not row:
        raise HTTPException(404, 'Interview not found')
    return pdf_response(db, row['application_id'])
