import { Reports, CalendarTools, InterviewQuestions } from './Advanced';
import { JobDetails } from './JobListings';
import { useEffect, useState } from 'react';
import { StatusChart, ScoreChart, AnswerChart, CandidateDirectory } from './Analytics';
import { MeetInput, MeetJoin } from './MeetPanel';
import { request, enc, downloadResume } from './api';
import type { Session } from './api';
import type { Application, Job, Interview, Row } from './types';
import { Panel, Field, Status, Messages, useAction, formData, str, score, Records } from './ui';
export default function Admin({ session, logout }: {
    session: Session;
    logout: () => void;
}) {
    const token = session.access_token;
    const [tab, setTab] = useState('Overview'),
        [apps, setApps] = useState<Application[]>([]),
        [jobs, setJobs] = useState<Job[]>([]),
        [interviewers, setInterviewers] = useState<{
            username: string;
        }[]>([]),
        [interviews, setInterviews] = useState<Interview[]>([]),
        [counts, setCounts] = useState<Record<string, unknown>>({}),
        [logs, setLogs] = useState<Row[]>([]),
        [candidates, setCandidates] = useState<Row[]>([]),
        [selected, setSelected] = useState(''),
        [answers, setAnswers] = useState<Row[]>([]),
        [search, setSearch] = useState('');
    const a = useAction(logout);
    const get = <T,>(path: string) => request<T>(path, token);
    async function refresh() {
        const tasks: ReadonlyArray<readonly [
            string,
            () => Promise<void>
        ]> = [
            ['Dashboard', () => get<Row>('/api/admin/dashboard').then(setCounts)],
            ['Applications', () => get<Application[]>('/api/admin/applications').then(setApps)],
            ['Jobs', () => get<Job[]>('/api/admin/jobs').then(setJobs)],
            ['Interviewers', () => get<{
                username: string;
            }[]>('/api/admin/interviewers').then(setInterviewers)],
            ['Interviews', () => get<Interview[]>('/api/admin/interviews').then(setInterviews)],
            ...((tab === 'Candidates' || tab === 'Overview') ? [['Candidates', () => get<Row[]>('/api/admin/candidates').then(setCandidates)] as const] : []),
            ...(tab === 'Audit logs' ? [['Audit logs', () => get<Row[]>('/api/admin/audit-logs').then(setLogs)] as const] : [])
        ] as const;
        const results = await Promise.allSettled(tasks.map(([, load]) => load()));
        const failures = results.flatMap((r, i) => r.status === 'rejected' ? [{ name: tasks[i][0], error: r.reason }] : []);
        const expired = failures.find(f => f.error?.status === 401);
        if (expired)
            throw expired.error;
        if (failures.length)
            throw new Error(failures.map(f => `${f.name}: ${f.error instanceof Error ? f.error.message : String(f.error)}`).join(' | '));
    }
    useEffect(() => {
        void a.run(refresh);
    }, [tab]);
    const current = apps.find(x => x.id === selected);
    const route = '/api/admin/applications/' + enc(selected);
    function reviewApplication(id: string) {
        setSelected(id);
        setAnswers([]);
        setTab('Application review');
    }
    useEffect(() => {
        if (tab !== 'Application review' || !selected)
            return;
        let active = true;
        void get<Row[]>('/api/admin/applications/' + enc(selected) + '/answers').then(rows => {
            if (active)
                setAnswers(rows);
        }).catch(e => {
            if (active)
                void a.run(async () => {
                    throw e;
                });
        });
        return () => {
            active = false;
        };
    }, [tab, selected]);
    function mutate(path: string, body?: unknown, method = 'POST') {
        void a.run(async () => {
            await request(path, token, method, body);
            await refresh();
            if (tab === 'Application review')
                setAnswers(await get<Row[]>(route + '/answers'));
            if (tab === 'Create job')
                setTab('Jobs');
            a.setNotice('Saved successfully.');
        });
    }
    return <>
        <nav className="tabs">
            {['Overview', 'Applications', 'Jobs', 'Candidates', 'Interviews', 'Audit logs'].map(t => <button
                key={t}
                className={(tab === t || (tab === 'Application review' && t === 'Applications') || (tab === 'Create job' && t === 'Jobs')) ? 'active' : ''}
                disabled={a.busy}
                onClick={() => setTab(t)}
            >
                {t}
            </button>)}
            <button disabled={a.busy} onClick={() => void a.run(refresh)}>Refresh</button>
        </nav>
        <div className="portal-content">
            <Messages {...a} />
            <h1>
                {tab === 'Overview' ? 'Recruitment overview' : tab}
            </h1>
            {tab === 'Overview'
                ? <>
                    <div className="metrics">
                        {['candidates', 'applications', 'job_descriptions', 'interviews'].map(k => <div key={k}>
                            <span>
                                {k.replaceAll('_', ' ')}
                            </span>
                            <strong>
                                {String(counts[k] ?? '—')}
                            </strong>
                        </div>)}
                    </div>
                    <Reports session={session} candidates={candidates} />
                    <StatusChart applications={apps} title="Recruitment pipeline" />
                    <CandidateDirectory
                        candidates={candidates}
                        applications={apps}
                        interviews={interviews}
                        onReview={reviewApplication}
                    />
                </>
                : tab === 'Create job'
                    ? <>
                        <button onClick={() => setTab('Jobs')}>← Back to jobs</button>
                        <JobForm busy={a.busy} onCreate={body => mutate('/api/jobs', body)} />
                    </>
                    : tab === 'Jobs'
                        ? <>
                            <button className="primary" onClick={() => setTab('Create job')}>+ Create job</button>
                            <Panel title="Manage job listings">
                                <div className="table-wrap">
                                    <table>
                                        <thead>
                                            <tr>
                                                <th>Position</th>
                                                <th>Location</th>
                                                <th>Threshold</th>
                                                <th>Availability</th>
                                                <th>Action</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {jobs.map(j => <tr key={j.id}>
                                                <td className="listing-admin-title">
                                                    <strong>
                                                        {j.title}
                                                    </strong>
                                                    <details>
                                                        <summary>View job description</summary>
                                                        <JobDetails job={j} />
                                                    </details>
                                                </td>
                                                <td>
                                                    {j.location}
                                                </td>
                                                <td>{j.pass_threshold}%</td>
                                                <td>
                                                    <Status value={j.is_active ? 'OPEN' : 'CLOSED'} />
                                                </td>
                                                <td>
                                                    <button
                                                        disabled={a.busy}
                                                        onClick={() => mutate('/api/jobs/' + enc(j.id) + '/availability', { is_active: !j.is_active }, 'PATCH')}
                                                    >
                                                        {j.is_active ? 'Close' : 'Reopen'}
                                                    </button>
                                                </td>
                                            </tr>)}
                                        </tbody>
                                    </table>
                                </div>
                            </Panel>
                        </>
                        : tab === 'Applications'
                            ? <>
                                <Panel title="Application queue">
                                    <Field label="Search candidate, position or status">
                                        <input value={search} onChange={e => setSearch(e.target.value)} />
                                    </Field>
                                    <div className="table-wrap">
                                        <table>
                                            <thead>
                                                <tr>
                                                    <th>Candidate</th>
                                                    <th>Position</th>
                                                    <th>Stage</th>
                                                    <th>Combined</th>
                                                    <th>Action</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {apps.filter(x => `${x.full_name} ${x.job_title} ${x.status}`.toLowerCase().includes(search.toLowerCase())).map(x => <tr key={x.id} className={x.id === selected ? 'selected' : ''}>
                                                    <td>
                                                        {x.full_name}
                                                    </td>
                                                    <td>
                                                        {x.job_title}
                                                    </td>
                                                    <td>
                                                        <Status value={x.status} />
                                                    </td>
                                                    <td>
                                                        {score(x.combined_score)}
                                                    </td>
                                                    <td>
                                                        <button disabled={a.busy} onClick={() => reviewApplication(x.id)}>Review</button>
                                                    </td>
                                                </tr>)}
                                            </tbody>
                                        </table>
                                    </div>
                                </Panel>
                            </>
                            : tab === 'Application review'
                                ? <>
                                    <button onClick={() => setTab('Applications')}>← Back to applications</button>
                                    {current && <Panel title={`${current.full_name} · ${current.job_title}`}>
                                        <Status value={current.status} />
                                        <div className="metrics compact">
                                            <div>
                                                <span>Resume</span>
                                                <strong>
                                                    {score(current.resume_score)}
                                                </strong>
                                            </div>
                                            <div>
                                                <span>Assessment</span>
                                                <strong>
                                                    {score(current.qa_score)}
                                                </strong>
                                            </div>
                                            <div>
                                                <span>Combined</span>
                                                <strong>
                                                    {score(current.combined_score)}
                                                </strong>
                                            </div>
                                        </div>
                                        <ScoreChart
                                            application={current}
                                            interviewScore={interviews.find(i => i.application_id === current.id)?.score}
                                        />
                                        <AnswerChart answers={answers} />
                                        <p className="muted">Automated scores are lexical estimates. Review evidence before making a decision.</p>
                                        <details>
                                            <summary>Application resume</summary>
                                            <button onClick={() => void a.run(() => downloadResume(route + '/resume-pdf', token))}>Download original PDF</button>
                                            <pre>
                                                {current.resume_snapshot || 'No saved snapshot'}
                                            </pre>
                                        </details>
                                        <details>
                                            <summary>Candidate-submitted application details</summary>
                                            <pre>
                                                {current.application_details ? formatDetails(current.application_details) : 'Not supplied'}
                                            </pre>
                                        </details>
                                        <details>
                                            <summary>Screening details</summary>
                                            <pre>
                                                {current.screening_details || 'Not available'}
                                            </pre>
                                        </details>
                                        <h3>Assessment answers</h3>
                                        <Records rows={answers} />
                                        <h3>Interview evidence</h3>
                                        <Records rows={interviews.filter(i => i.application_id === current.id).map(i => ({ ...i }))} />
                                        {current.status === 'RESUME_SCREENING' && <button disabled={a.busy} onClick={() => mutate(route + '/screen')}>Run resume screening</button>}
                                        {['RESUME_SCREENING', 'RESUME_REVIEW', 'ASSESSMENT_COMPLETED'].includes(current.status) && <form
                                            key={current.id + current.status}
                                            onSubmit={e => {
                                                const f = formData(e);
                                                mutate(route + '/review', { advance: str(f, 'advance') === 'yes', reason: str(f, 'reason') });
                                            }}
                                        >
                                            <h3>Human review</h3>
                                            <Field label="Decision">
                                                <select name="advance">
                                                    <option value="yes">Advance to next stage</option>
                                                    <option value="no">Reject application</option>
                                                </select>
                                            </Field>
                                            <Field label="Review reason">
                                                <textarea
                                                    name="reason"
                                                    required
                                                    maxLength={5000}
                                                />
                                            </Field>
                                            <button className="primary" disabled={a.busy}>Save review</button>
                                        </form>}
                                        {current.status === 'ASSESSMENT_IN_PROGRESS' && <button disabled={a.busy} onClick={() => mutate(route + '/assessment/close-expired')}>Close expired assessment</button>}
                                        {current.status === 'INTERVIEW_PENDING' && <form onSubmit={e => {
                                            const f = formData(e);
                                            mutate(route + '/interview', { interviewer_username: str(f, 'interviewer'), scheduled_at: new Date(str(f, 'when')).toISOString(), meet_url: str(f, 'meet_url') });
                                        }}>
                                            <h3>Schedule interview</h3>
                                            <Field label="Interviewer">
                                                <select name="interviewer" required>
                                                    <option value="">Choose interviewer</option>
                                                    {interviewers.map(i => <option key={i.username}>
                                                        {i.username}
                                                    </option>)}
                                                </select>
                                            </Field>
                                            <Field label="Schedule (your local timezone)">
                                                <input
                                                    type="datetime-local"
                                                    name="when"
                                                    required
                                                />
                                            </Field>
                                            <Field label="Google Meet link">
                                                <MeetInput required />
                                            </Field>
                                            <button className="primary" disabled={a.busy}>Schedule</button>
                                        </form>}
                                        {interviews.filter(i => i.application_id === current.id && i.status === 'SCHEDULED').map(i => <form
                                            key={i.id}
                                            onSubmit={e => {
                                                const f = formData(e);
                                                mutate('/api/admin/interviews/' + enc(i.id) + '/meet', { meet_url: str(f, 'meet_url') }, 'PATCH');
                                            }}
                                        >
                                            <h3>Live interview meeting</h3>
                                            <MeetJoin url={i.meet_url} />
                                            <CalendarTools session={session} id={i.id} />
                                            <InterviewQuestions session={session} id={i.id} />
                                            <Field label="Add or update Google Meet link">
                                                <MeetInput value={i.meet_url} required />
                                            </Field>
                                            <button className="primary" disabled={a.busy}>Save meeting link</button>
                                        </form>)}
                                        {current.status === 'FINAL_DECISION' && <form onSubmit={e => {
                                            const f = formData(e);
                                            mutate(route + '/decision', { decision: str(f, 'decision'), reason: str(f, 'reason') });
                                        }}>
                                            <h3>Final hiring decision</h3>
                                            <Field label="Decision">
                                                <select name="decision">
                                                    <option>SELECTED</option>
                                                    <option>REJECTED</option>
                                                </select>
                                            </Field>
                                            <Field label="Decision reason">
                                                <textarea
                                                    name="reason"
                                                    required
                                                    maxLength={5000}
                                                />
                                            </Field>
                                            <button disabled={a.busy} className="primary">Record final decision</button>
                                        </form>}
                                    </Panel>}
                                </>
                                : tab === 'Candidates'
                                    ? <CandidateDirectory
                                        candidates={candidates}
                                        applications={apps}
                                        interviews={interviews}
                                        onReview={reviewApplication}
                                    />
                                    : tab === 'Interviews'
                                        ? <Panel title="Scheduled and completed interviews">
                                            <Records rows={interviews.map(i => ({ ...i }))} />
                                        </Panel>
                                        : <Panel title="Audit trail">
                                            <Records rows={logs} />
                                        </Panel>}
        </div>
    </>;
}
function JobForm({ busy, onCreate }: {
    busy: boolean;
    onCreate: (body: unknown) => void;
}) {
    const [questions, setQuestions] = useState([{ text: '', reference_answer: '', criteria: '' }]), [weight, setWeight] = useState(60);
    const split = (s: string) => s.split(',').map(x => x.trim()).filter(Boolean);
    return <Panel
        title="Create a job"
        subtitle="Define requirements and reference answers. These answers are only visible to authorized reviewers."
    >
        <form onSubmit={e => {
            const f = formData(e);
            onCreate({ title: str(f, 'title'), location: str(f, 'location'), education: str(f, 'education'), experience_years: Number(f.get('experience')), must_have: split(str(f, 'must')), nice_to_have: split(str(f, 'nice')), summary: str(f, 'summary'), resume_weight: weight / 100, qa_weight: (100 - weight) / 100, pass_threshold: Number(f.get('threshold')), confidence_cutoff: .6, questions: questions.map(q => ({ text: q.text, reference_answer: q.reference_answer, rubric: { score_5: split(q.criteria) } })) });
        }}>
            <div className="form-grid">
                <Field label="Job title">
                    <input
                        name="title"
                        required
                        maxLength={200}
                    />
                </Field>
                <Field label="Location">
                    <input name="location" />
                </Field>
                <Field label="Education">
                    <input name="education" />
                </Field>
                <Field label="Minimum experience (years)">
                    <input
                        name="experience"
                        type="number"
                        min="0"
                        max="80"
                        step="0.1"
                        defaultValue="0"
                        required
                    />
                </Field>
                <Field label="Required skills (comma separated)">
                    <input name="must" required />
                </Field>
                <Field label="Optional skills (comma separated)">
                    <input name="nice" />
                </Field>
                <Field label="Pass threshold (0–100)">
                    <input
                        type="number"
                        name="threshold"
                        min="0"
                        max="100"
                        defaultValue="70"
                        required
                    />
                </Field>
                <Field label={`Resume weight ${weight}% · Assessment ${100 - weight}%`}>
                    <input
                        type="range"
                        min="0"
                        max="100"
                        value={weight}
                        onChange={e => setWeight(Number(e.target.value))}
                    />
                </Field>
            </div>
            <Field label="Job description (overview, employment, responsibilities, qualifications, compensation and hiring process)">
                <textarea
                    name="summary"
                    rows={10}
                    placeholder={"Role overview\n\nJob details\nEmployment: Full-time\nTeam: Product Engineering\n\nKey responsibilities\n• Describe day-to-day duties\n\nQualifications\n• List relevant qualifications\n\nHiring process\n• Resume review and interview"}
                />
            </Field>
            <h3>Assessment questions</h3>
            {questions.map((q, i) => <div className="question-editor" key={i}>
                <h4>Question {i + 1}</h4>
                {(['text', 'reference_answer', 'criteria'] as const).map(k => <Field
                    key={k}
                    label={k === 'text' ? 'Question' : k === 'reference_answer' ? 'Reference answer' : 'Rubric keywords (comma separated)'}
                >
                    <textarea
                        required={k !== 'criteria'}
                        value={q[k]}
                        maxLength={k === 'text' ? 5000 : 20000}
                        onChange={e => setQuestions(old => old.map((x, n) => n === i ? { ...x, [k]: e.target.value } : x))}
                    />
                </Field>)}
                <button
                    type="button"
                    disabled={questions.length === 1}
                    onClick={() => setQuestions(old => old.filter((_, n) => n !== i))}
                >Remove question</button>
            </div>)}
            <div className="actions">
                <button
                    type="button"
                    disabled={questions.length >= 100}
                    onClick={() => setQuestions(old => [...old, { text: '', reference_answer: '', criteria: '' }])}
                >+ Add question</button>
                <button className="primary" disabled={busy}>Create job</button>
            </div>
        </form>
    </Panel>;
}
function formatDetails(value: string) {
    try {
        return JSON.stringify(JSON.parse(value), null, 2);
    }
    catch {
        return value;
    }
}
