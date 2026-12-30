import { useState } from 'react';
import { API, enc, request } from './api';
import type { Session } from './api';
import { Panel } from './ui';
type Recommendation = {
    id: string;
    title: string;
    match: number;
    semantic_similarity: number | null;
    recommendation_score: number;
    method: string;
    matched_skills: string[];
    missing_skills: string[];
};
function errorMessage(error: unknown) {
    return error instanceof Error ? error.message : String(error);
}
function saveFile(blob: Blob, name: string) {
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = name;
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function Recommendations({ session, onSelect }: {
    session: Session;
    onSelect: (id: string) => void;
}) {
    const [rows, setRows] = useState<Recommendation[] | null>(null);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    async function load() {
        setBusy(true);
        setError('');
        try {
            setRows(await request<Recommendation[]>(`/api/candidate/${enc(session.username)}/recommendations`, session.access_token));
        }
        catch (e) {
            setError(errorMessage(e));
        }
        finally {
            setBusy(false);
        }
    }
    return (<Panel title="Recommended opportunities">

        <p className="muted">Explore open roles based on your latest resume. Recommendations are skill-based, with optional semantic matching; they are not hiring predictions.</p>

        <button onClick={() => void load()} disabled={busy}>
            {busy ? 'Loading…' : 'Find matching jobs'}
        </button>

        {error && <p role="alert">
            {error}
        </p>}

        {rows?.length === 0 && <p>No recommendations yet. Apply with a resume or check for new jobs.</p>}

        {rows?.map(row => (<section className="advanced-item" key={row.id}>

            <strong>{row.title} · {row.match}% skill overlap</strong>

            <progress
                max={100}
                value={row.match}
                aria-label="Skill overlap"
            />

            {row.semantic_similarity != null && <p>Semantic similarity: {row.semantic_similarity}% · Recommendation score: {row.recommendation_score}/100</p>}
            <p>Matched: {row.matched_skills.join(', ') || 'None'}</p>

            <p>Skills to develop: {row.missing_skills.join(', ') || 'None listed'}</p>

            <button onClick={() => onSelect(row.id)}>View position</button>

        </section>))}

    </Panel>);
}
export function Reports({ session, candidates }: {
    session: Session;
    candidates: Record<string, unknown>[];
}) {
    const [id, setId] = useState('');
    const [error, setError] = useState('');
    const [counts, setCounts] = useState<Record<string, number> | null>(null);
    async function download() {
        setError('');
        try {
            const response = await fetch(`${API}/api/admin/reports/recruitment.csv${id ? '?candidate_id=' + enc(id) : ''}`, { headers: { Authorization: `Bearer ${session.access_token}` } });
            if (!response.ok)
                throw new Error(`Report download failed (${response.status})`);
            saveFile(await response.blob(), 'recruitment.csv');
        }
        catch (e) {
            setError(errorMessage(e));
        }
    }
    async function notifications() {
        try {
            setCounts(await request<Record<string, number>>('/api/admin/notifications', session.access_token));
        }
        catch (e) {
            setError(errorMessage(e));
        }
    }
    return (<Panel title="Recruitment reports and email delivery">

        <label>Candidate <select value={id} onChange={event => setId(event.target.value)}>

            <option value="">All candidates</option>

            {candidates.map(c => <option key={String(c.id)} value={String(c.id)}>
                {String(c.full_name)}
            </option>)}

        </select></label>

        <button onClick={() => void download()}>Download analytics CSV</button>

        <button onClick={() => void notifications()}>Check notification queue</button>

        {counts && <p>Pending: {counts.PENDING || 0} · Sent: {counts.SENT || 0} · Failed: {counts.FAILED || 0}</p>}

        {error && <p role="alert">
            {error}
        </p>}

    </Panel>);
}
export function CalendarTools({ session, id }: {
    session: Session;
    id: string;
}) {
    const [calendar, setCalendar] = useState<{
        google_calendar_url: string;
        ics: string;
    } | null>(null);
    const [error, setError] = useState('');
    async function load() {
        try {
            setCalendar(await request(`/api/interviews/${enc(id)}/calendar`, session.access_token));
        }
        catch (e) {
            setError(errorMessage(e));
        }
    }
    return (<div className="advanced-item">

        <button type="button" onClick={() => void load()}>Calendar options</button>

        {calendar && <div>

            <a
                href={calendar.google_calendar_url}
                target="_blank"
                rel="noopener noreferrer"
            >Add to Google Calendar ↗</a>
            {' '}

            <button
                type="button"
                onClick={() => saveFile(new Blob([calendar.ics], { type: 'text/calendar' }), 'interview.ics')}
            >Download .ics</button>

            <p className="muted">Review the event and save it in your calendar. Default duration: 30 minutes.</p>

        </div>}

        {error && <p role="alert">
            {error}
        </p>}

    </div>);
}
export function InterviewQuestions({ session, id }: {
    session: Session;
    id: string;
}) {
    const [draft, setDraft] = useState<{
        method: string;
        questions: {
            question: string;
            criteria: string;
        }[];
    } | null>(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    async function generate() {
        setBusy(true);
        setError('');
        try {
            setDraft(await request(`/api/interviews/${enc(id)}/questions`, session.access_token, 'POST'));
        }
        catch (e) {
            setError(errorMessage(e));
        }
        finally {
            setBusy(false);
        }
    }
    return (<div className="advanced-item">

        <button
            type="button"
            disabled={busy}
            onClick={() => void generate()}
        >
            {busy ? 'Generating…' : 'Generate role-specific questions'}
        </button>

        {draft && <>
            <p className="muted">
                {draft.method}
            </p>
            <ol>
                {draft.questions.map((q, n) => <li key={n}>
                    <strong>
                        {q.question}
                    </strong>
                    <p>
                        {q.criteria}
                    </p>
                </li>)}
            </ol>
        </>}

        {error && <p role="alert">
            {error}
        </p>}

    </div>);
}
