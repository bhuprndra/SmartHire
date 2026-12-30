import { useState } from 'react';
import { loadSession } from './api';
import type { Session } from './api';
import Auth from './Auth';
import Candidate from './Candidate';
import Admin from './Admin';
import Interviewer from './Interviewer';
import './App.css';
export default function App() {
    const [session, setSession] = useState<Session | null>(loadSession);
    function login(s: Session) {
        try {
            sessionStorage.setItem('smarthire-session', JSON.stringify(s));
        }
        catch { /* Private browsing may block storage. */ }
        setSession(s);
    }
    function logout() {
        try {
            sessionStorage.removeItem('smarthire-session');
        }
        catch { /* Still clear the in-memory session. */ }
        setSession(null);
    }
    return <div className="app">
        <header className="topbar">
            <div className="brand">
                <span className="brand-mark">S</span>
                <span>Smart<span className="accent">Hire</span><small>RECRUITMENT PORTAL</small></span>
            </div>
            {session
                ? <div className="account">
                    <span className="avatar" aria-hidden="true">
                        {session.username.slice(0, 1).toUpperCase()}
                    </span>
                    <div>
                        <strong>
                            {session.username}
                        </strong>
                        <small>
                            {session.role}
                        </small>
                    </div>
                    <button onClick={logout}>Sign out</button>
                </div>
                : <span className="muted">Recruitment management</span>}
        </header>
        {session
            ? <main className="workspace" key={session.username}>
                {session.role === 'candidate'
                    ? <Candidate session={session} logout={logout} />
                    : session.role === 'admin' ? <Admin session={session} logout={logout} /> : <Interviewer session={session} logout={logout} />}
            </main>
            : <Auth onLogin={login} />}
        <footer>SmartHire · Recruitment and assessment management</footer>
    </div>;
}
