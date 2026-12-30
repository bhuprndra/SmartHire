"""Set up a local SmartHire workspace; never overwrite existing secrets or records."""
import argparse
import getpass
import json
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = ROOT / 'data' / 'Input_Data.json'
ENV = ROOT / '.env'


def configure_environment():
    if not ENV.exists():
        with ENV.open('x', encoding='utf-8') as stream:
            stream.write(f'JWT_SECRET_KEY={secrets.token_urlsafe(48)}\nJWT_ALGORITHM=HS256\nJWT_ACCESS_TOKEN_EXPIRE_MINUTES=120\n')
        print('Created a unique local JWT secret in backend/.env.')
    else:
        print('Existing backend/.env retained.')


def make_demo():
    if SEED.exists() or (ROOT / 'smarthire.db').exists():
        raise SystemExit('Demo setup requires a fresh workspace: existing seed or database was found. Nothing overwritten.')
    accounts = [
        ('demo_admin', 'admin'), ('demo_interviewer', 'interviewer'),
        ('demo_candidate', 'candidate'), ('demo_candidate2', 'candidate'),
    ]
    users = [{'username': name, 'role': role, 'password': secrets.token_urlsafe(15)} for name, role in accounts]
    jobs = [
        {'id': 'demo-python', 'title': 'Python Developer', 'must_have': ['Python', 'SQL'], 'nice_to_have': ['FastAPI'], 'experience_years': 1},
        {'id': 'demo-data', 'title': 'Data Analyst', 'must_have': ['Python', 'SQL'], 'nice_to_have': ['Pandas'], 'experience_years': 0},
    ]
    for job in jobs:
        job.update(
            location='Remote',
             education='',
             weights={'resume': .6, 'qa': .4},
             pass_threshold=70,
             confidence_cutoff=.6,
             summary='Synthetic demonstration job. Replace or close it for real recruiting.'
        )
    questions = []
    for job in jobs:
        for n, (text, answer, keywords) in enumerate([
            ('What is a Python list?', 'A list is a mutable ordered collection.', ['mutable', 'ordered collection']),
            ('What is a SQL JOIN?', 'A JOIN combines rows from related tables.', ['rows', 'tables']),
        ], 1):
            questions.append({'id': f"{job['id']}-q{n}", 'jd_id': job['id'], 'text': text, 'reference_answer': answer, 'rubric': {'score_5': keywords}})
    candidates = [
        {
            'id': 'demo-c1',
             'user': 'demo_candidate',
             'name': 'Demo Candidate One',
             'email': 'one@example.invalid',
             'applied_jd': 'demo-python',
             'experience_years': 2,
             'education': 'MCA',
             'location': 'Demo city',
             'profile_type': 'demo',
             'resume': 'Python SQL FastAPI projects'
        },
        {
            'id': 'demo-c2',
             'user': 'demo_candidate2',
             'name': 'Demo Candidate Two',
             'email': 'two@example.invalid',
             'applied_jd': 'demo-data',
             'experience_years': 0,
             'education': 'BSc',
             'location': 'Demo city',
             'profile_type': 'demo',
             'resume': 'Excel and basic SQL'
        },
    ]
    SEED.parent.mkdir(exist_ok=True)
    with SEED.open('x', encoding='utf-8') as stream:
        json.dump({'users': users, 'candidates': candidates, 'job_descriptions': jobs, 'questions': questions}, stream, indent=2)
    print('\nGenerated LOCAL demo login credentials (keep private):')
    for u in users:
        print(f"  {u['role']:12} {u['username']:20} {u['password']}")
    print('These credentials are also in backend/data/Input_Data.json. Do not commit that file.\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo', action='store_true', help='Generate fictional candidates, jobs and random passwords in a fresh workspace.')
    parser.add_argument('--create-admin', metavar='USERNAME')
    parser.add_argument('--create-interviewer', metavar='USERNAME')
    parser.add_argument('--reset-admin', metavar='USERNAME', help='Reset an existing admin password locally, without deleting data.')
    args = parser.parse_args()
    configure_environment()
    if args.demo:
        make_demo()
    from app.database import initialize_database, create_connection
    from app.security import hash_password
    initialize_database()
    db = create_connection()
    try:
        if args.demo:
            from app.scoring import screen
            from app.status_service import process_resume_score
            with db:
                for a in db.execute("SELECT a.id,c.resume,c.experience_years,a.job_id FROM applications a JOIN candidates c ON c.id=a.candidate_id WHERE a.status='RESUME_SCREENING'").fetchall():
                    job = db.execute('SELECT * FROM job_descriptions WHERE id=?', (a['job_id'],)).fetchone()
                    value, details = screen(job, a['resume'], a['experience_years'])
                    db.execute('UPDATE applications SET resume_snapshot=?, screening_details=? WHERE id=?', (a['resume'], json.dumps(details), a['id']))
                    process_resume_score(a['id'], value, db)
        if args.reset_admin:
            row = db.execute('SELECT username,role FROM users WHERE LOWER(username)=LOWER(?)', (args.reset_admin.strip(),)).fetchone()
            if not row or row['role'] != 'admin':
                raise SystemExit('Admin account not found. Use --create-admin to create one. No data changed.')
            password = getpass.getpass(f'New password for {row["username"]}: ')
            if not 12 <= len(password) <= 256 or password != getpass.getpass('Confirm password: '):
                raise SystemExit('Passwords must match and contain 12–256 characters.')
            with db:
                db.execute("UPDATE users SET password=? WHERE username=? AND role='admin'", (hash_password(password), row['username']))
            print(f'Password updated for {row["username"]}. Sign in with the new password.')
        for role, name in [('admin', args.create_admin), ('interviewer', args.create_interviewer)]:
            if name is None:
                continue
            name = name.strip()
            if not name or db.execute('SELECT 1 FROM users WHERE LOWER(username)=LOWER(?)', (name,)).fetchone():
                raise SystemExit('Username is empty or already exists; no account overwritten.')
            password = getpass.getpass(f'Password for {name}: ')
            if not 12 <= len(password) <= 256 or password != getpass.getpass('Confirm password: '):
                raise SystemExit('Passwords must match and contain 12–256 characters.')
            with db:
                db.execute('INSERT INTO users(username,password,role) VALUES (?,?,?)', (name, hash_password(password), role))
            print(f'Created {role} account: {name}')
    finally:
        db.close()
    print('Local setup complete. Start: python -m uvicorn app.main:app --reload')


if __name__ == '__main__':
    main()
