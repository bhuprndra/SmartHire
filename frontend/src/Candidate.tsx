import { Recommendations, CalendarTools } from './Advanced';
import { JobListings, JobDetails } from './JobListings';
import { useEffect, useState, useRef } from 'react';
import { CandidateAnalytics, ScoreChart } from './Analytics';
import { MeetJoin } from './MeetPanel';
import { request, enc, ApiError } from './api';
import type { Session } from './api';
import type { Application, Dashboard, Job, Assessment } from './types';
import { Panel, Field, Status, Messages, useAction, formData, str, score } from './ui';
export default function Candidate({ session, logout }: {
    session: Session;
    logout: () => void;
}) {
    const base = '/api/candidate/' + enc(session.username), token = session.access_token;
    const [jobs, setJobs] = useState<Job[]>([]),
        [apps, setApps] = useState<Application[]>([]),
        [dash, setDash] = useState<Dashboard | null>(null),
        [selected, setSelected] = useState(''),
        [tab, setTab] = useState('Overview'),
        [jobId, setJobId] = useState(''),
        [assessment, setAssessment] = useState<Assessment | null>(null);
    const a = useAction(logout);
    async function refresh(id = selected) {
        const [j, ap, d] = await Promise.all([request<Job[]>('/api/jobs'), request<Application[]>(base + '/applications', token), request<Dashboard>(base + '/dashboard' + (id ? '?application_id=' + enc(id) : ''), token)]);
        setJobs(j);
        setApps(ap);
        setDash(d);
        setSelected(d.application?.id || '');
    }
    useEffect(() => {
        void a.run(() => refresh(''));
    }, []);
    const application = dash?.application;
    const job = jobs.find(j => j.id === jobId);
    return <>
        <nav className="tabs">
            {['Overview', 'Open jobs', 'My applications'].map(t => <button
                key={t}
                className={(tab === t || (tab === 'Apply' && t === 'Open jobs') || (tab === 'Application details' && t === 'My applications')) ? 'active' : ''}
                disabled={a.busy || !!assessment}
                onClick={() => {
                    setTab(t);
                    setJobId('');
                }}
            >
                {t}
            </button>)}
            <button disabled={a.busy || !!assessment} onClick={() => void a.run(() => refresh())}>Refresh</button>
        </nav>
        <div className="portal-content">
            <Messages {...a} />
            {assessment
                ? <AssessmentView
                    session={session}
                    assessment={assessment}
                    logout={logout}
                    onExit={() => {
                        setAssessment(null);
                        void a.run(() => refresh());
                    }}
                />
                : (tab === 'Open jobs' || tab === 'Apply')
                    ? <>
                        {!job && <>
                            <h1>Open positions</h1>
                            <p className="muted">Select a role and submit your relevant experience.</p>
                            <Recommendations session={session} onSelect={id => {
                                setJobId(id);
                                setTab('Apply');
                            }} />
                            <JobListings
                                jobs={jobs}
                                appliedIds={apps.flatMap(x => x.job_id ? [x.job_id] : [])}
                                busy={a.busy}
                                onSelect={id => {
                                    setJobId(id);
                                    setTab('Apply');
                                }}
                            />
                        </>}
                        {job && <Panel title={job.title}>
                            <button className="secondary" onClick={() => {
                                setJobId('');
                                setTab('Open jobs');
                            }}>← Back to jobs</button>
                            <JobDetails job={job} />
                            {apps.some(x => x.job_id === job.id)
                                ? <p className="message success">You have already applied for this position. View your status in My applications.</p>
                                : <form onSubmit={e => {
                                    const f = formData(e);
                                    void a.run(async () => {
                                        const pdf = f.get('resume_pdf');
                                        if (!(pdf instanceof File) || !pdf.size)
                                            throw new Error('Choose a PDF resume');
                                        if (pdf.size > 5 * 1024 * 1024)
                                            throw new Error('PDF must be at most 5 MB');
                                        const upload = new FormData();
                                        upload.append('resume', pdf);
                                        upload.append('application', JSON.stringify({ job_id: job.id, technical_skills: str(f, 'skills'), experience_years: Number(f.get('experience')), education: str(f, 'education'), projects: str(f, 'projects'), certifications: str(f, 'certifications'), relevant_experience: str(f, 'relevant') }));
                                        const r = await request<{
                                            application: {
                                                id: string;
                                            };
                                        }>(base + '/applications/pdf', token, 'POST', upload);
                                        setJobId('');
                                        setTab('Application details');
                                        await refresh(r.application.id);
                                        a.setNotice('Application submitted. Screening results are available below.');
                                    });
                                }}>
                                    <div className="form-grid">
                                        <Field label="Technical skills">
                                            <input name="skills" placeholder="Python, SQL, React" />
                                        </Field>
                                        <Field label="Experience (years)">
                                            <input
                                                name="experience"
                                                type="number"
                                                min="0"
                                                max="80"
                                                step="0.1"
                                                defaultValue={dash?.candidate.experience_years || 0}
                                                required
                                            />
                                        </Field>
                                        <Field label="Education">
                                            <input name="education" defaultValue={dash?.candidate.education || ''} />
                                        </Field>
                                        <Field label="Certifications">
                                            <input name="certifications" />
                                        </Field>
                                    </div>
                                    <Field label="Relevant experience">
                                        <textarea name="relevant" />
                                    </Field>
                                    <Field label="Projects">
                                        <textarea name="projects" />
                                    </Field>
                                    <Field label="Upload resume (PDF, maximum 5 MB)">
                                        <input
                                            name="resume_pdf"
                                            type="file"
                                            accept="application/pdf,.pdf"
                                            required
                                        />
                                    </Field>
                                    <p className="muted">Upload a PDF with 1–15 pages. Text-based PDFs are fastest; scanned pages use OCR when Tesseract is installed. Additional form details are saved for reviewers.</p>
                                    <button className="primary" disabled={a.busy}>Submit application</button>
                                    <button
                                        type="button"
                                        className="secondary"
                                        onClick={() => {
                                            setJobId('');
                                            setTab('Open jobs');
                                        }}
                                    >Cancel</button>
                                </form>}
                        </Panel>}
                    </>
                    : <>
                        <h1>
                            {tab === 'Overview' ? `Welcome, ${dash?.candidate.name || session.username}` : tab === 'Application details' ? 'Application details' : 'My applications'}
                        </h1>
                        {tab === 'Application details'
                            ? <button onClick={() => setTab('My applications')}>← Back to applications</button>
                            : <>
                                {tab === 'Overview'
                                    ? <>
                                        <div className="metrics">
                                            <div>
                                                <span>Applications</span>
                                                <strong>
                                                    {apps.length}
                                                </strong>
                                            </div>
                                            <div>
                                                <span>Resume score</span>
                                                <strong>
                                                    {score(application?.resume_score)}
                                                </strong>
                                            </div>
                                            <div>
                                                <span>Assessment score</span>
                                                <strong>
                                                    {score(application?.qa_score)}
                                                </strong>
                                            </div>
                                            <div>
                                                <span>Combined score</span>
                                                <strong>
                                                    {score(application?.combined_score)}
                                                </strong>
                                            </div>
                                        </div>
                                        <CandidateAnalytics
                                            applications={apps}
                                            dashboard={dash}
                                            busy={a.busy}
                                            onSelect={id => void a.run(() => refresh(id))}
                                        />
                                        <Panel title="Your recruitment journey">
                                            <p>Browse open positions, submit your PDF resume, and track assessments and interviews.</p>
                                            <div className="actions">
                                                <button className="primary" onClick={() => setTab('Open jobs')}>Browse open jobs</button>
                                                <button onClick={() => setTab('My applications')}>View my applications</button>
                                            </div>
                                        </Panel>
                                    </>
                                    : <Panel title="Application history">
                                        <div className="table-wrap">
                                            <table>
                                                <thead>
                                                    <tr>
                                                        <th>Position</th>
                                                        <th>Status</th>
                                                        <th>Resume</th>
                                                        <th>Assessment</th>
                                                        <th></th>
                                                    </tr>
                                                </thead>
                                                <tbody>
                                                    {apps.map(x => <tr key={x.id} className={selected === x.id ? 'selected' : ''}>
                                                        <td>
                                                            {x.title || x.job_title}
                                                        </td>
                                                        <td>
                                                            <Status value={x.status} />
                                                        </td>
                                                        <td>
                                                            {score(x.resume_score)}
                                                        </td>
                                                        <td>
                                                            {score(x.qa_score)}
                                                        </td>
                                                        <td>
                                                            <button
                                                                disabled={a.busy}
                                                                onClick={() => void a.run(async () => {
                                                                    await refresh(x.id);
                                                                    setTab('Application details');
                                                                })}
                                                            >View</button>
                                                        </td>
                                                    </tr>)}
                                                </tbody>
                                            </table>
                                        </div>
                                        {!apps.length && <p className="empty">No applications yet. Browse open jobs to get started.</p>}
                                    </Panel>}
                            </>}
                        {tab === 'Application details' && application && <>
                            <ScoreChart application={application} interviewScore={dash?.interview?.score} />
                            <Panel title={application.job_title || 'Application details'}>
                                <Status value={application.status} />
                                <p className="muted">Screening scores are automated lexical estimates, not final hiring decisions.</p>
                                {dash?.assessment && <>
                                    <h3>Technical assessment</h3>
                                    <p>{dash.assessment.current_question} of {dash.assessment.total_questions} answers recorded · {dash.assessment.status.replaceAll('_', ' ')}</p>
                                    {dash.assessment.status === 'ASSESSMENT_IN_PROGRESS' && !dash.assessment.available && <p className="message error">The deadline has passed. An administrator must close the assessment.</p>}
                                    {dash.assessment.available && <button
                                        className="primary"
                                        disabled={a.busy}
                                        onClick={() => void a.run(async () => {
                                            setAssessment(await request<Assessment>(base + '/assessment/start?application_id=' + enc(application.id), token, 'POST'));
                                        })}
                                    >Start / resume assessment</button>}
                                </>}
                                {dash?.interview && <>
                                    <h3>Interview</h3>
                                    <p>{dash.interview.date} {dash.interview.time} UTC · {dash.interview.interviewer_name} · {dash.interview.status}</p>
                                    {dash.interview.status === 'SCHEDULED' && <>
                                        <MeetJoin url={dash.interview.meet_url} label="Join live interview" />
                                        {dash.interview.id && <CalendarTools session={session} id={dash.interview.id} />}
                                    </>}
                                </>}
                                {dash?.result && <>
                                    <h3>Result</h3>
                                    <p>Combined score: {score(dash.result.score)} · {dash.result.decision || 'Awaiting human review'}</p>
                                </>}
                            </Panel>
                        </>}
                    </>}
        </div>
    </>;
}
function AssessmentView({ session, assessment, logout, onExit }: {
    session: Session;
    assessment: Assessment;
    logout: () => void;
    onExit: () => void;
}) {
    const [index, setIndex] = useState(Math.max(0, assessment.questions.findIndex(q => !assessment.answered_question_ids.includes(q.id)))),
        [answer, setAnswer] = useState(''),
        [remaining, setRemaining] = useState(() => Math.max(0, Math.ceil((Date.parse(assessment.deadline_at) - Date.now()) / 1000))),
        [known, setKnown] = useState<string[]>(assessment.answered_question_ids);
    const counts = useRef({ tab_switch_count: 0, paste_count: 0, copy_question_count: 0 }), started = useRef(Date.now());
    const a = useAction(logout);
    const question = assessment.questions[index];
    useEffect(() => {
        const timer = setInterval(() => setRemaining(Math.max(0, Math.ceil((Date.parse(assessment.deadline_at) - Date.now()) / 1000))), 1000);
        const visibility = () => {
            if (document.hidden)
                counts.current.tab_switch_count++;
        };
        document.addEventListener('visibilitychange', visibility);
        return () => {
            clearInterval(timer);
            document.removeEventListener('visibilitychange', visibility);
        };
    }, [assessment.deadline_at]);
    function move(next: number) {
        setIndex(next);
        setAnswer('');
        started.current = Date.now();
        counts.current = { tab_switch_count: 0, paste_count: 0, copy_question_count: 0 };
    }
    return <Panel
        title="Technical assessment"
        subtitle="Answers are final once submitted. The server enforces the overall deadline. Browser activity is recorded as review indicators, not proof of cheating."
    >
        <div className="assessment-header">
            <Status value={remaining > 0 ? 'ASSESSMENT IN PROGRESS' : 'DEADLINE EXPIRED'} />
            <strong className={remaining < 60 ? 'danger-text' : 'timer'}>{Math.floor(remaining / 60)}:{String(remaining % 60).padStart(2, '0')} remaining</strong>
        </div>
        <Messages {...a} />
        <div className="question-nav">
            {assessment.questions.map((q, i) => <button
                key={q.id}
                disabled={a.busy}
                className={i === index ? 'active' : ''}
                onClick={() => move(i)}
            >
                {q.question_number}
                {known.includes(q.id) ? ' ✓' : ''}
            </button>)}
        </div>
        {question && <form onSubmit={e => {
            e.preventDefault();
            void a.run(async () => {
                try {
                    const r = await request<{
                        completed: boolean;
                        current_question?: number;
                    }>('/api/candidate/' + enc(session.username) + '/assessment/' + enc(assessment.assessment_id) + '/answer', session.access_token, 'POST', { question_id: question.id, answer_text: answer.trim(), time_taken_seconds: Math.floor((Date.now() - started.current) / 1000), ...counts.current });
                    setKnown(k => [...k, question.id]);
                    if (r.completed) {
                        onExit();
                        return;
                    }
                    const next = assessment.questions.findIndex(q => q.id !== question.id && !known.includes(q.id));
                    if (next >= 0)
                        move(next);
                    a.setNotice('Answer saved successfully.');
                }
                catch (e) {
                    if (e instanceof ApiError && e.status === 409 && e.message.includes('already submitted')) {
                        setKnown(k => [...k, question.id]);
                        a.setNotice('This answer was already recorded. Select another question.');
                        return;
                    }
                    throw e;
                }
            });
        }}>
            <h3 onCopy={() => counts.current.copy_question_count++}>Question {question.question_number}: {question.question_text}</h3>
            <Field label="Your answer">
                <textarea
                    rows={9}
                    maxLength={20000}
                    required
                    value={answer}
                    onChange={e => setAnswer(e.target.value)}
                    onPaste={() => counts.current.paste_count++}
                    disabled={!remaining || known.includes(question.id)}
                />
            </Field>
            <button className="primary" disabled={a.busy || !remaining || !answer.trim() || known.includes(question.id)}>Submit answer</button>
        </form>}
        {!remaining && <p className="message error">The deadline has elapsed. Contact the administrator to close the expired assessment.</p>}
        <button
            className="secondary"
            disabled={a.busy}
            onClick={onExit}
        >Return to dashboard</button>
    </Panel>;
}
