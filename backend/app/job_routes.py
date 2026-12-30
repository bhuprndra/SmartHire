import sqlite3, json, uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from .database import get_request_db
from .auth_dependencies import require_admin
router = APIRouter(tags=['Jobs'])

class Question(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    reference_answer: str = Field(min_length=1, max_length=20000)
    rubric: dict[str, list[str]] = Field(default_factory=dict)

class Job(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    location: str = ''
    experience_years: float = Field(default=0, ge=0, le=80)
    education: str = ''
    must_have: list[str] = Field(min_length=1)
    nice_to_have: list[str] = Field(default_factory=list)
    resume_weight: float = Field(default=0.6, ge=0, le=1)
    qa_weight: float = Field(default=0.4, ge=0, le=1)
    pass_threshold: float = Field(default=70, ge=0, le=100)
    confidence_cutoff: float = Field(default=0.6, ge=0, le=1)
    summary: str = ''
    questions: list[Question] = Field(min_length=1, max_length=100)

def public_job(row):
    d = dict(row)
    for key in ('must_have', 'nice_to_have'):
        d[key] = json.loads(d[key] or '[]')
    return d

@router.get('/jobs')
@router.get('/api/jobs')
def jobs(db: sqlite3.Connection=Depends(get_request_db)):
    return [public_job(r) for r in db.execute('SELECT * FROM job_descriptions WHERE is_active=1 ORDER BY title')]

@router.get('/api/jobs/{job_id}')
def job(job_id: str, db: sqlite3.Connection=Depends(get_request_db)):
    row = db.execute('SELECT * FROM job_descriptions WHERE id=?', (job_id,)).fetchone()
    if not row:
        raise HTTPException(404, 'Job not found')
    return public_job(row)

@router.post('/jobs', status_code=201, dependencies=[Depends(require_admin)])
@router.post('/api/jobs', status_code=201, dependencies=[Depends(require_admin)])
def create_job(body: Job, db: sqlite3.Connection=Depends(get_request_db)):
    if abs(body.resume_weight + body.qa_weight - 1) > 1e-08:
        raise HTTPException(400, 'Weights must sum to 1')
    jid = 'jd-' + str(uuid.uuid4())
    with db:
        db.execute(
            'INSERT INTO job_descriptions (id,title,location,experience_years,education,must_have,nice_to_have,resume_weight,qa_weight,pass_threshold,confidence_cutoff,summary) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
             (jid, body.title, body.location, body.experience_years, body.education, json.dumps(body.must_have), json.dumps(body.nice_to_have), body.resume_weight, body.qa_weight, body.pass_threshold, body.confidence_cutoff, body.summary)
        )
        for i, q in enumerate(body.questions, 1):
            db.execute(
                'INSERT INTO questions (id,jd_id,question_number,question_text,reference_answer,rubric) VALUES (?,?,?,?,?,?)',
                 ('q-' + str(uuid.uuid4()), jid, i, q.text, q.reference_answer, json.dumps(q.rubric))
            )
    return {'id': jid, 'title': body.title, 'question_count': len(body.questions)}

class JobAvailability(BaseModel):
    is_active: bool

@router.patch('/api/jobs/{job_id}/availability', dependencies=[Depends(require_admin)])
def availability(job_id: str, body: JobAvailability, db: sqlite3.Connection=Depends(get_request_db)):
    with db:
        result = db.execute('UPDATE job_descriptions SET is_active=? WHERE id=?', (int(body.is_active), job_id))
        if not result.rowcount:
            raise HTTPException(404, 'Job not found')
    return {'id': job_id, 'is_active': body.is_active}

@router.get('/api/admin/jobs', dependencies=[Depends(require_admin)])
def all_jobs(db: sqlite3.Connection=Depends(get_request_db)):
    return [public_job(r) for r in db.execute('SELECT * FROM job_descriptions ORDER BY title')]
