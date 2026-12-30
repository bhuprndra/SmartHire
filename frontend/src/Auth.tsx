import { useState } from 'react';
import { request } from './api';
import type { Session } from './api';
import { Field, Messages, useAction, formData, str } from './ui';
export default function Auth({ onLogin }: {
    onLogin: (s: Session) => void;
}) {
    const [register, setRegister] = useState(false);
    const a = useAction();
    return <main className="auth-layout">
        <section className="intro">
            <span className="eyebrow">RECRUITMENT WORKSPACE</span>
            <h1>Better hiring.<br />Every stage connected.</h1>
            <p>Manage applications, technical assessments and interviews in one secure workspace.</p>
            <div className="intro-steps">
                <span>01 / Apply & screen</span>
                <span>02 / Assess & review</span>
                <span>03 / Interview & decide</span>
            </div>
        </section>
        <section className="panel auth-panel">
            <span className="eyebrow">SMART HIRE PORTAL</span>
            <h2>
                {register ? 'Create candidate account' : 'Welcome back'}
            </h2>
            <p className="muted">
                {register ? 'Register to apply for open positions.' : 'Sign in with your candidate, admin or interviewer account.'}
            </p>
            <Messages {...a} />
            <form
                key={String(register)}
                onSubmit={e => {
                    const f = formData(e);
                    void a.run(async () => {
                        if (register) {
                            await request('/api/auth/register', undefined, 'POST', { name: str(f, 'name'), phone: str(f, 'phone'), email: str(f, 'email'), password: String(f.get('password')), confirm_password: String(f.get('confirm')) });
                            setRegister(false);
                            a.setNotice('Account created. Sign in using your email.');
                        }
                        else {
                            const s = await request<Session>('/login', undefined, 'POST', { username: str(f, 'username'), password: String(f.get('password')) });
                            onLogin(s);
                        }
                    });
                }}
            >
                {register
                    ? <>
                        <Field label="Full name">
                            <input name="name" required />
                        </Field>
                        <Field label="Phone">
                            <input
                                name="phone"
                                type="tel"
                                required
                            />
                        </Field>
                        <Field label="Email">
                            <input
                                name="email"
                                type="email"
                                required
                            />
                        </Field>
                    </>
                    : <Field label="Username or registered email">
                        <input
                            name="username"
                            autoComplete="username"
                            required
                        />
                    </Field>}
                <Field label="Password">
                    <input
                        name="password"
                        type="password"
                        autoComplete={register ? 'new-password' : 'current-password'}
                        minLength={register ? 8 : 1}
                        required
                    />
                </Field>
                {register && <Field label="Confirm password">
                    <input
                        name="confirm"
                        type="password"
                        autoComplete="new-password"
                        required
                        minLength={8}
                    />
                </Field>}
                <button disabled={a.busy} className="primary full">
                    {a.busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}
                </button>
            </form>
            <button className="link" onClick={() => setRegister(!register)}>
                {register ? 'Already registered? Sign in' : 'New candidate? Create account'}
            </button>
        </section>
    </main>;
}
