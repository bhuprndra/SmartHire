"""Add fictional, realistic recruiting listings to an existing SmartHire database.
Run from backend: python seed_realistic_jobs.py
Existing jobs, applications, credentials and scores are never overwritten.
"""
import json
from contextlib import closing

# These are sample job postings, not vacancies advertised by a real employer.
# Compensation is illustrative, not a verified market quote.
def job(slug, title, location, years, education, required, preferred, team, kind, pay, overview, responsibilities, qualifications, questions):
    return dict(id='sample-'+slug, title=title, location=location, experience_years=years,
                education=education, must_have=required, nice_to_have=preferred,
                summary='\n'.join([overview, '', 'Job details', f'Employment: {kind}', f'Team: {team}',
                    f'Illustrative compensation: {pay}', '', 'Key responsibilities',
                    *['• '+s for s in responsibilities], '', 'Qualifications',
                    *['• '+s for s in qualifications], '', 'Hiring process',
                    '• Resume review and role-specific online assessment',
                    '• Technical interview and recruiter discussion', '', 'How to apply',
                    '• Submit a readable PDF resume highlighting relevant projects, experience and skills.',
                    '• Include portfolio or GitHub links in your project details if available.', '',
                    'Sample listing for SmartHire demonstration; not a live external vacancy.']), questions=questions)

JOBS = [
job('python-backend','Python Backend Developer','Bengaluru, India · Hybrid',1,'B.E./B.Tech, MCA, BSc CS or equivalent experience',
    ['Python','SQL','REST API','Git'],['FastAPI or Django','PostgreSQL','Docker','Pytest'],
    'Platform Engineering','Full-time','₹5–9 LPA',
    'Join a product engineering team building reliable APIs and internal services for a growing SaaS platform. You will own small features from design through deployment and work closely with frontend and QA engineers.',
    [
        'Develop and maintain REST endpoints with Python.',
        'Design relational schemas, write efficient queries and debug production issues.',
        'Write automated tests, participate in code reviews and document API contracts.'
    ],
    [
        '1+ year of development experience or equivalent substantial project work.',
        'Comfortable with HTTP, authentication, relational databases and version control.',
        'Ability to explain technical decisions and troubleshoot independently.'
    ],
    [
        ('How would you design a paginated REST endpoint for customer records?','Validate limit and offset or use a cursor; query an indexed stable sort key; return items and pagination metadata; enforce authorization.',['pagination','stable sort','authorization']),
        ('How do you prevent SQL injection when querying a database?','Use parameterized queries or safe ORM binding rather than concatenating user input. Validate inputs and limit database privileges.',['parameterized queries','ORM','user input']),
        ('How would you test an API endpoint that creates a customer?','Test valid creation, missing and invalid fields, duplicate records, authorization and database persistence using isolated test data.',['validation','authorization','test database'])
    ]),
job('applied-ai','Applied AI Engineer Intern','Bengaluru, India · Hybrid',0,'Currently pursuing or recently completed B.Tech, MCA, MSc CS or equivalent',
    ['Python','Machine Learning','REST API'],['PyTorch or TensorFlow','LLM','RAG','Vector Database','Git'],
    'Applied AI','Internship · 6 months','₹20,000–35,000/month',
    'Help build and evaluate AI-powered product features, including document search, question answering and structured information extraction. Work with engineers to turn prototypes into measurable, reliable features.',
    [
        'Implement Python pipelines for data preparation and model inference.',
        'Experiment with retrieval-augmented generation and evaluate answer quality.',
        'Integrate model APIs, record latency and failure cases, and document experiments.'
    ],
    [
        'Strong Python fundamentals and understanding of ML evaluation.',
        'At least one practical ML, NLP or GenAI project.',
        'Interest in responsible AI, reproducibility and debugging.'
    ],
    [
        ('Explain how retrieval-augmented generation answers a question from documents.','Chunk and embed documents, retrieve relevant passages using vector similarity, supply context to the language model and evaluate grounded answers.',['embeddings','retrieve','context']),
        ('How would you detect and reduce overfitting?','Compare training and validation performance; use regularization, early stopping, data augmentation or simpler models; test on held-out data.',['validation','regularization','early stopping']),
        ('How would you evaluate an AI document extraction feature?','Create labeled test examples, measure field precision and recall, review failure cases, check latency and test robustness on unseen documents.',['precision','recall','failure cases'])
    ]),
job('data-analyst','Data Analyst – Associate','Hyderabad, India · Hybrid',0,'Bachelor’s or master’s degree in CS, Statistics, Mathematics or related field',
    ['SQL','Excel','Data Analysis'],['Python','Pandas','Power BI or Tableau','Statistics'],
    'Business Analytics','Full-time · Entry level','₹4–7 LPA',
    'Support operational and product teams with accurate reporting, meaningful dashboards and ad hoc analysis. Translate business questions into measurable metrics and communicate findings clearly.',
    [
        'Extract and validate data from relational databases.',
        'Build weekly KPI dashboards and investigate unusual changes.',
        'Work with stakeholders to define metrics and document reporting logic.'
    ],
    [
        'Working knowledge of SQL joins, aggregations and spreadsheet formulas.',
        'Understanding of data cleaning and basic statistics.',
        'Ability to present findings in a clear, business-friendly way.'
    ],
    [
        ('How would you find the top five products by revenue in SQL?','Join order lines to product data, calculate quantity times price, group by product, order total revenue descending and limit to five.',['group by','order by','limit']),
        ('How would you handle missing values before analysis?','Profile missing values, determine why they are missing, choose justified imputation or exclusion and document impact on metrics.',['missing values','imputation','document']),
        ('What would you investigate if conversion rate fell suddenly?','Check tracking and denominator definitions, segment by device and channel, compare historical trends and examine recent product changes.',['tracking','segment','historical trends'])
    ]),
job('frontend','Frontend Developer – React','Pune, India · Hybrid',1,'B.Tech, MCA or equivalent practical experience',
    ['JavaScript','React','HTML','CSS'],['TypeScript','REST API','Accessibility','Git'],
    'Web Experience','Full-time','₹5–9 LPA',
    'Build accessible, responsive web experiences for customer-facing dashboards and self-service tools. Collaborate with design and backend teams to turn requirements into maintainable components.',
    [
        'Implement responsive React components and reusable UI patterns.',
        'Integrate REST APIs with loading, error and empty states.',
        'Improve accessibility, rendering performance and frontend test coverage.'
    ],
    [
        'Hands-on React experience with hooks and component composition.',
        'Strong knowledge of modern JavaScript, semantic HTML and CSS layouts.',
        'Ability to debug browser issues and work with design specifications.'
    ],
    [
        ('What is the difference between React props and state?','Props are inputs from a parent and should be treated as read-only; state is component-owned data updated to trigger rendering.',['props','read-only','state']),
        ('How do you handle a slow or failed API request in a React page?','Show loading state, handle errors, cancel obsolete requests where possible, offer retry and avoid stale response updates.',['loading','error','retry']),
        ('How would you make a form accessible?','Use semantic labels associated with fields, keyboard navigation, clear validation messages and visible focus indicators.',['labels','keyboard','focus'])
    ]),
job('full-stack','Full Stack Developer – Junior','Noida, India · On-site',0,'B.Tech, MCA, BCA or equivalent practical experience',
    ['JavaScript','React','SQL','REST API'],['Node.js or Python','Git','Docker','JWT'],
    'Product Engineering','Full-time · Entry level','₹4.5–8 LPA',
    'Work on end-to-end features for a business workflow application, from responsive screens to API endpoints and database integration. Receive guidance through design discussions and code reviews.',
    [
        'Build web features across frontend, API and database layers.',
        'Implement input validation, role-based access and error handling.',
        'Write tests, fix defects and collaborate on feature releases.'
    ],
    [
        'Practical experience building at least one full-stack application.',
        'Understanding of relational data modeling and HTTP request flow.',
        'Familiarity with Git and basic application security.'
    ],
    [
        ('Describe how a login request travels from browser to database and back.','The browser sends credentials over HTTPS, server validates input and checks a password hash, then returns a session or token; protected requests verify identity.',['HTTPS','password hash','token']),
        ('How would you model orders and order items in a relational database?','Use orders and order_items tables with a one-to-many foreign key relationship; store quantity and price and use transactions for writes.',['foreign key','one-to-many','transactions']),
        ('How do you enforce role-based authorization?','Authenticate the user, check server-side permissions for each protected endpoint, deny by default and verify access to individual records.',['server-side','permissions','deny'])
    ]),
job('ml-engineer','Machine Learning Engineer – Associate','Hyderabad, India · Hybrid',1,'B.Tech, MCA, MSc or equivalent in CS, AI or related field',
    ['Python','Machine Learning','Scikit-learn','Statistics'],['PyTorch','Docker','MLflow','SQL'],
    'Machine Learning Platform','Full-time','₹7–12 LPA',
    'Develop and maintain supervised learning models for business prediction tasks. Collaborate with data engineers and product owners on training datasets, evaluation and deployment monitoring.',
    [
        'Build reproducible training and preprocessing pipelines.',
        'Compare baseline models and evaluate performance on held-out datasets.',
        'Package inference services and monitor data drift and model quality.'
    ],
    [
        'Understanding of classification, regression and feature engineering.',
        'Experience with Python ML libraries and evaluation metrics.',
        'Ability to communicate model limitations and data quality concerns.'
    ],
    [
        ('How would you evaluate a classifier on an imbalanced dataset?','Use stratified splits, precision, recall, F1 and precision-recall curves; inspect confusion matrices and choose thresholds based on costs.',['precision','recall','stratified']),
        ('What is data leakage and how can you prevent it?','Leakage occurs when training uses information unavailable at prediction time. Split before fitting preprocessing, use pipelines and avoid target-derived features.',['prediction time','split','preprocessing']),
        ('What would you monitor after deploying a model?','Monitor feature drift, prediction distributions, latency, errors and performance on labeled outcomes; investigate changes before retraining.',['drift','latency','performance'])
    ]),
job('qa','QA Automation Engineer – Junior','Chennai, India · Hybrid',0,'B.Tech, MCA, BSc CS or related qualification',
    ['Software Testing','Python or JavaScript','Git'],['Playwright or Selenium','REST API','SQL','CI'],
    'Quality Engineering','Full-time · Entry level','₹4–7 LPA',
    'Help a cross-functional product team ship dependable releases by creating automated regression tests, investigating defects and improving testing workflows.',
    [
        'Translate acceptance criteria into functional and regression test cases.',
        'Automate critical browser and API workflows.',
        'Report reproducible defects and maintain reliable CI test suites.'
    ],
    [
        'Understanding of test design, defect reporting and software development lifecycle.',
        'Basic programming and familiarity with web applications.',
        'Attention to detail and clear written communication.'
    ],
    [
        ('How would you test a user registration form?','Cover valid inputs, required fields, invalid formats, duplicate accounts, password rules, authorization boundaries and error messages.',['required fields','duplicate','validation']),
        ('What makes an automated browser test flaky?','Timing assumptions, unstable selectors, shared test state and network dependencies cause intermittent failures; use explicit waits and isolated fixtures.',['timing','selectors','isolated']),
        ('What is the difference between smoke and regression testing?','Smoke testing checks critical functionality quickly; regression testing checks existing behavior after changes using a broader set of tests.',['critical functionality','existing behavior','changes'])
    ]),
job('devops','Cloud & DevOps Intern','Remote within India',0,'Currently pursuing or recently completed B.Tech, MCA or related degree',
    ['Linux','Git','Docker'],['AWS or Azure','Python or Bash','CI/CD','Networking'],
    'Infrastructure Engineering','Internship · 6 months','₹15,000–25,000/month',
    'Assist the infrastructure team with development environments, CI pipelines and basic cloud operations. Learn how applications are packaged, deployed and monitored safely.',
    [
        'Maintain container-based development environments and CI workflows.',
        'Write small scripts to automate repetitive operational tasks.',
        'Help investigate deployment failures and document runbooks.'
    ],
    [
        'Comfortable with Linux command line, Git and networking basics.',
        'Familiarity with Docker images, containers and environment variables.',
        'Willingness to learn secure cloud configuration and monitoring.'
    ],
    [
        ('What is the difference between a Docker image and a container?','An image is an immutable packaged template; a container is a running or stopped instance with its own writable layer and process isolation.',['image','instance','isolation']),
        ('What checks would you put in a CI pipeline?','Install pinned dependencies, run linting and automated tests, build artifacts, scan dependencies and publish only after successful checks.',['automated tests','build','dependencies']),
        ('How should application secrets be managed?','Store secrets outside source control in a secrets manager or protected environment variables; restrict access and rotate them when needed.',['source control','secrets manager','rotate'])
    ]),
]


def add_jobs(db):
    added = []
    # Single transaction: either the job and all its questions are saved or none are.
    with db:
        for j in JOBS:
            cursor = db.execute('''INSERT INTO job_descriptions
                (id,title,location,experience_years,education,must_have,nice_to_have,resume_weight,qa_weight,pass_threshold,confidence_cutoff,summary,is_active)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,1) ON CONFLICT(id) DO NOTHING''',
                (j['id'],j['title'],j['location'],j['experience_years'],j['education'],json.dumps(j['must_have']),json.dumps(j['nice_to_have']),.6,.4,70,.6,j['summary']))
            if not cursor.rowcount:
                continue
            for n,(question,answer,criteria) in enumerate(j['questions'],1):
                db.execute('INSERT INTO questions (id,jd_id,question_number,question_text,reference_answer,rubric) VALUES (?,?,?,?,?,?)',
                           (f"{j['id']}-q{n}",j['id'],n,question,answer,json.dumps({'score_5':criteria})))
            added.append(j['title'])
    return added


if __name__ == '__main__':
    from setup_local import configure_environment
    configure_environment()
    from app.database import create_tables, create_connection
    create_tables()
    with closing(create_connection()) as db:
        added = add_jobs(db)
    print(f'Added {len(added)} sample jobs. Existing records were not overwritten.')
    for title in added:
        print('  - '+title)
    print('Refresh the candidate or admin portal to view open listings.')
