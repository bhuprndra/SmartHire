import { CalendarTools, InterviewQuestions } from './Advanced';
import { useEffect, useState } from 'react';
import { MeetJoin } from './MeetPanel';
import { request, enc, downloadResume } from './api';
import type { Session } from './api';
import type { Interview } from './types';
import { Panel, Field, Status, Messages, useAction, formData, str, score } from './ui';
export default function Interviewer({ session, logout }: {
    session: Session;
    logout: () => void;
}) {
    const [rows, setRows] = useState<Interview[]>([]);
    const [selected, setSelected] = useState('');
    const [tab, setTab] = useState('Overview');
    const [evidence, setEvidence] = useState<{
        resume?: string;
        answers: {
            question_text: string;
            answer_text: string;
            score: number | null;
        }[];
    } | null>(null);
    const a = useAction(logout);
    const refresh = async () => setRows(await request<Interview[]>('/api/interviewer/interviews', session.access_token));
    useEffect(() => {
        void a.run(refresh);
    }, []);
    const i = rows.find(x => x.id === selected);
    return <>
        <nav className="tabs">
            {['Overview', 'Assigned interviews'].map(t => <button
                key={t}
                className={(tab === t || (tab === 'Interview panel' && t === 'Assigned interviews')) ? 'active' : ''}
                onClick={() => setTab(t)}
            >
                {t}
            </button>)}
            <button disabled={a.busy} onClick={() => void a.run(refresh)}>Refresh</button>
        </nav>
        <div className="portal-content">
            <h1>
                {tab === 'Overview' ? 'Interview overview' : tab}
            </h1>
            <Messages {...a} />
            {tab === 'Overview'
                ? <div className="metrics">
                    <div>
                        <span>Assigned</span>
                        <strong>
                            {rows.length}
                        </strong>
                    </div>
                    <div>
                        <span>Scheduled</span>
                        <strong>
                            {rows.filter(x => x.status === 'SCHEDULED').length}
                        </strong>
                    </div>
                    <div>
                        <span>Completed</span>
                        <strong>
                            {rows.filter(x => x.status === 'COMPLETED').length}
                        </strong>
                    </div>
                </div>
                : tab === 'Assigned interviews'
                    ? <Panel title="Your interviews">
                        <div className="table-wrap">
                            <table>
                                <thead>
                                    <tr>
                                        <th>Candidate</th>
                                        <th>Role</th>
                                        <th>Schedule (UTC)</th>
                                        <th>Status</th>
                                        <th></th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {rows.map(x => <tr key={x.id}>
                                        <td>
                                            {x.full_name}
                                        </td>
                                        <td>
                                            {x.job_title}
                                        </td>
                                        <td>
                                            {x.scheduled_date}
                                            {x.scheduled_time}
                                        </td>
                                        <td>
                                            <Status value={x.status} />
                                        </td>
                                        <td>
                                            <button
                                                disabled={a.busy}
                                                onClick={() => {
                                                    setSelected(x.id);
                                                    setTab('Interview panel');
                                                    setEvidence(null);
                                                    void a.run(async () => setEvidence(await request<{
                                                        resume?: string;
                                                        answers: {
                                                            question_text: string;
                                                            answer_text: string;
                                                            score: number | null;
                                                        }[];
                                                    }>('/api/interviewer/interviews/' + enc(x.id) + '/panel', session.access_token)));
                                                }}
                                            >View</button>
                                        </td>
                                    </tr>)}
                                </tbody>
                            </table>
                        </div>
                        {!rows.length && <p className="empty">No interviews assigned yet.</p>}
                    </Panel>
                    : <>
                        <button onClick={() => setTab('Assigned interviews')}>← Back to interviews</button>
                        {i && <Panel title={`${i.full_name} · ${i.job_title}`}>
                            <Status value={i.status} />
                            {i.status === 'SCHEDULED' && <section className="live-panel">
                                <h3>Live interview panel</h3>
                                <p>{i.scheduled_date} {i.scheduled_time} UTC</p>
                                <MeetJoin url={i.meet_url} label="Open Google Meet" />
                                <CalendarTools session={session} id={i.id} />
                                <InterviewQuestions session={session} id={i.id} />
                                <p className="muted">Keep SmartHire open for questions and notes while the meeting runs in a separate tab.</p>
                                {evidence && <>
                                    <details>
                                        <summary>Candidate resume</summary>
                                        <button onClick={() => void a.run(() => downloadResume('/api/interviewer/interviews/' + enc(i.id) + '/resume-pdf', session.access_token))}>Download original PDF</button>
                                        <pre>
                                            {evidence.resume || 'No resume snapshot'}
                                        </pre>
                                    </details>
                                    <h3>Assessment follow-up questions</h3>
                                    {evidence.answers.map((q, index) => <details key={index}>
                                        <summary>
                                            {q.question_text}
                                        </summary>
                                        <p>
                                            {q.answer_text}
                                        </p>
                                        <p>Assessment score: {score(q.score)}</p>
                                    </details>)}
                                </>}
                                <h3>Interview question guide</h3>
                                <ul>
                                    <li>Tell me about a relevant project and your contribution.</li>
                                    <li>Explain your approach to a difficult technical problem.</li>
                                    <li>How would you test and improve your solution?</li>
                                </ul>
                                <p>Record answers and observations in the feedback field below.</p>
                            </section>}
                            {i.status === 'SCHEDULED'
                                ? <form
                                    key={i.id}
                                    onSubmit={e => {
                                        const f = formData(e);
                                        void a.run(async () => {
                                            await request('/api/interviewer/interviews/' + enc(i.id) + '/feedback', session.access_token, 'POST', { score: Number(f.get('score')), notes: str(f, 'notes'), recommendation: str(f, 'recommendation') });
                                            await refresh();
                                            a.setNotice('Feedback submitted for final admin review.');
                                        });
                                    }}
                                >
                                    <Field label="Interview score (0–100)">
                                        <input
                                            type="number"
                                            name="score"
                                            min="0"
                                            max="100"
                                            step="0.1"
                                            required
                                        />
                                    </Field>
                                    <Field label="Feedback and evidence">
                                        <textarea
                                            name="notes"
                                            rows={6}
                                            required
                                            maxLength={10000}
                                        />
                                    </Field>
                                    <Field label="Recommendation">
                                        <select name="recommendation">
                                            <option value="REVIEW">Further review</option>
                                            <option value="SELECT">Recommend selection</option>
                                            <option value="REJECT">Recommend rejection</option>
                                        </select>
                                    </Field>
                                    <button className="primary" disabled={a.busy}>Submit feedback</button>
                                </form>
                                : <>
                                    <p>Score: {score(i.score)}</p>
                                    <p>
                                        {i.notes}
                                    </p>
                                    <p>Recommendation: {i.recommendation}</p>
                                </>}
                        </Panel>}
                    </>}
        </div>
    </>;
}
