import {useState} from 'react';
import type {Job} from './types';
import './JobListings.css';

const experience = (j:Job) => j.experience_years ? `${j.experience_years}+ years` : 'Entry level';
const metadata = (j:Job, name:string) => (j.summary || '').split('\n').find(line=>line.startsWith(name+': '))?.slice(name.length+2);
const sample = (j:Job) => j.id.startsWith('sample-') || j.id.startsWith('demo-');
const overview = (j:Job) => (j.summary || '').split('\n\n')[0] || 'View requirements and apply with your relevant experience.';
const headings = new Set(['Job details','Key responsibilities','Qualifications','Hiring process','How to apply']);

const PinIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>
  </svg>
);

const BriefcaseIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <rect x="2" y="7" width="20" height="14" rx="2" ry="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>
  </svg>
);

const CalendarIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>
  </svg>
);

export function JobDetails({job}:{job:Job}) {
  return <div className="listing-detail">
    {sample(job)&&<span className="listing-demo">Sample vacancy · demonstration only</span>}
    <div className="listing-facts">
      <div><small>Location</small><strong>{job.location||'Not specified'}</strong></div>
      <div><small>Minimum experience</small><strong>{experience(job)}</strong></div>
      {metadata(job,'Employment')&&<div><small>Employment</small><strong>{metadata(job,'Employment')}</strong></div>}
      {metadata(job,'Illustrative compensation')&&<div><small>Illustrative compensation</small><strong>{metadata(job,'Illustrative compensation')}</strong></div>}
    </div>
    {(job.summary||'').split('\n\n').filter(Boolean).map((section,i)=>{
      const lines=section.split('\n');
      if(headings.has(lines[0])) return <section key={i}><h3>{lines[0]}</h3>{lines.slice(1).every(l=>l.startsWith('• '))?<ul>{lines.slice(1).map((l,n)=><li key={n}>{l.slice(2)}</li>)}</ul>:<p className="listing-copy">{lines.slice(1).join('\n')}</p>}</section>;
      return <p className="listing-copy" key={i}>{section}</p>;
    })}
    <h3>Required skills</h3><div className="tags">{job.must_have.map((x,i)=><span key={i}>{x}</span>)}</div>
    {!!job.nice_to_have.length&&<><h3>Preferred skills</h3><div className="tags">{job.nice_to_have.map((x,i)=><span key={i}>{x}</span>)}</div></>}
    <h3>Education</h3><p>{job.education||'Not specified'}</p>
  </div>;
}

export function JobListings({jobs,appliedIds,busy,onSelect}:{jobs:Job[];appliedIds:string[];busy:boolean;onSelect:(id:string)=>void}){
  const [query,setQuery]=useState(''),[kind,setKind]=useState('all'),[level,setLevel]=useState('all');
  const [expandedIds,setExpandedIds]=useState<Record<string,boolean>>({});

  const toggleExpand = (id:string) => setExpandedIds(prev=>({...prev,[id]:!prev[id]}));

  const visible=jobs.filter(j=>{
    const employment=metadata(j,'Employment')?.toLowerCase()||'';
    return `${j.title} ${j.location} ${j.must_have.join(' ')} ${j.nice_to_have.join(' ')} ${metadata(j,'Team')||''}`.toLowerCase().includes(query.trim().toLowerCase()) &&
      (kind==='all'||employment.includes(kind))&&(level==='all'||(level==='entry'?j.experience_years===0:j.experience_years>0));
  });

  return <>
    <div className="listing-toolbar">
      <label>Search jobs<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Role, location or skill"/></label>
      <label>Employment<select value={kind} onChange={e=>setKind(e.target.value)}><option value="all">All types</option><option value="internship">Internship</option><option value="full-time">Full-time</option></select></label>
      <label>Experience<select value={level} onChange={e=>setLevel(e.target.value)}><option value="all">All levels</option><option value="entry">Entry level</option><option value="experienced">Experienced</option></select></label>
    </div>
    <p className="muted" aria-live="polite">{visible.length} of {jobs.length} open positions · Sample vacancies are for demonstration only.</p>
    <div className="listing-grid">
      {visible.map(j=>{
        const applied=appliedIds.includes(j.id);
        const expanded=!!expandedIds[j.id];
        const comp=metadata(j,'Illustrative compensation')||metadata(j,'Illustrative stipend');
        const sections=(j.summary||'').split('\n\n').slice(1).filter(s=>s && !s.startsWith('Job details\n'));
        return (
          <article className="panel listing-card" key={j.id}>
            <div className="listing-card-head">
              <div className="listing-mark" aria-hidden="true">{j.title.trim()[0]?.toUpperCase()||'J'}</div>
              <div className="listing-head-text">
                {sample(j)&&<span className="listing-demo">Sample vacancy</span>}
                <h2>{j.title}</h2>
                <p className="listing-team">{metadata(j,'Team')||'Open position'}</p>
              </div>
            </div>

            <div className="listing-mini">
              <span><PinIcon/> {j.location||'Location not specified'}</span>
              <span><BriefcaseIcon/> {experience(j)}</span>
              {metadata(j,'Employment')&&<span><CalendarIcon/> {metadata(j,'Employment')}</span>}
            </div>

            <p className="listing-overview">{overview(j)}</p>

            <div className="tags">{j.must_have.map((x,i)=><span key={i}>{x}</span>)}</div>

            {expanded && (
              <div className="listing-expanded">
                <hr className="listing-divider"/>
                {comp && (
                  <div className="listing-comp">
                    <small>Illustrative stipend</small>
                    <strong>{comp}</strong>
                  </div>
                )}
                {sections.map((section,i)=>{
                  const lines=section.split('\n');
                  if(headings.has(lines[0])) {
                    return (
                      <section key={i} className="listing-section">
                        <h3>{lines[0]}</h3>
                        {lines.slice(1).every(l=>l.startsWith('• '))
                          ? <ul>{lines.slice(1).map((l,n)=><li key={n}>{l.slice(2)}</li>)}</ul>
                          : <p className="listing-copy">{lines.slice(1).join('\n')}</p>}
                      </section>
                    );
                  }
                  return <p className="listing-copy" key={i}>{section}</p>;
                })}
                {!!j.nice_to_have.length && (
                  <section className="listing-section">
                    <h3>Preferred skills</h3>
                    <p className="listing-copy">{j.nice_to_have.join(', ')}.</p>
                  </section>
                )}
                <div className="listing-apply-row">
                  <button className="listing-apply-btn" disabled={busy} onClick={()=>onSelect(j.id)}>
                    {applied ? 'View application · Applied' : 'Apply for this role'}
                  </button>
                </div>
              </div>
            )}

            <button type="button" className="listing-toggle-btn" onClick={()=>toggleExpand(j.id)}>
              {expanded ? 'Hide job description' : 'View job description'}
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" style={{transform: expanded ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s'}} aria-hidden="true">
                <polyline points="6 9 12 15 18 9"/>
              </svg>
            </button>
          </article>
        );
      })}
    </div>
    {!visible.length&&<p className="empty">No matching jobs. Try a different search or filter.</p>}
  </>;
}
