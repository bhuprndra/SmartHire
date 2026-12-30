# SmartHire — Intelligent Recruitment & Assessment Platform

A full-stack recruitment application with separate candidate, administrator and interviewer portals. SmartHire supports PDF resumes, technical assessments, interview scheduling, transparent scoring, candidate-specific dashboards and configurable local AI services.

[![CI](https://github.com/bhuprndra/SmartHire/actions/workflows/ci.yml/badge.svg)](https://github.com/bhuprndra/SmartHire/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-FastAPI-3776AB)
![React](https://img.shields.io/badge/React-TypeScript-3178C6)
![Databases](https://img.shields.io/badge/Database-SQLite%20%7C%20PostgreSQL-336791)
![AI](https://img.shields.io/badge/Local%20AI-Ollama-555555)

## Features

| Portal | Capabilities |
|---|---|
| Candidate | Register, search jobs, upload PDF resumes, complete timed assessments, view personal score charts, discover recommended jobs and export scheduled interviews to a calendar. |
| Admin | Manage openings and assessments, review candidate-specific analytics and AI evidence, download CSV reports, schedule interviews, check notification delivery, review audit records and record final decisions. |
| Interviewer | Access assigned interviews, review authorized resumes and assessments, draft technical interview questions, join a configured Google Meet link, export calendar events and submit feedback. |

Eight sample vacancies cover AI, ML, full-stack, backend, frontend, analytics, QA and DevOps. They are fictional examples rather than verified real-company job openings. The seeding script is idempotent.

### Advanced features

- **Semantic resume matching:** optional Ollama embeddings compare the extracted resume to job skill requirements using cosine similarity. The advisory similarity is stored with screening details and displayed separately in the score chart.
- **LLM assessment review:** optional local language model provides a technical-correctness score and feedback against the reference answer and rubric. These are stored as advisory review evidence; the existing transparent score remains unchanged.
- **Interview question drafts:** role-specific LLM questions and evaluation criteria; rule-based templates when the local model is disabled or unavailable.
- **OCR:** pypdf text extraction first, then PyMuPDF rendering and Tesseract for pages with little text. PDF limits: 5 MB, 1–15 pages, no encrypted PDFs, 50,000 extracted characters.
- **Email notifications:** durable database outbox for candidate application status updates, including scheduled interview details; automatic SMTP STARTTLS delivery, three attempts and an admin delivery summary.
- **Calendar/meeting integration:** Google Calendar prefilled events and `.ics` files (30-minute default, UTC); existing validated Google Meet links. The user confirms calendar events; no OAuth calendar write or automatic Meet creation.
- **PostgreSQL:** optional database backend through psycopg; SQLite remains the default. Includes a non-destructive SQLite-to-empty-PostgreSQL copy utility.
- **Analytics reports:** authenticated CSV export for all candidates or a selected candidate. Spreadsheet formula injection protection.
- **Docker:** separate frontend and backend images, PostgreSQL persistence, health checks and same-origin Nginx proxy.
- **CI/CD and cloud:** GitHub Actions for backend tests, a PostgreSQL integration smoke test, frontend build and Docker builds; optional SSH deployment to a configured Linux VM, gated on passing CI. Caddy TLS reverse-proxy example.
- **Job recommendations:** skill coverage, missing skills and optional embedding-based re-ranking of a bounded shortlist. Candidates see only their own recommendations; previously applied/closed jobs are excluded.

## Architecture

```mermaid
flowchart LR
    C[Candidate] --> UI[React + TypeScript]
    A[Administrator] --> UI
    I[Interviewer] --> UI
    UI --> API[FastAPI REST API / JWT]
    API --> DB[(SQLite or PostgreSQL)]
    API --> OCR[pypdf + Tesseract OCR]
    API --> AI[Optional local Ollama models]
    API --> OUT[Notification outbox]
    OUT --> SMTP[Configured SMTP service]
    UI --> CAL[Google Calendar / ICS / Meet link]
```

## Quick start — Windows / local development

Install Python 3.11–3.12 (recommended), Node.js 22.12+ and Git. Python 3.12 is used by the Docker image and CI. Install Tesseract separately if you need scanned-PDF OCR on your machine. No external service is required for the baseline workflow.

Clone this repository:

```powershell
git clone https://github.com/bhuprndra/SmartHire.git
cd SmartHire
```

Terminal 1 — backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_local.py --demo
.\.venv\Scripts\python.exe seed_realistic_jobs.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

`--demo` is for a **fresh** local workspace only. It generates a unique JWT secret, fictional demo data and random credentials printed in your terminal. The usernames are `demo_admin`, `demo_candidate`, `demo_candidate2`, and `demo_interviewer`. For an existing database, run `setup_local.py` without `--demo`; do not delete existing records. To recover an existing admin use `python setup_local.py --reset-admin demo_admin` or substitute your username. To create accounts without demo data use `python setup_local.py --create-admin admin1 --create-interviewer interviewer1`.

Terminal 2 — frontend (from the project root):

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open http://localhost:5173. Backend: http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs. Health: http://127.0.0.1:8000/health.

On Linux/macOS use `.venv/bin/python` and `npm` instead of the Windows commands.

## Enable local AI (optional)

Install Ollama from https://ollama.com/ and download the models:

```powershell
ollama pull nomic-embed-text
ollama pull qwen2.5:3b
ollama serve
```

If the Ollama application is already running, do not start a second server. Add these variables to the **existing** `backend/.env`, preserving the generated JWT secret:

```dotenv
SMART_HIRE_AI=ollama
OLLAMA_URL=http://127.0.0.1:11434
OLLAMA_EMBED_MODEL=nomic-embed-text
OLLAMA_CHAT_MODEL=qwen2.5:3b
```

Restart FastAPI. Upload a new application to calculate semantic similarity, complete an assessment to store LLM feedback, or use the interviewer question generator. Existing stored scores are not automatically recalculated. Local inference can take several seconds and depends on installed models and hardware. When inference fails, the system retains its lexical baseline and clearly labels template output. Do not point the AI URL at an untrusted or public host; resume text and technical answers are passed to the configured model. AI results are not probabilities of selection, are not validated measures of suitability, and must not determine final hiring decisions. Review all AI output for factual errors, bias and prompt injection.

## OCR installation

- Windows: install Tesseract OCR and add the directory containing `tesseract.exe` to PATH. Verify `tesseract --version` in a new terminal.
- Ubuntu/Debian: `sudo apt-get install tesseract-ocr tesseract-ocr-eng`.
- macOS: `brew install tesseract`.

Docker installs Tesseract automatically. English OCR is the default. Scan quality affects accuracy; applicants should verify extracted information. Text PDFs remain supported without the OCR executable.

## Enable email notifications

Set the following in `backend/.env` (or the root `.env` for Docker):

```dotenv
SMTP_HOST=your-smtp-host
SMTP_PORT=587
SMTP_FROM=your-verified-sender@example.com
SMTP_USERNAME=your-smtp-username
SMTP_PASSWORD=your-smtp-password
```

Use your provider's verified sender and SMTP credentials. Restart FastAPI. A worker checks the durable queue every 30 seconds. When SMTP is not configured, eligible notifications remain pending; demo addresses ending in `.invalid` are skipped. Turning on SMTP may deliver previously queued messages; review the outbox before enabling it for an existing database. A process crash after sending but before commit can cause a duplicate delivery. Failed messages stop after three attempts. The admin Overview tab includes queue counts; no email is sent merely by downloading the project.

## PostgreSQL (optional)

Create an empty PostgreSQL database and user. Preserve the generated `JWT_SECRET_KEY` in `backend/.env` and set:

```dotenv
DATABASE_URL=postgresql://smarthire:your_url_encoded_password@localhost:5432/smarthire
```

With the virtual environment active, run `python setup_local.py --create-admin admin1` (fresh database only) and `python seed_realistic_jobs.py`. Start the API normally. Unset `DATABASE_URL` to use SQLite again; the two stores do not sync automatically.

To migrate an existing compatible SQLite database, stop the application, make and verify a backup, set the destination URL to an **empty** PostgreSQL database, and run from `backend`:

```powershell
python migrate_sqlite_to_postgres.py path/to/backup.db
```

The migration opens the source read-only, rejects nonempty targets, copies rows in dependency order in one transaction, and cancels old pending notifications to prevent accidental sends. It is intended for compatible SmartHire schemas only. Validate on a test database and confirm counts before switching production data. Do not use `--demo` or run with an old demo seed file when migrating real data.

## Docker Compose

Install Docker Desktop or Docker Engine with Compose. Copy the root `.env.example` to `.env` and fill `POSTGRES_PASSWORD` and `JWT_SECRET_KEY` with long unique URL-safe random values. Never commit that file. To generate a value:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Run twice for two different secrets. Then:

```bash
docker compose up -d --build --wait
docker compose exec backend python setup_local.py --create-admin admin1 --create-interviewer interviewer1
docker compose exec backend python seed_realistic_jobs.py
```

Use http://127.0.0.1:8080. Register candidates using the UI. The database persists in the `postgres_data` volume. Do not run `docker compose down -v` unless you intentionally want to delete that data. Docker binds the application to localhost by default. For Ollama running on the host, configure `SMART_HIRE_AI=ollama` and an appropriate `OLLAMA_URL` in root `.env`, with Ollama listening on an interface reachable by the container. Do not expose Ollama publicly. Docker's Nginx service forwards API requests to the backend over the internal network.

## Cloud deployment and CI/CD

`.github/workflows/ci.yml` runs on pushes to main and pull requests. It tests SQLite, exercises a separate PostgreSQL integration flow, builds the frontend, and builds both Docker images. The optional `.github/workflows/deploy.yml` is manually triggered and requires a successful CI run for the selected commit. It deploys using SSH to a prepared server; it does not provision cloud infrastructure.

1. Provision a Linux VM with Docker/Compose and a domain pointed at the VM.
2. Clone SmartHire into `~/SmartHire` for a dedicated deploy user; configure the root `.env`, PostgreSQL storage and backups. Run Compose and initialize private admin/interviewer accounts.
3. Install Caddy on the host and use `deploy/Caddyfile` with your actual domain for HTTPS. Keep internal database/backend ports private. Allow only necessary firewall ports (SSH and HTTPS).
4. Create a protected GitHub `production` environment. Configure `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, and verified `DEPLOY_KNOWN_HOSTS` secrets. Use a restricted deployment SSH key, and test SSH access manually.
5. After CI passes, run the deployment workflow. Verify HTTPS, login, health and application workflows. Keep an independent backup and rollback plan.

No live cloud URL, hosting account or deployment is included. This is a deployment-ready configuration example that still requires infrastructure and verification. Before real recruitment use, add monitoring, retention/consent controls, rate limits, stronger operational safeguards, and independent review of hiring fairness and scoring accuracy.

## Testing

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

Frontend type check and production build:

```powershell
cd frontend
npm ci
npm run build
```

Local verification at packaging: 38 backend tests passed and one PostgreSQL integration test skipped (no local PostgreSQL service). AI transport is mocked in tests; scanned-PDF OCR was tested with a generated sample. TypeScript checked successfully with existing type dependencies. A fresh npm installation, production bundling, browser end-to-end testing, live Ollama generation, SMTP delivery, PostgreSQL, Docker and remote cloud deployment were not verified in this environment. GitHub Actions is supplied for independent CI verification.

## Source layout

```text
SmartHire/
├── backend/
│   ├── app/                 # FastAPI routes, DB, OCR, AI, scoring and notifications
│   ├── tests/               # Baseline and advanced regression tests
│   ├── setup_local.py
│   ├── seed_realistic_jobs.py
│   ├── migrate_sqlite_to_postgres.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/                 # Portals, analytics, recommendation and calendar UI
│   ├── package.json
│   ├── package-lock.json
│   ├── nginx.conf
│   └── Dockerfile
├── .github/workflows/       # CI and optional gated cloud deployment
├── deploy/Caddyfile
├── compose.yaml
├── .env.example
├── .gitignore
└── README.md
```

## Security and project scope

JWT authentication, Argon2 password hashing, role and candidate ownership checks, parameterized database queries, upload validation and protected report access are retained. Never commit `.env`, local databases, uploaded resumes or demo seed credentials. Sample scores are transparent keyword/reference-based heuristics supplemented by optional local AI advice; human administrators retain final decisions. No personal attributes should be used for ranking or hiring.

**Author:** Bhupendra Rai · [GitHub](https://github.com/bhuprndra)
