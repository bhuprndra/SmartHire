export function MeetJoin({ url, label = 'Join Google Meet' }: {
    url?: string | null;
    label?: string;
}) {
    return url && /^https:\/\/meet\.google\.com\/[a-z]{3}-[a-z]{4}-[a-z]{3}$/.test(url)
        ? <p>
            <a
                className="meet-join"
                href={url}
                target="_blank"
                rel="noopener noreferrer"
            >{label} ↗</a>
        </p>
        : <p className="muted">Meeting link not yet added by admin. Refresh for updates.</p>;
}
export function MeetInput({ value, required = false }: {
    value?: string | null;
    required?: boolean;
}) {
    return <>
        <p>
            <a
                href="https://meet.google.com/"
                target="_blank"
                rel="noopener noreferrer"
            >Create a meeting in Google Meet ↗</a>
        </p>
        <input
            name="meet_url"
            type="url"
            placeholder="https://meet.google.com/abc-defg-hij"
            defaultValue={value || ''}
            required={required}
        />
        <small className="muted">Choose a meeting for later, then paste its link here.</small>
    </>;
}
