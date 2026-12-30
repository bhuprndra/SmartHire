import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest

from test_backend import auth, env
from app import ai_services, database
from app.advanced_routes import calendar_data, safe_csv
from app.scoring import evaluate, screen


def test_semantic_advisory(monkeypatch):
    monkeypatch.setenv('SMART_HIRE_AI', 'ollama')
    monkeypatch.setattr(ai_services, '_call', lambda path, data: {'embeddings': [[1.0, 0.0]]})
    job = {'must_have': '["Python"]', 'nice_to_have': '[]', 'experience_years': 0}
    score, details = screen(job, 'Python', 0)
    assert score == 100
    assert details['semantic_similarity'] == 100
    ai_services.embedding.cache_clear()


def test_llm_advice_and_fallback(monkeypatch):
    monkeypatch.setenv('SMART_HIRE_AI', 'ollama')
    monkeypatch.setattr(ai_services, '_generate', lambda *args: {'score': 88, 'feedback': 'Correct approach.'})
    question = {'question_text': 'What is Python?', 'reference_answer': 'Programming language', 'rubric': '{"score_5":["language"]}'}
    score, _, _, note = evaluate(question, 'Programming language')
    assert score == 100 and '88.0/100' in note
    monkeypatch.setattr(ai_services, '_generate', lambda *args: {'score': 999})
    assert ai_services.assessment_advice(question, 'answer') is None


def test_interview_question_template(monkeypatch):
    monkeypatch.delenv('SMART_HIRE_AI', raising=False)
    result = ai_services.interview_questions({'title': 'Developer', 'must_have': '["Python"]', 'summary': ''})
    assert 'templates' in result['method'] and 'Python' in result['questions'][0]['question']


def test_reports_recommendations_and_queue(env):
    admin, candidate = auth('admin1', 'admin'), auth('candidate1', 'candidate')
    assert env.get('/api/admin/reports/recruitment.csv', headers=candidate).status_code == 403
    report = env.get('/api/admin/reports/recruitment.csv?candidate_id=cand-1', headers=admin)
    assert report.status_code == 200 and 'Demo one' in report.text and 'Demo two' not in report.text
    assert env.get('/api/candidate/candidate2/recommendations', headers=candidate).status_code == 403
    assert env.get('/api/candidate/candidate1/recommendations', headers=candidate).status_code == 200
    assert env.get('/api/admin/notifications', headers=admin).status_code == 200
    assert safe_csv('=1+1') == "'=1+1"


def test_calendar_format_and_access(env):
    result = calendar_data({
        'scheduled_date': '2030-01-01',
         'scheduled_time': '10:00:00',
         'title': 'Developer',
         'meet_url': 'https://meet.google.com/abc-defg-hij',
         'id': 'demo'
    })
    assert 'DTSTART:20300101T100000Z' in result['ics']
    assert 'DTEND:20300101T103000Z' in result['ics']
    assert 'calendar.google.com' in result['google_calendar_url']
    assert env.get('/api/interviews/missing/calendar', headers=auth('candidate1', 'candidate')).status_code == 404
    assert env.post('/api/interviews/missing/questions', headers=auth('candidate1', 'candidate')).status_code == 403


def test_ocr_scanned_pdf():
    if not shutil.which('tesseract'):
        pytest.skip('Tesseract not installed')
    import fitz
    from PIL import Image, ImageDraw, ImageFont
    from io import BytesIO
    from app.resume_pdf import extract_resume
    image = Image.new('RGB', (900, 400), 'white')
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype('DejaVuSans.ttf', 48)
    draw.text((30, 80), 'Python SQL Developer', fill='black', font=font)
    data = BytesIO()
    image.save(data, format='PNG')
    with fitz.open() as doc:
        page = doc.new_page(width=450, height=200)
        page.insert_image(page.rect, stream=data.getvalue())
        pdf = doc.tobytes()
    assert 'Python' in extract_resume(pdf)


@pytest.mark.skipif(not os.getenv('TEST_POSTGRES_URL'), reason='No PostgreSQL test service')
def test_postgres_integration(monkeypatch, tmp_path):
    monkeypatch.setenv('DATABASE_URL', os.environ['TEST_POSTGRES_URL'])
    monkeypatch.setattr(database, 'DATA_FILE', tmp_path/'nonexistent.json')
    database.initialize_database()
    with database.create_connection() as db:
        db.execute('INSERT INTO users(username,password,role) VALUES (?,?,?) ON CONFLICT(username) DO NOTHING', ('postgres-ci', 'test', 'admin'))
        assert db.execute('SELECT role FROM users WHERE username=?', ('postgres-ci',)).fetchone()['role'] == 'admin'
        db.execute('DELETE FROM users WHERE username=?', ('postgres-ci',))
    db.close()
    # End-to-end smoke test, using a fresh test database provisioned by CI.
    from fastapi.testclient import TestClient
    from app.main import app
    from app.security import hash_password
    from contextlib import closing
    with closing(database.create_connection()) as db, db:
        db.execute('INSERT INTO users(username,password,role) VALUES (?,?,?) ON CONFLICT(username) DO NOTHING', ('pg_admin', hash_password('TestOnly123!'), 'admin'))
    with TestClient(app) as client:
        admin = auth('pg_admin', 'admin')
        email = 'pg_candidate@example.invalid'
        candidate = auth(email, 'candidate')
        registration = {'name': 'Postgres Demo', 'phone': '1234567890', 'email': email, 'password': 'TestOnly123!', 'confirm_password': 'TestOnly123!'}
        assert client.post('/api/auth/register', json=registration).status_code == 200
        job = {'title': 'PG smoke job', 'must_have': ['Python'], 'nice_to_have': ['SQL'], 'questions': [{'text': 'Explain a list', 'reference_answer': 'mutable ordered collection', 'rubric': {'score_5': ['mutable']}}]}
        r = client.post('/api/jobs', json=job, headers=admin)
        assert r.status_code == 201, r.text
        r = client.post(f'/api/candidate/{email}/applications', json={'job_id': r.json()['id'], 'technical_skills': ['Python', 'SQL']}, headers=candidate)
        assert r.status_code == 200, r.text
        aid = r.json()['application']['id']
        r = client.get(f'/api/candidate/{email}/dashboard', headers=candidate)
        assert r.status_code == 200 and r.json()['application']['id'] == aid
        r = client.post(f'/api/candidate/{email}/assessment/start', params={'application_id': aid}, headers=candidate)
        assert r.status_code == 200, r.text
        data = r.json()
        r = client.post(f'/api/candidate/{email}/assessment/{data["assessment_id"]}/answer', json={'question_id': data['questions'][0]['id'], 'answer_text': 'mutable ordered collection', 'time_taken_seconds': 5}, headers=candidate)
        assert r.status_code == 200 and r.json()['completed']
        assert client.get('/api/admin/reports/recruitment.csv', headers=admin).status_code == 200


def test_semantic_shortlist(monkeypatch):
    monkeypatch.setenv('SMART_HIRE_AI', 'ollama')
    monkeypatch.setattr(ai_services, '_call', lambda path, data: {'embeddings': [[1, 0], [1, 0], [0, 1]]})
    assert ai_services.semantic_shortlist('Python', ['Python', 'SQL']) == [100, 0]


def test_notification_outbox(env, monkeypatch):
    from app.notifications import enqueue_status, deliver_pending
    from contextlib import closing
    monkeypatch.delenv('SMTP_HOST', raising=False)
    with closing(database.create_connection()) as db, db:
        db.execute("UPDATE candidates SET email='notifications@example.com' WHERE id='cand-1'")
        enqueue_status(db, 'application-cand-1', 'ASSESSMENT_AVAILABLE')
        row = db.execute("SELECT * FROM notification_outbox WHERE recipient='notifications@example.com'").fetchone()
        assert row['status'] == 'PENDING'
        assert 'assessment available' in row['body']
        db.execute("UPDATE candidates SET email='one@example.invalid' WHERE id='cand-1'")
    assert deliver_pending() == 0
