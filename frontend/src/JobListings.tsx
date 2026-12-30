import { useState } from 'react';
import type { Job } from './types';
import './JobListings.css';
const experience = (j: Job) => j.experience_years ? `${j.experience_years}+ years` : 'Entry level / no minimum';
const metadata = (j: Job, name: string) => (j.summary || '').split('\n').find(line => line.startsWith(name + ': '))?.slice(name.length + 2);
const sample = (j: Job) => j.id.startsWith('sample-') || j.id.startsWith('demo-');
const overview = (j: Job) => (j.summary || '').split('\n\n')[0] || 'View requirements and apply with your relevant experience.';
const headings = new Set(['Job details', 'Key responsibilities', 'Qualifications', 'Hiring process', 'How to apply']);
export function JobDetails({ job }: {
    job: Job;
}) {
    return <div className="listing-detail">

        {sample(job) && <span className="listing-demo">Sample vacancy · demonstration only</span>}

        <div className="listing-facts">

            <div>
                <small>Location</small>
                <strong>
                    {job.location || 'Not specified'}
                </strong>
            </div>

            <div>
                <small>Minimum experience</small>
                <strong>
                    {experience(job)}
                </strong>
            </div>

            {metadata(job, 'Employment') && <div>
                <small>Employment</small>
                <strong>
                    {metadata(job, 'Employment')}
                </strong>
            </div>}

            {metadata(job, 'Illustrative compensation') && <div>
                <small>Illustrative compensation</small>
                <strong>
                    {metadata(job, 'Illustrative compensation')}
                </strong>
            </div>}

        </div>

        {(job.summary || '').split('\n\n').filter(Boolean).map((section, i) => {
            const lines = section.split('\n');
            if (headings.has(lines[0]))
                return <section key={i}>
                    <h3>
                        {lines[0]}
                    </h3>
                    {lines.slice(1).every(l => l.startsWith('• '))
                        ? <ul>
                            {lines.slice(1).map((l, n) => <li key={n}>
                                {l.slice(2)}
                            </li>)}
                        </ul>
                        : <p className="listing-copy">
                            {lines.slice(1).join('\n')}
                        </p>}
                </section>;
            return <p className="listing-copy" key={i}>
                {section}
            </p>;
        })}

        <h3>Required skills</h3>
        <div className="tags">
            {job.must_have.map((x, i) => <span key={i}>
                {x}
            </span>)}
        </div>

        {!!job.nice_to_have.length && <>
            <h3>Preferred skills</h3>
            <div className="tags">
                {job.nice_to_have.map((x, i) => <span key={i}>
                    {x}
                </span>)}
            </div>
        </>}

        <h3>Education</h3>
        <p>
            {job.education || 'Not specified'}
        </p>

    </div>;
}
export function JobListings({ jobs, appliedIds, busy, onSelect }: {
    jobs: Job[];
    appliedIds: string[];
    busy: boolean;
    onSelect: (id: string) => void;
}) {
    const [query, setQuery] = useState(''),
        [kind, setKind] = useState('all'),
        [level, setLevel] = useState('all');
    const visible = jobs.filter(j => {
        const employment = metadata(j, 'Employment')?.toLowerCase() || '';
        return `${j.title} ${j.location} ${j.must_have.join(' ')} ${j.nice_to_have.join(' ')} ${metadata(j, 'Team') || ''}`.toLowerCase().includes(query.trim().toLowerCase()) &&
            (kind === 'all' || employment.includes(kind)) && (level === 'all' || (level === 'entry' ? j.experience_years === 0 : j.experience_years > 0));
    });
    return <>
        <div className="listing-toolbar">
            <label>Search jobs<input
                value={query}
                onChange={e => setQuery(e.target.value)}
                placeholder="Role, location or skill"
            /></label>
            <label>Employment<select value={kind} onChange={e => setKind(e.target.value)}>
                <option value="all">All types</option>
                <option value="internship">Internship</option>
                <option value="full-time">Full-time</option>
            </select></label>
            <label>Experience<select value={level} onChange={e => setLevel(e.target.value)}>
                <option value="all">All levels</option>
                <option value="entry">Entry level</option>
                <option value="experienced">Experienced</option>
            </select></label>
        </div>

        <p className="muted" aria-live="polite">{visible.length} of {jobs.length} open positions · Sample vacancies are for demonstration only.</p>

        <div className="listing-grid">
            {visible.map(j => {
                const applied = appliedIds.includes(j.id);
                return <article className="panel listing-card" key={j.id}>

                    <div className="listing-card-head">
                        <div className="listing-mark" aria-hidden="true">
                            {j.title.trim()[0]?.toUpperCase() || 'J'}
                        </div>
                        <div>
                            {sample(j) && <span className="listing-demo">Sample vacancy</span>}
                            <h2>
                                {j.title}
                            </h2>
                            <p className="muted">
                                {metadata(j, 'Team') || 'Open position'}
                            </p>
                        </div>
                    </div>

                    <div className="listing-mini">
                        <span>
                            {j.location || 'Location not specified'}
                        </span>
                        <span>
                            {experience(j)}
                        </span>
                        {metadata(j, 'Employment') && <span>
                            {metadata(j, 'Employment')}
                        </span>}
                    </div>

                    <p className="listing-overview">
                        {overview(j)}
                    </p>
                    <div className="tags">
                        {j.must_have.map((x, i) => <span key={i}>
                            {x}
                        </span>)}
                    </div>

                    <div className="listing-footer">
                        <div>
                            {metadata(j, 'Illustrative compensation') && <>
                                <small>Illustrative compensation</small>
                                <strong>
                                    {metadata(j, 'Illustrative compensation')}
                                </strong>
                            </>}
                        </div>
                        <button
                            className="primary"
                            disabled={busy}
                            onClick={() => onSelect(j.id)}
                        >
                            {applied ? 'View job · Applied' : 'View job & apply'}
                        </button>
                    </div>

                </article>;
            })}
        </div>
        {!visible.length && <p className="empty">No matching jobs. Try a different search or filter.</p>}
    </>;
}
