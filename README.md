# SmartHire — Recruitment & Assessment Management

SmartHire is a React/TypeScript and FastAPI application for managing recruitment from job posting through resume screening, technical assessments, interviews and final human decisions. It uses SQLite and role-protected JWT authentication.

## What changed

- Consolidated the supplied project into one integrated frontend and one backend. Removed the duplicate `FND` frontend, bundled dependencies, build outputs, cache files, legacy scripts, Git history, database backups and local secrets.
- Redesigned the interface with responsive navigation, a navy/blue visual system, clearer tables, readable forms and accessible, labeled charts. No external charting service or dependency is required.
- Candidate analytics: charts of the signed-in candidate's own application stages, scores by application, selected application progress, and recorded resume, assessment, combined and interview scores. Missing scores are explicitly shown as “Not scored.”
- Admin analytics: application pipeline chart, candidate search and selector, per-candidate application comparisons, per-application scores and question-level assessment results.
- Fixed missing PDF/multipart installation dependencies, login via a seeded candidate's email, assessment resume with exact answered question IDs, persistence of application form details, expired assessment availability, and administrator interview list names. Candidate-owned endpoints remain protected on the server.
- Preserved PDF resume upload/download, job management, timed assessments, review workflow, Google Meet links, interviewer feedback and final decisions.

## Requirements

- Python 3.11+ (Python 3.13 used for verification)
- Node.js 22.12+ (or Node.js 20.19+) and npm, as required by the retained Vite version
- Windows PowerShell or a standard Linux/macOS terminal

## Run the project (Windows PowerShell)

Extract the ZIP. Open the `SmartHire` directory in VS Code. Use two terminals.

### Terminal 1 — backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_local.py --demo
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The first `--demo` setup generates a unique JWT secret, a local SQLite database, two fictional candidates, two jobs, two questions per job, an admin account and an interviewer account. It calculates resume scores using the actual screening logic, not invented chart numbers. The script prints the four generated demo usernames and passwords. You can also find them in `backend/data/Input_Data.json` (private local data; do not publish). Use those credentials to log in. Do not rerun `--demo` after the initial setup; existing files are deliberately protected.

For later runs, start Uvicorn directly. For a clean workspace without demo accounts, run `setup_local.py --create-admin your_admin_name --create-interviewer your_interviewer_name` instead of `--demo`; the script prompts for private passwords. Candidates can register through the login screen.

Backend API: http://127.0.0.1:8000

Interactive API docs: http://127.0.0.1:8000/docs

### Terminal 2 — frontend

```powershell
cd frontend
npm.cmd ci
npm.cmd run build
npm.cmd run dev
```

Open the URL shown by Vite (normally http://localhost:5173). If your backend runs on a different port, copy `frontend/.env.example` to `frontend/.env` and change `VITE_API_BASE_URL` before starting Vite. Never put secrets in frontend environment variables.

On Linux/macOS, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python` and `npm.cmd` with `npm`.

## Demo walkthrough

1. Log in as `demo_candidate`. Review the personal analytics and the scored Python Developer application. The score for the other candidate is not shown.
2. Open **My applications → View → Start / resume assessment**. Answer the questions; you can leave and resume without losing already-submitted answers. The timer continues while away.
3. Open **Open jobs** to apply to a second position with a text-based PDF (1–15 pages, at most 5 MB). Application details are saved for reviewers; screening uses the extracted PDF and experience.
4. Sign out and log in as `demo_admin`. Open **Overview** or **Candidates**, select a candidate, and review that person's chart. Open **Review application** for score breakdown, answer-level scores and supporting evidence. Review and approve an eligible application for interview.
5. Schedule an interview using the assigned interviewer and a real Google Meet link that you create. Log in as `demo_interviewer` to see only assigned interviews and submit feedback.
6. Return as admin to record a final decision. The candidate's application and scores update on refresh.

## Project structure

```
SmartHire/
  README.md
  .gitignore
  backend/
    setup_local.py
    requirements.txt
    requirements-dev.txt
    app/                 FastAPI routes, DB, auth, scoring and PDF support
    tests/               API regression tests
  frontend/
    package.json
    package-lock.json
    index.html
    vite.config.ts
    tsconfig*.json
    .env.example
    .oxlintrc.json
    src/                 React portals, analytics, shared API client and CSS
```

`backend/.env`, `backend/smarthire.db`, `backend/data/Input_Data.json`, virtual environments and `frontend/node_modules` are generated locally and intentionally excluded from the archive.

## Existing data migration

The uploaded database and seed files were not redistributed, to avoid embedding passwords, local secrets or applicant information. The original ZIP is unchanged. If you need your previous data, back up your original database and copy the **compatible** `backend/smarthire.db` into the new backend before starting. Run `setup_local.py` without `--demo` to create a new secret and initialize/migrate the schema. Do not copy old `.env` secrets or pre-upgrade DB backups indiscriminately. Existing valid Argon2 password hashes are preserved; the changed secret invalidates previous JWT sessions. The schema guard rejects incompatible legacy databases. Test migration on a copy before using valuable records.

## Verification

- Backend: **30 tests passed**. Includes registration, role-based authorization, candidate ownership, PDF upload and access control, assessment timing/resumption, job management, candidate-specific score data, saved application details and interview/final-decision workflows.
- TypeScript: `tsc -b` passed using the supplied project's TypeScript and React dependencies in a temporary test directory; those dependencies are not packaged.
- Fresh demo setup: executed successfully against an empty workspace with newly generated credentials.
- Production Vite build and end-to-end browser smoke test are **not verified** here. The supplied frontend dependencies contain Windows-native bindings; a fresh npm install failed in the verification environment, and browser navigation was blocked by the environment. Run `npm ci`, `npm run build`, and the walkthrough above on your machine. Review `npm audit` before deployment; the original lockfile is retained, not security-audited in this run.

To rerun the backend tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

## Important limitations

The existing scoring mechanism is a transparent lexical baseline (keyword coverage and reference-answer similarity), not a validated AI hiring model or an LLM. Automated scores and browser activity indicators should be reviewed by a human; they are not reliable proof of ability or misconduct. The project is for local development/demo use. Production deployment needs HTTPS, rate limiting, hardened session handling, secure secret storage, restricted/removed debug routes, access/privacy review and validated hiring criteria. Google Meet links are manually entered, not generated automatically. Scanned PDFs require separate OCR support, which is not included.

## Admin portal troubleshooting

The fresh demo username is `demo_admin`, not the original `admin1`. Use the generated password printed by setup or stored in your local `backend/data/Input_Data.json`. To recover an existing admin account, stop Uvicorn and run `python setup_local.py --reset-admin demo_admin` from `backend` (or substitute your actual admin username). Choose a password of at least 12 characters and confirm it. If the account does not exist, use `python setup_local.py --create-admin admin1` instead. Neither command deletes applications or the database. Use the virtual environment's Python if applicable. Restart the backend and frontend, sign out of any previous session and sign in with the new credentials. If still blocked, check `/health` on port 8000, the frontend error banner, and the browser console. The admin dashboard now loads sections independently and names failed API requests; invalid saved application JSON no longer crashes the application review. Browser storage failures no longer prevent login in memory. The admin login regression test exercises all seven admin endpoints using a genuine login token. Live browser verification remains blocked by the environment.
