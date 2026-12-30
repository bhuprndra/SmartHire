import os, sys, json, sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone
import pytest
import jwt
os.environ['JWT_SECRET_KEY'] = 'test-only-secret-key-which-is-long-enough-1234567890'
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app.main import app
from app import database
from app.security import hash_password, verify_password, create_access_token, SECRET_KEY, ALGORITHM

@pytest.fixture(scope='module')
def env(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('db')
    database.DB_FILE = tmp / 'test.db'
    database.DATA_FILE = tmp / 'Input_Data.json'
    seed = {
        'users': [{'username': u, 'password': 'TestPass123!', 'role': r} for u, r in [('admin1', 'admin'), ('candidate1', 'candidate'), ('candidate2', 'candidate'), ('interviewer1', 'interviewer'), ('interviewer2', 'interviewer')]],
         'job_descriptions': [{'id': 'jd-1', 'title': 'Test job', 'location': 'Test', 'experience_years': 0, 'education': '', 'must_have': ['Python'], 'nice_to_have': ['SQL'], 'weights': {'resume': 0.6, 'qa': 0.4}, 'pass_threshold': 70, 'confidence_cutoff': 0.6, 'summary': 'Test'}],
         'questions': [{'id': 'q-1', 'jd_id': 'jd-1', 'text': 'Python?', 'reference_answer': 'Python is a programming language', 'rubric': {'score_5': ['Python', 'programming language']}}],
         'candidates': [{'id': 'cand-1', 'user': 'candidate1', 'name': 'Demo one', 'email': 'one@example.invalid', 'applied_jd': 'jd-1', 'experience_years': 1, 'education': '', 'location': '', 'profile_type': 'demo', 'resume': 'Python SQL'}, {'id': 'cand-2', 'user': 'candidate2', 'name': 'Demo two', 'email': 'two@example.invalid', 'applied_jd': 'jd-1', 'experience_years': 0, 'education': '', 'location': '', 'profile_type': 'demo', 'resume': 'Other'}]
    }
    database.DATA_FILE.write_text(json.dumps(seed))
    with TestClient(app) as client:
        yield client

def auth(user, role):
    return {'Authorization': 'Bearer ' + create_access_token(user, role)}

def test_initialization(env):
    database.initialize_database()
    db = database.create_connection()
    assert db.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 5
    assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    db.close()
    assert env.get('/health').status_code == 200

def test_password():
    h = hash_password('hello')
    assert verify_password('hello', h)
    assert not verify_password('wrong', h)
    assert not verify_password('hello', 'bad')

@pytest.mark.parametrize('username,role', [('candidate1', 'candidate'), ('admin1', 'admin'), ('interviewer1', 'interviewer')])
def test_login(env, username, role):
    r = env.post('/login', json={'username': username, 'password': 'TestPass123!'})
    assert r.status_code == 200, r.text
    assert r.json()['role'] == role
    assert r.json()['access_token']

def test_bad_login(env):
    assert env.post('/login', json={'username': 'candidate1', 'password': 'wrong'}).status_code == 401

def test_candidate_login(env):
    assert env.post('/api/auth/login', json={'email': 'candidate1', 'password': 'TestPass123!'}).status_code == 200

@pytest.mark.parametrize('kind', ['missing', 'invalid', 'expired', 'wrong_signature', 'wrong_role'])
def test_jwt(env, kind):
    h = {}
    now = datetime.now(timezone.utc)
    if kind == 'invalid':
        h = {'Authorization': 'Bearer invalid'}
    elif kind == 'expired':
        h = {'Authorization': 'Bearer ' + jwt.encode(
            {'sub': 'candidate1', 'role': 'candidate', 'iat': now - timedelta(hours=2), 'exp': now - timedelta(hours=1)},
             SECRET_KEY,
             algorithm=ALGORITHM
        )}
    elif kind == 'wrong_signature':
        h = {'Authorization': 'Bearer ' + jwt.encode(
            {'sub': 'candidate1', 'role': 'candidate', 'iat': now, 'exp': now + timedelta(hours=1)},
             'x' * 40,
             algorithm=ALGORITHM
        )}
    elif kind == 'wrong_role':
        h = auth('candidate1', 'admin')
    assert env.get('/api/candidate/candidate1/dashboard', headers=h).status_code == 401

def test_ownership_rbac(env):
    h = auth('candidate1', 'candidate')
    assert env.get('/api/candidate/candidate1/dashboard', headers=h).status_code == 200
    assert env.get('/api/candidate/candidate2/dashboard', headers=h).status_code == 403
    assert env.get('/debug/users', headers=h).status_code == 403
    assert env.get('/debug/users', headers=auth('admin1', 'admin')).status_code == 200
    assert env.get('/api/admin/applications', headers=auth('interviewer1', 'interviewer')).status_code == 403

def test_register(env):
    body = {'name': 'Demo new', 'phone': '1234567890', 'email': 'new@example.invalid', 'password': 'StrongPass123!', 'confirm_password': 'StrongPass123!'}
    r = env.post('/api/auth/register', json=body)
    assert r.status_code == 200, r.text
    assert env.post('/api/auth/register', json=body).status_code == 400
    assert env.post('/login', json={'username': body['email'], 'password': body['password']}).status_code == 200

def test_workflow(env):
    admin = auth('admin1', 'admin')
    cand = auth('candidate1', 'candidate')
    interviewer = auth('interviewer1', 'interviewer')
    body = {
        'title': 'Backend demo',
         'must_have': ['Python'],
         'nice_to_have': ['SQL'],
         'questions': [{'text': 'Explain a list', 'reference_answer': 'mutable ordered collection', 'rubric': {'score_5': ['mutable', 'ordered collection']}}]
    }
    assert env.post('/api/jobs', headers=cand, json=body).status_code == 403
    assert env.post('/api/jobs', headers=admin, json={**body, 'qa_weight': 0.9}).status_code == 400
    r = env.post('/api/jobs', headers=admin, json=body)
    assert r.status_code == 201, r.text
    jid = r.json()['id']
    assert any((j['id'] == jid for j in env.get('/jobs').json()))
    url = '/api/candidate/candidate1/applications'
    payload = {'job_id': jid, 'technical_skills': ['Python', 'SQL'], 'experience_years': 2}
    r = env.post(url, headers=cand, json=payload)
    assert r.status_code == 200, r.text
    a = r.json()['application']
    aid = a['id']
    assert a['resume_score'] == 100
    assert a['status'] == 'ASSESSMENT_AVAILABLE'
    assert env.post(url, headers=cand, json=payload).status_code == 400
    assert env.post(url, headers=cand, json={**payload, 'job_id': 'nonexistent'}).status_code == 404
    assert len(env.get(url, headers=cand).json()) == 2
    r = env.post('/api/candidate/candidate1/assessment/start', headers=cand, params={'application_id': aid})
    assert r.status_code == 200, r.text
    s = r.json()
    sid = s['assessment_id']
    qid = s['questions'][0]['id']
    assert 'reference_answer' not in s['questions'][0]
    ans = f'/api/candidate/candidate1/assessment/{sid}/answer'
    answer = {'question_id': qid, 'answer_text': 'mutable ordered collection', 'time_taken_seconds': 12}
    assert env.post(ans, headers=cand, json={**answer, 'question_id': 'bad'}).status_code == 404
    assert env.post(ans, headers=cand, json={**answer, 'question_id': 'q-1'}).status_code == 400
    assert env.post(ans, headers=cand, json={**answer, 'tab_switch_count': -1}).status_code == 422
    r = env.post(ans, headers=cand, json=answer)
    assert r.status_code == 200, r.text
    assert r.json()['completed']
    assert r.json()['combined_score'] == 100
    assert env.post(ans, headers=cand, json=answer).status_code == 400
    assert env.post(f'/api/admin/applications/{aid}/review', headers=admin, json={'advance': True, 'reason': 'Reviewed demonstration answers'}).status_code == 200
    sched = {'interviewer_username': 'interviewer1', 'scheduled_at': (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}
    assert env.post(f'/api/admin/applications/{aid}/interview', headers=admin, json={**sched, 'meet_url': 'https://evil.example'}).status_code == 422
    r = env.post(f'/api/admin/applications/{aid}/interview', headers=admin, json={**sched, 'meet_url': 'https://meet.google.com/xyz-abcd-efg'})
    assert r.status_code == 201, r.text
    iid = r.json()['id']
    assert env.get(f'/api/candidate/candidate1/dashboard?application_id={aid}', headers=cand).json()['interview']['meet_url'] == 'https://meet.google.com/xyz-abcd-efg'
    assert any((i['id'] == iid for i in env.get('/api/interviewer/interviews', headers=interviewer).json()))
    link = 'https://meet.google.com/abc-defg-hij'
    patch = f'/api/admin/interviews/{iid}/meet'
    assert env.patch(patch, headers=cand, json={'meet_url': link}).status_code == 403
    assert env.patch(patch, headers=admin, json={'meet_url': 'https://evil.example/abc-defg-hij'}).status_code == 422
    assert env.patch(patch, headers=admin, json={'meet_url': link}).status_code == 200
    assert env.get(f'/api/candidate/candidate1/dashboard?application_id={aid}', headers=cand).json()['interview']['meet_url'] == link
    assert next((i for i in env.get('/api/interviewer/interviews', headers=interviewer).json() if i['id'] == iid))['meet_url'] == link
    panel = f'/api/interviewer/interviews/{iid}/panel'
    assert env.get(panel, headers=auth('interviewer2', 'interviewer')).status_code == 404
    assert env.get(panel, headers=cand).status_code == 403
    assert env.get(panel, headers=interviewer).json()['answers'][0]['answer_text'] == 'mutable ordered collection'
    f = {'score': 85, 'notes': 'Demo interview feedback', 'recommendation': 'SELECT'}
    assert env.post(f'/api/interviewer/interviews/{iid}/feedback', headers=auth('interviewer2', 'interviewer'), json=f).status_code == 404
    assert env.post(f'/api/interviewer/interviews/{iid}/feedback', headers=interviewer, json=f).status_code == 200
    r = env.post(f'/api/admin/applications/{aid}/decision', headers=admin, json={'decision': 'SELECTED', 'reason': 'Human reviewed all evidence'})
    assert r.status_code == 200, r.text
    assert env.get(f'/api/candidate/candidate1/dashboard?application_id={aid}', headers=cand).json()['application']['status'] == 'SELECTED'
    assert env.get('/api/admin/audit-logs', headers=admin).json()

def test_low_score_and_legacy_screen(env):
    admin = auth('admin1', 'admin')
    r = env.post('/api/admin/applications/application-cand-2/screen', headers=admin)
    assert r.status_code == 200, r.text
    assert r.json()['status'] == 'RESUME_REVIEW'
    assert env.post('/api/candidate/candidate2/assessment/start', headers=auth('candidate2', 'candidate')).status_code == 403

def test_deadline(env):
    admin = auth('admin1', 'admin')
    cand = auth('candidate1', 'candidate')
    r = env.post('/api/admin/applications/application-cand-1/screen', headers=admin)
    assert r.status_code == 200, r.text
    r = env.post('/api/candidate/candidate1/assessment/start?application_id=application-cand-1', headers=cand)
    assert r.status_code == 200, r.text
    sid = r.json()['assessment_id']
    db = database.create_connection()
    db.execute('UPDATE assessments SET deadline_at=? WHERE id=?', ((datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(), sid))
    db.commit()
    db.close()
    assert env.post(f'/api/candidate/candidate1/assessment/{sid}/answer', headers=cand, json={'question_id': 'q-1', 'answer_text': 'test'}).status_code == 403

def test_candidate_email_login(env):
    assert env.post('/api/auth/login', json={'email': 'one@example.invalid', 'password': 'TestPass123!'}).status_code == 200

def test_invalid_registration(env):
    assert env.post(
        '/api/auth/register',
         json={'name': 'Demo', 'phone': '123', 'email': 'not-email', 'password': 'TestPass123!', 'confirm_password': 'TestPass123!'}
    ).status_code == 400

def test_close_expired(env):
    r = env.post('/api/admin/applications/application-cand-1/assessment/close-expired', headers=auth('admin1', 'admin'))
    assert r.status_code == 200, r.text
    assert r.json()['qa_score'] == 0

def test_repeated_seed_preserves_new_records(env):
    db = database.create_connection()
    before = db.execute('SELECT COUNT(*) FROM applications').fetchone()[0]
    h = db.execute("SELECT password FROM users WHERE username='candidate1'").fetchone()[0]
    db.close()
    database.initialize_database()
    db = database.create_connection()
    assert db.execute('SELECT COUNT(*) FROM applications').fetchone()[0] == before
    assert db.execute("SELECT password FROM users WHERE username='candidate1'").fetchone()[0] == h
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    db.close()

def test_legacy_schema_guard(tmp_path, monkeypatch):
    old = tmp_path / 'legacy.db'
    c = sqlite3.connect(old)
    c.execute('CREATE TABLE assessments (id INTEGER PRIMARY KEY, screening_id INTEGER)')
    c.commit()
    c.close()
    monkeypatch.setattr(database, 'DB_FILE', old)
    with pytest.raises(RuntimeError, match='Unsupported legacy'):
        database.create_tables()
    c = sqlite3.connect(old)
    assert c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall() == [('assessments',)]
    c.close()

def test_job_close_reopen(env):
    admin = auth('admin1', 'admin')
    cand = auth('candidate2', 'candidate')
    jobs = env.get('/api/jobs').json()
    jid = next((x['id'] for x in jobs if x['title'] == 'Backend demo'))
    url = f'/api/jobs/{jid}/availability'
    assert env.patch(url, headers=cand, json={'is_active': False}).status_code == 403
    assert env.patch(url, headers=admin, json={'is_active': False}).status_code == 200
    assert jid not in [j['id'] for j in env.get('/api/jobs').json()]
    assert env.post('/api/candidate/candidate2/applications', headers=cand, json={'job_id': jid, 'resume_text': 'Python SQL'}).status_code == 409
    assert env.patch(url, headers=admin, json={'is_active': True}).status_code == 200
    assert jid in [j['id'] for j in env.get('/api/jobs').json()]

def test_admin_dashboard(env):
    admin = auth('admin1', 'admin')
    r = env.get('/api/admin/dashboard', headers=admin)
    assert r.status_code == 200 and r.json()['by_status']['SELECTED'] == 1
    assert len(env.get('/api/admin/interviews', headers=admin).json()) == 1

def test_pdf_application_and_access(env):
    from io import BytesIO
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
    page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b'BT /F1 12 Tf 20 200 Td (Python SQL) Tj ET')
    page[NameObject('/Contents')] = writer._add_object(stream)
    buffer = BytesIO()
    writer.write(buffer)
    pdf = buffer.getvalue()
    admin = auth('admin1', 'admin')
    cand = auth('candidate1', 'candidate')
    job = env.post(
        '/api/jobs',
         headers=admin,
         json={'title': 'PDF demo', 'must_have': ['Python'], 'nice_to_have': ['SQL'], 'questions': [{'text': 'Python?', 'reference_answer': 'Python', 'rubric': {}}]}
    )
    assert job.status_code == 201, job.text
    url = '/api/candidate/candidate1/applications/pdf'
    data = {'application': json.dumps({'job_id': job.json()['id'], 'experience_years': 2})}

    def upload(payload, headers=cand):
        return env.post(url, headers=headers, data=data, files={'resume': ('resume.pdf', payload, 'application/pdf')})
    assert upload(b'not a pdf').status_code == 400
    assert upload(b'%PDF-' + b'x' * (5 * 1024 * 1024)).status_code == 413
    assert upload(pdf, auth('candidate2', 'candidate')).status_code == 403
    blank = PdfWriter()
    blank.add_blank_page(width=100, height=100)
    b = BytesIO()
    blank.write(b)
    assert upload(b.getvalue()).status_code == 400
    r = upload(pdf)
    assert r.status_code == 200, r.text
    aid = r.json()['application']['id']
    assert r.json()['application']['resume_score'] == 100
    assert upload(pdf).status_code == 400
    path = f'/api/admin/applications/{aid}/resume-pdf'
    assert env.get(path, headers=admin).content == pdf
    assert env.get(path, headers=cand).status_code == 403
    assert env.get(path).status_code == 401
    assert env.get(path, headers=auth('interviewer1', 'interviewer')).status_code == 403
    db = database.create_connection()
    assert db.execute('SELECT resume_snapshot FROM applications WHERE id=?', (aid,)).fetchone()[0] == 'Python SQL'
    db.close()
    start = env.post('/api/candidate/candidate1/assessment/start', headers=cand, params={'application_id': aid})
    assert start.status_code == 200, start.text
    a = start.json()
    r = env.post(
        f"/api/candidate/candidate1/assessment/{a['assessment_id']}/answer",
         headers=cand,
         json={'question_id': a['questions'][0]['id'], 'answer_text': 'Python', 'time_taken_seconds': 1}
    )
    assert r.status_code == 200, r.text
    assert env.post(f'/api/admin/applications/{aid}/review', headers=admin, json={'advance': True, 'reason': 'Reviewed PDF and answers'}).status_code == 200
    r = env.post(
        f'/api/admin/applications/{aid}/interview',
         headers=admin,
         json={'interviewer_username': 'interviewer1', 'scheduled_at': (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(), 'meet_url': 'https://meet.google.com/abc-defg-hij'}
    )
    assert r.status_code == 201, r.text
    path = f"/api/interviewer/interviews/{r.json()['id']}/resume-pdf"
    assert env.get(path, headers=auth('interviewer1', 'interviewer')).content == pdf
    assert env.get(path, headers=auth('interviewer2', 'interviewer')).status_code == 404

def test_login_accepts_seeded_candidate_email(env):
    response = env.post('/login', json={'username': ' ONE@example.invalid ', 'password': 'TestPass123!'})
    assert response.status_code == 200, response.text
    assert response.json()['username'] == 'candidate1'
    assert response.json()['role'] == 'candidate'

def test_resume_preserves_answered_question_ids_and_owner(env):
    admin, candidate = (auth('admin1', 'admin'), auth('candidate1', 'candidate'))
    response = env.post(
        '/api/jobs',
         headers=admin,
         json={'title': 'Resume regression', 'must_have': ['Python'], 'questions': [{'text': 'Question ' + str(i), 'reference_answer': 'Python'} for i in range(1, 4)]}
    )
    assert response.status_code == 201
    response = env.post('/api/candidate/candidate1/applications', headers=candidate, json={'job_id': response.json()['id'], 'technical_skills': 'Python'})
    assert response.status_code == 200
    aid = response.json()['application']['id']
    url = '/api/candidate/candidate1/assessment/start'
    first = env.post(url, headers=candidate, params={'application_id': aid}).json()
    assert first['answered_question_ids'] == []
    second = first['questions'][1]['id']
    response = env.post(f"/api/candidate/candidate1/assessment/{first['assessment_id']}/answer", headers=candidate, json={'question_id': second, 'answer_text': 'Python'})
    assert response.status_code == 200, response.text
    resumed = env.post(url, headers=candidate, params={'application_id': aid}).json()
    assert resumed['answered_question_ids'] == [second]
    assert resumed['current_question'] == 1
    assert resumed['deadline_at'] == first['deadline_at']
    assert env.post(url, headers=auth('candidate2', 'candidate'), params={'application_id': aid}).status_code == 403
    rows = env.get(f'/api/admin/applications/{aid}/answers', headers=admin).json()
    assert len(rows) == 1 and rows[0]['question_number'] == 2 and (rows[0]['score'] == 100)

def test_candidate_specific_chart_data(env):
    admin, cand = (auth('admin1', 'admin'), auth('candidate1', 'candidate'))
    own = env.get('/api/candidate/candidate1/applications', headers=cand).json()
    assert own and all(('interview_score' in a for a in own))
    all_apps = env.get('/api/admin/applications', headers=admin).json()
    assert {a['id'] for a in own} == {a['id'] for a in all_apps if a['user_id'] == 'candidate1'}
    assert any((a['user_id'] == 'candidate2' for a in all_apps))
    interview = next((a for a in own if a['interview_score'] is not None))
    dashboard = env.get('/api/candidate/candidate1/dashboard', headers=cand, params={'application_id': interview['id']}).json()
    assert dashboard['application']['id'] == interview['id']
    assert dashboard['interview']['score'] == interview['interview_score']
    other = next((a for a in all_apps if a['user_id'] == 'candidate2'))
    assert env.get('/api/candidate/candidate1/dashboard', headers=cand, params={'application_id': other['id']}).status_code == 404

def test_structured_application_details_saved(env):
    admin, cand = (auth('admin1', 'admin'), auth('candidate1', 'candidate'))
    job = env.post(
        '/api/jobs',
         headers=admin,
         json={'title': 'Details regression', 'must_have': ['Python'], 'questions': [{'text': 'Python?', 'reference_answer': 'Python'}]}
    ).json()
    response = env.post(
        '/api/candidate/candidate1/applications',
         headers=cand,
         json={'job_id': job['id'], 'resume_text': 'Python', 'technical_skills': 'SQL', 'experience_years': 2, 'projects': 'Project A'}
    )
    assert response.status_code == 200, response.text
    aid = response.json()['application']['id']
    row = next((a for a in env.get('/api/admin/applications', headers=admin).json() if a['id'] == aid))
    assert json.loads(row['application_details'])['projects'] == 'Project A'
    assert row['resume_snapshot'] == 'Python'

def test_admin_portal_load_with_login_token(env):
    login = env.post('/login', json={'username': 'admin1', 'password': 'TestPass123!'})
    assert login.status_code == 200
    assert login.json()['role'] == 'admin'
    headers = {'Authorization': 'Bearer ' + login.json()['access_token']}
    for resource in ['dashboard', 'applications', 'jobs', 'interviewers', 'interviews', 'candidates', 'audit-logs']:
        response = env.get('/api/admin/' + resource, headers=headers)
        assert response.status_code == 200, (resource, response.text)
        assert isinstance(response.json(), dict if resource == 'dashboard' else list)
