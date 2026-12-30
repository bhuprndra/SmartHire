"""Transactional notification outbox and SMTP delivery worker."""
import logging
import os
import smtplib
import ssl
import uuid
from email.message import EmailMessage

log = logging.getLogger(__name__)


def enqueue_status(db, application_id, status):
    row = db.execute('''SELECT c.email, j.title FROM applications a
        JOIN candidates c ON c.id=a.candidate_id
        JOIN job_descriptions j ON j.id=a.job_id WHERE a.id=?''', (application_id,)).fetchone()
    if not row or not row['email'] or row['email'].endswith('.invalid'):
        return
    body = f"Your application for {row['title']} is now {status.replace('_', ' ').lower()}. Sign in to SmartHire for details."
    if status == 'INTERVIEW_SCHEDULED':
        interview = db.execute('SELECT scheduled_date,scheduled_time,meet_url FROM interviews WHERE application_id=?', (application_id,)).fetchone()
        if interview:
            body += f"\nInterview: {interview['scheduled_date']} {interview['scheduled_time']} UTC."
            if interview['meet_url']:
                body += f"\nMeeting: {interview['meet_url']}"
    db.execute('''INSERT INTO notification_outbox (id,recipient,subject,body)
        VALUES (?,?,?,?)''', (str(uuid.uuid4()), row['email'], 'SmartHire application update', body))


def deliver_pending():
    host = os.getenv('SMTP_HOST')
    sender = os.getenv('SMTP_FROM')
    if not host or not sender:
        return 0
    from .database import create_connection
    db = create_connection()
    sent = 0
    try:
        # Hold the transaction lock for one message only; a crash may cause a retry.
        for _ in range(10):
            db.execute('BEGIN IMMEDIATE')
            row = db.execute("SELECT * FROM notification_outbox WHERE status='PENDING' AND attempts<3 ORDER BY created_at LIMIT 1").fetchone()
            if not row:
                db.commit()
                break
            try:
                msg = EmailMessage()
                msg['From'], msg['To'], msg['Subject'] = sender, row['recipient'], row['subject']
                msg['Message-ID'] = f"<{row['id']}@smarthire.local>"
                msg.set_content(row['body'])
                port = int(os.getenv('SMTP_PORT', '587'))
                with smtplib.SMTP(host, port, timeout=8) as smtp:
                    smtp.starttls(context=ssl.create_default_context())
                    if os.getenv('SMTP_USERNAME'):
                        smtp.login(os.environ['SMTP_USERNAME'], os.environ['SMTP_PASSWORD'])
                    smtp.send_message(msg)
                db.execute("UPDATE notification_outbox SET status='SENT',attempts=attempts+1,last_error=NULL WHERE id=?", (row['id'],))
                sent += 1
            except Exception as error:
                db.execute(
                    "UPDATE notification_outbox SET attempts=attempts+1,status=CASE WHEN attempts>=2 THEN 'FAILED' ELSE 'PENDING' END,last_error=? WHERE id=?",
                     (type(error).__name__, row['id'])
                )
                db.commit()
                break
            db.commit()
    finally:
        db.close()
    return sent
