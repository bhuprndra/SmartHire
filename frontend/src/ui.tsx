import { useState } from 'react';
import type { ReactNode, FormEvent } from 'react';
import { ApiError } from './api';
export const readable = (s: unknown) => s == null ? '—' : typeof s === 'object' ? JSON.stringify(s) : String(s).replaceAll('_', ' ');
export const score = (s: number | null | undefined) => s == null ? '—' : `${s.toFixed(1)} / 100`;
export function Status({ value }: {
    value: string;
}) {
    return <span className={'status ' + (value === 'SELECTED' || value === 'ASSESSMENT_AVAILABLE' ? 'positive' : value === 'REJECTED' ? 'negative' : '')}>
        {readable(value)}
    </span>;
}
export function Panel({ title, children, subtitle }: {
    title: string;
    children: ReactNode;
    subtitle?: string;
}) {
    return <section className="panel">
        <h2>
            {title}
        </h2>
        {subtitle && <p className="muted">
            {subtitle}
        </p>}
        {children}
    </section>;
}
export function Field({ label, children }: {
    label: string;
    children: ReactNode;
}) {
    return <label className="field">
        <span>
            {label}
        </span>
        {children}
    </label>;
}
export function useAction(onUnauthorized?: () => void) {
    const [busy, setBusy] = useState(false),
        [error, setError] = useState(''),
        [notice, setNotice] = useState('');
    async function run(fn: () => Promise<void>) {
        setBusy(true);
        setError('');
        setNotice('');
        try {
            await fn();
        }
        catch (e) {
            setError(e instanceof Error ? e.message : String(e));
            if (e instanceof ApiError && e.status === 401)
                onUnauthorized?.();
        }
        finally {
            setBusy(false);
        }
    }
    return { busy, error, notice, setNotice, run };
}
export function Messages({ error, notice }: {
    error: string;
    notice: string;
}) {
    return <>
        {error && <div role="alert" className="message error">
            {error}
        </div>}
        {notice && <div role="status" className="message success">
            {notice}
        </div>}
    </>;
}
export function formData(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    return new FormData(e.currentTarget);
}
export const str = (f: FormData, k: string) => String(f.get(k) || '').trim();
export function Records({ rows }: {
    rows: Record<string, unknown>[];
}) {
    if (!rows.length)
        return <p className="empty">No records found.</p>;
    return <div className="records">
        {rows.map((r, i) => <details key={String(r.id || i)}>
            <summary>
                {String(r.full_name || r.question_text || r.action || r.id || `Record ${i + 1}`)}
            </summary>
            <dl>
                {Object.entries(r).filter(([k]) => k !== 'password').map(([k, v]) => <div key={k}>
                    <dt>
                        {readable(k)}
                    </dt>
                    <dd>
                        {readable(v)}
                    </dd>
                </div>)}
            </dl>
        </details>)}
    </div>;
}
