import { useState } from 'react';
import type { Application, Dashboard, Interview, Row } from './types';
import { Panel, readable, score } from './ui';
type Metric = {
    label: string;
    value: number | null | undefined;
    color?: string;
};
const colors = ['#315bdc', '#00867d', '#9263d8', '#c17b22'];
function Bars({ items, max = 100, unit = '%', empty = 'Not scored' }: {
    items: Metric[];
    max?: number;
    unit?: string;
    empty?: string;
}) {
    if (!items.length)
        return <p className="empty">No records to display yet.</p>;
    return <div
        className="chart-bars"
        role="group"
        aria-label="Bar chart"
    >
        {items.map((m, i) => {
            const valid = typeof m.value === 'number' && Number.isFinite(m.value);
            return <div className="chart-row" key={i}>
                <div className="chart-label">
                    <span>
                        {m.label}
                    </span>
                    <strong>
                        {valid ? `${m.value!.toLocaleString(undefined, { maximumFractionDigits: 1 })}${unit}` : empty}
                    </strong>
                </div>
                <div className="chart-track" title={valid ? `${m.label}: ${m.value}${unit}` : empty}>
                    {valid && <div
                        className="chart-fill"
                        style={{ width: `${Math.min(100, Math.max(0, m.value! / Math.max(1, max) * 100))}%`, background: m.color || colors[i % colors.length] }}
                    />}
                </div>
            </div>;
        })}
    </div>;
}
export function ScoreChart({ application, interviewScore }: {
    application: Application;
    interviewScore?: number | null;
}) {
    let semantic: number | null = null;
    try {
        const detail = JSON.parse(application.screening_details || '{}');
        if (typeof detail.semantic_similarity === 'number') semantic = detail.semantic_similarity;
    } catch { /* Legacy screening details may not contain JSON. */ }
    return <Panel
        title="Score breakdown"
        subtitle="Recorded scores on a 0–100 scale. Pending scores are not treated as zero."
    >
        <Bars items={[
            { label: 'Resume screening', value: application.resume_score },
            { label: 'Technical assessment', value: application.qa_score },
            { label: 'Combined screening & assessment', value: application.combined_score },
            { label: 'Interview', value: interviewScore }
        ]} />
        {semantic !== null && <>
            <h3>Semantic resume similarity (advisory)</h3>
            <Bars items={[{ label: 'Local embedding similarity', value: semantic, color: '#00867d' }]} />
            <p className="muted">This similarity is separate from screening and is not a probability of selection.</p>
        </>}
        <div className="chart-axis">
            <span>0</span>
            <span>25</span>
            <span>50</span>
            <span>75</span>
            <span>100</span>
        </div>
    </Panel>;
}
export function StatusChart({ applications, title = 'Application stages' }: {
    applications: Application[];
    title?: string;
}) {
    const counts = new Map<string, number>();
    applications.forEach(a => counts.set(a.status, (counts.get(a.status) || 0) + 1));
    return <Panel
        title={title}
        subtitle={`${applications.length} application${applications.length === 1 ? '' : 's'} in this view`}
    >
        <Bars
            max={applications.length}
            unit=""
            items={[...counts].map(([label, value]) => ({ label: readable(label), value }))}
        />
    </Panel>;
}
export function ApplicationComparison({ applications, interviews = [] }: {
    applications: Application[];
    interviews?: Interview[];
}) {
    return <Panel
        title="Performance by application"
        subtitle="Compare recorded scores for each position; unscored stages remain blank."
    >
        {applications.length
            ? <>
                <div className="chart-legend">
                    {['Resume', 'Assessment', 'Combined', 'Interview'].map((s, i) => <span key={s}>
                        <i style={{ background: colors[i] }} />
                        {s}
                    </span>)}
                </div>
                <div className="comparison-list">
                    {applications.map(a => <div className="comparison-item" key={a.id}>
                        <strong>
                            {a.title || a.job_title || 'Application'}
                        </strong>
                        <small>
                            {readable(a.status)}
                        </small>
                        <Bars items={[
                            { label: 'Resume', value: a.resume_score },
                            { label: 'Assessment', value: a.qa_score },
                            { label: 'Combined', value: a.combined_score },
                            { label: 'Interview', value: interviews.find(i => i.application_id === a.id)?.score ?? a.interview_score }
                        ]} />
                    </div>)}
                </div>
            </>
            : <p className="empty">Scores appear when an application has been evaluated.</p>}
    </Panel>;
}
export function CandidateAnalytics({ applications, dashboard, onSelect, busy }: {
    applications: Application[];
    dashboard: Dashboard | null;
    onSelect: (id: string) => void;
    busy: boolean;
}) {
    const app = dashboard?.application;
    const assessment = dashboard?.assessment;
    return <>
        <div className="analytics-grid">
            <StatusChart applications={applications} title="My application stages" />
            <Panel title="Selected application" subtitle="Choose a position to see your individual assessment progress.">
                <label className="field">
                    <span>Position</span>
                    <select
                        disabled={busy || !applications.length}
                        value={app?.id || ''}
                        onChange={e => onSelect(e.target.value)}
                    >
                        {!applications.length && <option value="">No applications</option>}
                        {applications.map(a => <option key={a.id} value={a.id}>
                            {a.title || a.job_title}
                        </option>)}
                    </select>
                </label>
                {app
                    ? <>
                        <p>
                            <strong>
                                {readable(app.status)}
                            </strong>
                        </p>
                        {assessment && assessment.total_questions > 0
                            ? <Bars
                                max={assessment.total_questions}
                                unit=""
                                items={[{ label: `Answers recorded (of ${assessment.total_questions})`, value: assessment.current_question }]}
                            />
                            : <p className="muted">No assessment available.</p>}
                    </>
                    : <p className="empty">Apply for a position to get started.</p>}
            </Panel>
        </div>
        {app && <ScoreChart application={app} interviewScore={dashboard?.interview?.score} />}
        <ApplicationComparison applications={applications} />
    </>;
}
export function AnswerChart({ answers }: {
    answers: Row[];
}) {
    return <Panel
        title="Question-level assessment scores"
        subtitle="Automated lexical scores; use alongside the actual answers and rubric."
    >
        <Bars items={answers.map((a, i) => ({ label: `Q${a.question_number ?? i + 1} · ${String(a.question_text || '').slice(0, 80)}`, value: typeof a.score === 'number' ? a.score : null }))} />
    </Panel>;
}
export function CandidateDirectory({ candidates, applications, interviews, onReview }: {
    candidates: Row[];
    applications: Application[];
    interviews: Interview[];
    onReview: (id: string) => void;
}) {
    return <Panel title="Candidate directory" subtitle="Select a candidate to inspect their applications and scores.">
        <CandidatePicker
            candidates={candidates}
            applications={applications}
            interviews={interviews}
            onReview={onReview}
        />
    </Panel>;
}
function CandidatePicker({ candidates, applications, interviews, onReview }: {
    candidates: Row[];
    applications: Application[];
    interviews: Interview[];
    onReview: (id: string) => void;
}) {
    const [query, setQuery] = useState(''), [id, setId] = useState('');
    const filtered = candidates.filter(c => `${c.full_name} ${c.email} ${c.user_id}`.toLowerCase().includes(query.toLowerCase()));
    const selected = filtered.find(c => c.id === id) || filtered[0];
    const own = selected ? applications.filter(a => a.candidate_id === selected.id) : [];
    return <>
        <label className="field">
            <span>Search by name or email</span>
            <input
                value={query}
                onChange={e => setQuery(e.target.value)}
                placeholder="Search candidates…"
            />
        </label>
        <label className="field">
            <span>Candidate</span>
            <select value={String(selected?.id || '')} onChange={e => setId(e.target.value)}>
                {!selected && <option value="">No matching candidates</option>}
                {filtered.map(c => <option value={String(c.id)} key={String(c.id)}>{String(c.full_name)} · {String(c.email)}</option>)}
            </select>
        </label>
        {selected && <>
            <div className="profile-strip">
                <span className="avatar">
                    {String(selected.full_name || '?').slice(0, 1).toUpperCase()}
                </span>
                <div>
                    <strong>
                        {String(selected.full_name)}
                    </strong>
                    <p className="muted">{String(selected.email)} · {readable(selected.education)} · {readable(selected.experience_years)} years</p>
                </div>
            </div>
            <StatusChart applications={own} />
            <ApplicationComparison applications={own} interviews={interviews} />
            {own.map(a => <div className="candidate-app-row" key={a.id}>
                <div>
                    <strong>
                        {a.job_title}
                    </strong>
                    <p className="muted">{readable(a.status)} · Combined {score(a.combined_score)}</p>
                </div>
                <button onClick={() => onReview(a.id)}>Review application</button>
            </div>)}
        </>}
    </>;
}
