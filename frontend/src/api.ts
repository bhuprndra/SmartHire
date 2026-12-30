export type Role = 'candidate' | 'admin' | 'interviewer';
export type Session = {
    username: string;
    role: Role;
    access_token: string;
};
export const API = (import.meta.env.VITE_API_BASE_URL === 'same-origin' ? '' : (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000')).replace(/\/$/, '');
export class ApiError extends Error {
    status: number;
    constructor(status: number, message: string) {
        super(message);
        this.status = status;
    }
}
export async function request<T>(path: string, token?: string, method = 'GET', body?: unknown): Promise<T> {
    let response: Response;
    try {
        response = await fetch(API + path, { method, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body !== undefined && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}) }, body: body === undefined ? undefined : body instanceof FormData ? body : JSON.stringify(body) });
    }
    catch {
        throw new ApiError(0, 'Cannot reach the backend. Check that FastAPI is running and VITE_API_BASE_URL is correct.');
    }
    const data = await response.json().catch(() => null);
    if (!response.ok) {
        const d = data?.detail;
        throw new ApiError(response.status, typeof d === 'string' ? d : Array.isArray(d) ? d.map(x => `${x.loc?.join('.')}: ${x.msg}`).join('; ') : `Request failed (${response.status})`);
    }
    return data as T;
}
export function loadSession(): Session | null {
    try {
        const s = JSON.parse(sessionStorage.getItem('smarthire-session') || 'null');
        return s && typeof s.username === 'string' && typeof s.access_token === 'string' && ['candidate', 'admin', 'interviewer'].includes(s.role) ? s : null;
    }
    catch {
        return null;
    }
}
export const enc = encodeURIComponent;
export async function downloadResume(path: string, token: string) {
    const r = await fetch(API + path, { headers: { Authorization: `Bearer ${token}` } });
    if (!r.ok)
        throw new ApiError(r.status, r.status === 404 ? 'No original PDF stored for this application.' : `Download failed (${r.status})`);
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement('a');
    a.href = url;
    a.download = 'resume.pdf';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}
