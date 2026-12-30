"""Authenticated analytics downloads, job recommendations and interview tools."""
import csv
import io
import json
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from .ai_services import interview_questions, semantic_shortlist
from .auth_dependencies import get_current_user, require_admin, require_candidate_owner
from .database import get_request_db
from .scoring import matches

router = APIRouter(prefix='/api', tags=['Advanced features'])


def safe_csv(value):
    if value is None:
        return ''
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')):
        return "'" + value
    return value


@router.get('/admin/reports/recruitment.csv', dependencies=[Depends(require_admin)])
def recruitment_report(candidate_id: str | None = None, db=Depends(get_request_db)):
    sql = '''SELECT a.id, c.full_name, j.title AS job_title, a.status,
        a.resume_score, a.qa_score, a.combined_score, i.score AS interview_score,
        a.decision, a.applied_at FROM applications a JOIN candidates c ON c.id=a.candidate_id
        JOIN job_descriptions j ON j.id=a.job_id LEFT JOIN interviews i ON i.application_id=a.id'''
    rows = db.execute(sql + (' WHERE c.id=?' if candidate_id else '') + ' ORDER BY a.applied_at DESC', (candidate_id,) if candidate_id else ()).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Application ID', 'Candidate', 'Job', 'Status', 'Resume score', 'Assessment score', 'Combined score', 'Interview score', 'Decision', 'Applied at'])
    for row in rows:
        writer.writerow([safe_csv(row[key]) for key in (
            'id',
             'full_name',
             'job_title',
             'status',
             'resume_score',
             'qa_score',
             'combined_score',
             'interview_score',
             'decision',
             'applied_at'
        )])
    return Response(output.getvalue(), media_type='text/csv', headers={'Content-Disposition': 'attachment; filename=recruitment.csv', 'Cache-Control': 'no-store'})


@router.get('/candidate/{username}/recommendations', dependencies=[Depends(require_candidate_owner)])
def recommendations(username: str, db=Depends(get_request_db)):
    candidate = db.execute('SELECT id,resume FROM candidates WHERE user_id=?', (username,)).fetchone()
    if not candidate:
        raise HTTPException(404, 'Candidate not found')
    resume = candidate['resume'] or ''
    rows = db.execute('''SELECT id,title,must_have,nice_to_have FROM job_descriptions j
        WHERE is_active=1 AND NOT EXISTS (SELECT 1 FROM applications a WHERE a.job_id=j.id AND a.candidate_id=?)''', (candidate['id'],)).fetchall()
    results = []
    for job in rows:
        required = json.loads(job['must_have'] or '[]')
        preferred = json.loads(job['nice_to_have'] or '[]')
        matched = [skill for skill in required if matches(skill, resume)]
        bonus = [skill for skill in preferred if matches(skill, resume)]
        if not resume.strip():
            continue
        value = 100 * (0.8 * len(matched)/max(1, len(required)) + 0.2 * len(bonus)/max(1, len(preferred))) if preferred else 100 * len(matched)/max(1, len(required))
        results.append({
            'id': job['id'],
             'title': job['title'],
             'match': round(value, 1),
             'matched_skills': matched,
             'missing_skills': [s for s in required if s not in matched],
             '_requirements': ' '.join([job['title'], *required, *preferred])
        })
    shortlist = sorted(results, key=lambda x: (-x['match'], x['title']))[:8]
    semantic = semantic_shortlist(resume, [row.pop('_requirements') for row in shortlist])
    for row, similarity in zip(shortlist, semantic):
        row['semantic_similarity'] = similarity
        row['recommendation_score'] = round(0.7*row['match'] + 0.3*similarity, 1) if similarity is not None else row['match']
        row['method'] = 'Skill overlap + local embeddings' if similarity is not None else 'Skill overlap'
    return sorted(shortlist, key=lambda row: (-row['recommendation_score'], row['title']))


def authorized_interview(db, iid, user):
    row = db.execute('''SELECT i.*, j.title, j.must_have,j.summary,c.user_id AS candidate_username
        FROM interviews i JOIN applications a ON a.id=i.application_id
        JOIN candidates c ON c.id=a.candidate_id JOIN job_descriptions j ON j.id=a.job_id
        WHERE i.id=?''', (iid,)).fetchone()
    if not row or (user['role'] == 'interviewer' and row['interviewer_username'] != user['username']) or (user['role'] == 'candidate' and row['candidate_username'] != user['username']):
        raise HTTPException(404, 'Interview not found')
    return row


@router.post('/interviews/{iid}/questions')
def draft_questions(iid: str, db=Depends(get_request_db), user=Depends(get_current_user)):
    if user['role'] not in ('admin', 'interviewer'):
        raise HTTPException(403, 'Interviewer or admin required')
    return interview_questions(authorized_interview(db, iid, user))


def escape_ics(value):
    return str(value or '').replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\r', '').replace('\n', '\\n')


def calendar_data(row):
    start = datetime.fromisoformat(row['scheduled_date']+'T'+row['scheduled_time']).replace(tzinfo=timezone.utc)
    end = start + timedelta(minutes=30)
    stamp = lambda date: date.strftime('%Y%m%dT%H%M%SZ')
    title = 'SmartHire interview: ' + row['title']
    link = row['meet_url'] or ''
    params = {'action': 'TEMPLATE', 'text': title, 'dates': stamp(start)+'/'+stamp(end), 'details': 'Open SmartHire for interview details.', 'location': link}
    ics = '\r\n'.join([
        'BEGIN:VCALENDAR',
         'VERSION:2.0',
         'PRODID:-//SmartHire//Interviews//EN',
         'BEGIN:VEVENT',
         'UID:'+escape_ics(row['id'])+'@smarthire.local',
         'DTSTAMP:'+stamp(datetime.now(timezone.utc)),
         'DTSTART:'+stamp(start),
         'DTEND:'+stamp(end),
         'SUMMARY:'+escape_ics(title),
         'LOCATION:'+escape_ics(link),
         'END:VEVENT',
         'END:VCALENDAR',
         ''
    ])
    return {'google_calendar_url': 'https://calendar.google.com/calendar/render?'+urlencode(params), 'ics': ics}


@router.get('/interviews/{iid}/calendar')
def calendar(iid: str, db=Depends(get_request_db), user=Depends(get_current_user)):
    return calendar_data(authorized_interview(db, iid, user))


@router.get('/admin/notifications', dependencies=[Depends(require_admin)])
def notification_summary(db=Depends(get_request_db)):
    return {row['status']: row['n'] for row in db.execute('SELECT status, COUNT(*) AS n FROM notification_outbox GROUP BY status')}
