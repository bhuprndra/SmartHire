import sqlite3
import asyncio
import logging
from .notifications import deliver_pending
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.security import verify_password, create_access_token
from app.database import get_request_db, initialize_database
from app.candidate_routes import router as candidate_router
from app.auth_routes import router as auth_router
from app.auth_dependencies import require_admin

@asynccontextmanager
async def lifespan(app):
    initialize_database()
    async def notification_worker():
        while True:
            try:
                await asyncio.to_thread(deliver_pending)
            except Exception:
                logging.getLogger(__name__).warning('Notification worker failed; will retry')
            await asyncio.sleep(30)

    worker = asyncio.create_task(notification_worker())
    try:
        yield
    finally:
        worker.cancel()
        try:
            await worker
        except asyncio.CancelledError:
            pass

app = FastAPI(
    title="SmartHire API",
    description="AI-Powered Screening & Interview Tracking Portal",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    username: str
    password: str


@app.get("/")
def root():
    return {"message": "SmartHire API is running", "status": "ok"}


@app.get("/health")
def health(db: sqlite3.Connection = Depends(get_request_db)):
    db.execute("SELECT 1").fetchone()
    return {"status": "healthy", "database": "connected"}


# Admin-only debug endpoints; remove before production deployment.
@app.get("/debug/candidates", dependencies=[Depends(require_admin)])
def debug_candidates(db: sqlite3.Connection = Depends(get_request_db)):
    rows = db.execute("""
        SELECT id, user_id, full_name, email, experience_years, education
        FROM candidates
        ORDER BY user_id
    """).fetchall()
    return [dict(row) for row in rows]


@app.get("/debug/users", dependencies=[Depends(require_admin)])
def debug_users(db: sqlite3.Connection = Depends(get_request_db)):
    rows = db.execute("""
        SELECT username, role FROM users ORDER BY username
    """).fetchall()
    return [dict(row) for row in rows]


@app.get("/debug/candidate/{username}", dependencies=[Depends(require_admin)])
def debug_candidate(username: str, db: sqlite3.Connection = Depends(get_request_db)):
    row = db.execute("""
        SELECT c.id, c.user_id, c.full_name, c.email,
               c.experience_years, c.education, c.resume
        FROM candidates c
        WHERE LOWER(TRIM(c.user_id)) = LOWER(TRIM(?))
    """, (username,)).fetchone()
    if not row:
        return {"found": False, "username": username}
    return {"found": True, "candidate": dict(row)}


# Preserve the existing frontend login endpoint for all roles.
@app.post("/login")
def login(request: LoginRequest, db: sqlite3.Connection = Depends(get_request_db)):
    username = request.username.strip()
    if not username or not request.password:
        raise HTTPException(status_code=400, detail="Username and password are required.")
    user = db.execute("""
        SELECT username, password, role FROM users
        WHERE LOWER(TRIM(username)) = LOWER(TRIM(?))
           OR username IN (SELECT user_id FROM candidates WHERE LOWER(TRIM(email))=LOWER(TRIM(?)))
        ORDER BY CASE WHEN LOWER(TRIM(username))=LOWER(TRIM(?)) THEN 0 ELSE 1 END
        LIMIT 1
    """, (username, username, username)).fetchone()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    stored_password = user["password"]
    # Only accept Argon2 password hashes.
    password_valid = (
        stored_password.startswith("$argon2")
        and verify_password(request.password, stored_password)
    )

    if not password_valid:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    token = create_access_token(
        username=user["username"],
        role=user["role"]
    )

    return {
        "message": "Login successful",
        "username": user["username"],
        "role": user["role"],
        "access_token": token,
        "token": token,
        "token_type": "bearer"
    }


app.include_router(auth_router)
app.include_router(candidate_router)
from app.job_routes import router as job_router
from app.admin_routes import admin, interviewer
app.include_router(job_router)
app.include_router(admin)
app.include_router(interviewer)
from .advanced_routes import router as advanced_router
app.include_router(advanced_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
