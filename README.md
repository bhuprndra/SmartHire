# SmartHire – Intelligent Recruitment & Assessment Platform

SmartHire is a full-stack recruitment management platform designed to simplify and automate the hiring process. It integrates resume screening, job applications, technical assessments, interview management, candidate evaluation, and performance analytics into a single platform.

The system provides three dedicated portals for Candidates, Administrators, and Interviewers, ensuring a structured, transparent, and efficient recruitment process.

## Tech Stack

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)
![JWT](https://img.shields.io/badge/JWT-000000?style=for-the-badge&logo=jsonwebtokens&logoColor=white)

## Problem Statement

Traditional recruitment processes often involve manual resume screening, repetitive candidate evaluation, disconnected assessment platforms, and inefficient interview management.

These challenges increase recruitment time and make it difficult for organizations to evaluate candidates consistently.

SmartHire addresses these problems by providing a centralized recruitment platform with automated screening, structured assessments, graphical analytics, and role-based recruitment management.

## Key Features

- Automated resume screening and skill matching
- PDF resume text extraction
- Role-based authentication and authorization
- Realistic job listings and detailed job descriptions
- Job search and filtering
- Online technical assessments
- Automated answer evaluation
- Candidate-specific performance analytics
- Recruitment pipeline visualization
- Interview scheduling and management
- Candidate application tracking
- Final hiring decision management
- Recruitment audit logs
- Responsive and user-friendly interface

## User Portals

### 1. Candidate Portal

The candidate portal allows job seekers to explore opportunities, submit applications, complete assessments, and monitor their recruitment progress.

Features:

- Candidate registration and secure login
- Browse available job opportunities
- Search and filter jobs
- View job descriptions and eligibility requirements
- Upload resumes in PDF format
- Submit education, experience, and project details
- Participate in timed technical assessments
- Resume incomplete assessments
- Track application status
- View scheduled interviews
- Monitor individual performance through graphs
- Compare performance across multiple job applications

### 2. Admin Portal

The admin portal provides centralized control over recruitment activities and candidate evaluation.

Features:

- Create and manage job postings
- Define job requirements and required skills
- Configure technical assessment questions
- Manage candidate applications
- Review resume screening results
- Analyze technical assessment performance
- Search candidates by name or email
- View individual candidate performance graphs
- Monitor the recruitment pipeline
- Schedule interviews and assign interviewers
- Review interviewer feedback
- Manage final hiring decisions
- Access recruitment audit records

### 3. Interviewer Portal

The interviewer portal helps technical interviewers evaluate assigned candidates efficiently.

Features:

- Secure interviewer login
- View assigned interviews
- Access candidate information
- Review resumes and assessment results
- Join scheduled interviews through meeting links
- Submit interview scores
- Provide feedback and recommendations

## System Architecture

```text
                     +---------------------+
                     |  SmartHire Platform |
                     +---------------------+
                       /        |        \
                      v         v         v
      +----------------+ +--------------+ +--------------------+
      | Candidate      | | Admin        | | Interviewer        |
      | Portal         | | Portal       | | Portal             |
      +----------------+ +--------------+ +--------------------+
                       \        |        /
                        v       v       v
                 +------------------------------+
                 | React & TypeScript Frontend  |
                 +------------------------------+
                                |
                                v
                 +------------------------------+
                 |       FastAPI REST API       |
                 +------------------------------+
                                |
                                v
                 +------------------------------+
                 | Auth & Authorization         |
                 +------------------------------+
                                |
                                v
                 +------------------------------+
                 | Recruitment Management       |
                 | Services                     |
                 +------------------------------+
                 /        |           |          \
                v         v           v           v
      +-----------+ +-----------+ +-----------+ +-----------+
      | Resume    | | Assessment| | Interview | | Candidate |
      | Screening | | Evaluation| | Mgmt      | | Analytics |
      +-----------+ +-----------+ +-----------+ +-----------+
                 \        |           |          /
                  v       v           v         v
                 +------------------------------+
                 |       SQLite Database        |
                 +------------------------------+
```

## Recruitment Workflow

```text
  +------------------------+
  | Candidate Registration |
  +------------------------+
              |
              v
  +------------------------+
  |      Browse Jobs       |
  +------------------------+
              |
              v
  +------------------------+
  |   Submit Application   |
  |    & Upload Resume     |
  +------------------------+
              |
              v
  +------------------------+
  |    Resume Screening    |
  +------------------------+
              |
              v
  +------------------------+     No     +------------------------+
  |  Screening Qualified?  | ---------> |     Manual Review      |
  +------------------------+            +------------------------+
              | Yes                       | Approved     | Rejected
              |<--------------------------+              |
              v                                          v
  +------------------------+                   +------------------------+
  |  Technical Assessment  |                   |  Application Rejected  |
  +------------------------+                   +------------------------+
              |                                          ^
              v                                          |
  +------------------------+                             |
  |  Automated Evaluation  |                             |
  |     & Admin Review     |                             |
  +------------------------+                             |
              |                                          |
              v                                          |
  +------------------------+     No                      |
  |      Shortlisted?      | ----------------------------+
  +------------------------+                             |
              | Yes                                      |
              v                                          |
  +------------------------+                             |
  |  Technical Interview   |                             |
  | & Interviewer Feedback |                             |
  +------------------------+                             |
              |                                          |
              v                                          |
  +------------------------+     Rejected                |
  | Final Hiring Decision  | ----------------------------+
  +------------------------+
              | Selected
              v
  +------------------------+
  |        Selected        |
  +------------------------+
```

## Resume Screening and Evaluation

SmartHire uses automated text processing and explainable scoring techniques to evaluate candidate resumes and technical assessment responses.

### Resume Screening

The resume screening module extracts text from uploaded PDF resumes and compares candidate skills and experience with job requirements.

| Evaluation Parameter | Weight |
|----------------------|--------|
| Required Skill Matching | 70% |
| Preferred Skill Matching | 15% |
| Relevant Experience | 15% |

### Technical Assessment Evaluation

Candidate answers are evaluated against reference answers and predefined evaluation keywords.

| Evaluation Technique | Weight |
|----------------------|--------|
| Cosine Similarity | 65% |
| Rubric Keyword Coverage | 35% |

### Combined Candidate Score

The sample jobs calculate the combined candidate score using the following weights:

```text
Combined Score = (Resume Score × 0.60)
               + (Assessment Score × 0.40)
```

Scoring weights can be configured according to job requirements.

The current implementation uses lexical similarity and keyword-based evaluation rather than a trained machine learning model. Final hiring decisions remain under human control.

## Dashboard and Analytics

SmartHire provides graphical dashboards based on actual candidate applications and assessment records.

### Candidate Analytics

- Resume screening score
- Technical assessment score
- Combined candidate score
- Interview performance
- Assessment completion progress
- Application status distribution
- Performance comparison across applications

### Admin Analytics

- Recruitment pipeline distribution
- Individual candidate performance
- Candidate application comparison
- Resume and assessment score breakdown
- Question-level assessment performance
- Interview score analysis

## Available Job Roles

The platform includes realistic demonstration job opportunities with detailed responsibilities, eligibility criteria, technical skills, and role-specific assessments.

| Job Role | Location | Employment Type |
|----------|----------|-----------------|
| Applied AI Engineer Intern | Bengaluru | Internship |
| Python Backend Developer | Bengaluru | Full-time |
| Data Analyst – Associate | Hyderabad | Full-time |
| Frontend Developer – React | Pune | Full-time |
| Full Stack Developer – Junior | Noida | Full-time |
| Machine Learning Engineer | Hyderabad | Full-time |
| QA Automation Engineer | Chennai | Full-time |
| Cloud & DevOps Intern | Remote | Internship |

These job listings are demonstration vacancies and are not associated with verified live recruitment opportunities.

## Technology Stack

| Component | Technology |
|-----------|------------|
| Frontend | React, TypeScript, HTML, CSS |
| Backend | Python, FastAPI |
| Database | SQLite |
| Authentication | JWT |
| Password Security | Argon2 |
| API Architecture | REST API |
| Resume Processing | pypdf |
| Answer Evaluation | Cosine Similarity, Keyword Matching |
| Data Visualization | React Charts, CSS |
| API Documentation | Swagger UI |
| Testing | Pytest, HTTPX |
| Version Control | Git and GitHub |

## Project Structure

```text
SmartHire/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── auth_dependencies.py
│   │   ├── auth_routes.py
│   │   ├── candidate_routes.py
│   │   ├── admin_routes.py
│   │   ├── job_routes.py
│   │   ├── resume_pdf.py
│   │   ├── scoring.py
│   │   └── status_service.py
│   │
│   ├── tests/
│   │   └── test_backend.py
│   │
│   ├── setup_local.py
│   ├── seed_realistic_jobs.py
│   ├── requirements.txt
│   └── requirements-dev.txt
│
├── frontend/
│   ├── src/
│   │   ├── Admin.tsx
│   │   ├── Candidate.tsx
│   │   ├── Interviewer.tsx
│   │   ├── Analytics.tsx
│   │   ├── Auth.tsx
│   │   ├── App.tsx
│   │   ├── App.css
│   │   ├── JobListings.tsx
│   │   ├── JobListings.css
│   │   ├── MeetPanel.tsx
│   │   ├── api.ts
│   │   ├── types.ts
│   │   ├── ui.tsx
│   │   └── main.tsx
│   │
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.ts
│
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.11 or above
- Node.js 22.12+ or compatible Node.js 20.19+
- npm
- Git
- VS Code or any preferred code editor

### Step 1: Clone the Repository

```bash
git clone https://github.com/bhuprndra/SmartHire.git
cd SmartHire
```

### Step 2: Backend Setup

```bash
cd backend
```

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

Initialize the database and generate demo accounts:

```bash
python setup_local.py --demo
```

Add realistic job listings and technical assessment questions:

```bash
python seed_realistic_jobs.py
```

Start the backend server:

```bash
python -m uvicorn app.main:app --reload
```

The backend will run at:

```text
http://127.0.0.1:8000
```

### Step 3: Frontend Setup

Open a new terminal from the main project directory.

```bash
cd frontend
npm ci
npm run dev
```

The frontend will normally run at:

```text
http://localhost:5173
```

Windows PowerShell users can use `npm.cmd` if npm script execution is restricted.

## API Documentation

FastAPI provides interactive API documentation for testing and exploring backend endpoints.

| Service | URL |
|---------|-----|
| Backend API | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Health Check | http://127.0.0.1:8000/health |
| Frontend | http://localhost:5173 |

## Demo Accounts

| Username | Role |
|----------|------|
| demo_admin | Administrator |
| demo_candidate | Candidate |
| demo_candidate2 | Candidate |
| demo_interviewer | Interviewer |

Passwords are securely generated and displayed in the terminal during initial setup.

To reset an existing administrator password:

```bash
python setup_local.py --reset-admin demo_admin
```

To create a new administrator:

```bash
python setup_local.py --create-admin admin1
```

Run these commands from the backend directory.

## Testing

Install development dependencies:

```bash
cd backend
python -m pip install -r requirements-dev.txt
```

Execute backend tests:

```bash
python -m pytest -v
```

### Test Results

| Testing Component | Status |
|-------------------|--------|
| Backend Regression Tests | 30/30 Passed |
| Authentication | Passed |
| Role-Based Authorization | Passed |
| Candidate Data Isolation | Passed |
| Database Initialization | Passed |
| Assessment Resumption | Passed |
| Admin API Endpoints | Passed |
| TypeScript Compilation | Passed |
| Browser End-to-End Testing | Pending Verification |
| Production Frontend Build | Pending Verification |

## Security Features

- JWT-based authentication
- Secure password hashing using Argon2
- Role-based access control
- Candidate-specific data authorization
- Backend input validation
- Environment-based secret management
- Protected API endpoints
- Recruitment audit logging

Sensitive credentials, uploaded resumes, environment files, and local database files should not be committed to version control.

## Future Enhancements

- Semantic resume matching using NLP and embeddings
- LLM-based technical assessment evaluation
- AI-powered interview question generation
- OCR support for scanned resumes
- Automated email notifications
- Calendar and meeting integration
- PostgreSQL database integration
- Downloadable recruitment analytics reports
- Docker-based deployment
- Automated CI/CD pipeline
- Cloud deployment
- Advanced recruitment recommendations

## Limitations

- Resume screening currently relies on keyword-based matching.
- Technical assessment evaluation uses lexical similarity and rubric coverage.
- Scanned PDF resumes require OCR, which is not currently implemented.
- Interview meeting links are managed manually.
- Automated scores require human review before final hiring decisions.
- Additional security testing is required before production deployment.

## Contributing

Contributions, suggestions, and improvements are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Commit your changes.
4. Push the branch.
5. Open a pull request.

## Author

**Bhupendra Rai**

- GitHub: [bhuprndra](https://github.com/bhuprndra)
- Project Repository: [SmartHire](https://github.com/bhuprndra/SmartHire)

---

If you find this project useful, consider giving the repository a star.

**SmartHire — Simplifying Recruitment Through Technology.**
