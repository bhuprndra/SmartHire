import sqlite3
import uuid
import re

from fastapi import APIRouter, HTTPException, Depends

from .database import get_request_db
from .security import hash_password, verify_password, create_access_token

from .schemas import (
    RegisterRequest,
    LoginRequest
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# ============================================================
# REGISTER CANDIDATE
# ============================================================

@router.post("/register")
def register_candidate(
    request: RegisterRequest,
    db: sqlite3.Connection = Depends(get_request_db)
):


    # --------------------------------------------------------
    # Validate password
    # --------------------------------------------------------

    if request.password != request.confirm_password:

        raise HTTPException(
            status_code=400,
            detail="Passwords do not match"
        )


    # --------------------------------------------------------
    # Clean values
    # --------------------------------------------------------

    name = request.name.strip()

    phone = request.phone.strip()

    email = request.email.strip().lower()


    if not name:

        raise HTTPException(
            status_code=400,
            detail="Name is required"
        )


    if not phone:

        raise HTTPException(
            status_code=400,
            detail="Phone number is required"
        )


    if not email:

        raise HTTPException(
            status_code=400,
            detail="Email is required"
        )


    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(400, "Invalid email address")

    if len(request.password) < 8 or len(request.password) > 256:
        raise HTTPException(400, "Password must contain 8 to 256 characters")

    if not request.password:

        raise HTTPException(
            status_code=400,
            detail="Password is required"
        )


    # --------------------------------------------------------
    # Check existing email
    # --------------------------------------------------------

    db.execute("BEGIN IMMEDIATE")
    existing = db.execute("""
        SELECT username

        FROM users

        WHERE LOWER(username) = ? OR LOWER(username) IN (SELECT LOWER(user_id) FROM candidates WHERE LOWER(email)=?)

    """, (
        email, email,
    )).fetchone()


    if existing:

        raise HTTPException(
            status_code=400,
            detail="An account with this email already exists"
        )


    # --------------------------------------------------------
    # Create username
    # --------------------------------------------------------

    username = email


    # --------------------------------------------------------
    # Candidate ID
    # --------------------------------------------------------

    candidate_id = "candidate-" + str(uuid.uuid4())


    # --------------------------------------------------------
    # Create user
    # --------------------------------------------------------

    db.execute("""
        INSERT INTO users
        (
            username,
            password,
            role
        )

        VALUES (?, ?, ?)

    """, (

        username,

        hash_password(request.password),

        "candidate"

    ))


    # --------------------------------------------------------
    # Create candidate
    # --------------------------------------------------------

    db.execute("""
        INSERT INTO candidates
        (
            id,
            user_id,
            full_name,
            email,
            phone,
            experience_years,
            education,
            location,
            profile_type,
            resume
        )

        VALUES (
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?
        )

    """, (

        candidate_id,

        username,

        name,

        email,

        phone,

        0,

        "",

        "",

        "new_candidate",

        ""

    ))


    db.commit()


    return {

        "success": True,

        "message":
            "Registration successful",

        "username":
            username

    }


# ============================================================
# LOGIN
# ============================================================

@router.post("/login")
def login_candidate(
    request: LoginRequest,
    db: sqlite3.Connection = Depends(get_request_db)
):


    email = (
        request.email
        .strip()
        .lower()
    )


    # --------------------------------------------------------
    # Find user
    # --------------------------------------------------------

    user = db.execute("""
        SELECT
            username,
            password,
            role

        FROM users

        WHERE LOWER(username) = ? OR username IN (SELECT user_id FROM candidates WHERE LOWER(email)=?)

    """, (
        email, email,
    )).fetchone()


    if not user:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )


    # --------------------------------------------------------
    # Password
    # --------------------------------------------------------

    stored_password = user["password"]

    # Only accept Argon2 password hashes.
    password_valid = (
        stored_password.startswith("$argon2")
        and verify_password(request.password, stored_password)
    )

    if not password_valid:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )


    # --------------------------------------------------------
    # Only candidate login here
    # --------------------------------------------------------

    if user["role"] != "candidate":

        raise HTTPException(
            status_code=403,
            detail="This login is for candidates"
        )


    # --------------------------------------------------------
    # Candidate
    # --------------------------------------------------------

    candidate = db.execute("""
        SELECT
            full_name

        FROM candidates

        WHERE user_id = ?

    """, (
        user["username"],
    )).fetchone()


    token = create_access_token(
        username=user["username"],
        role=user["role"]
    )

    return {

        "access_token": token,
        "token_type": "bearer",
        "token": token,

        "success": True,

        "username":
            user["username"],

        "name":
            candidate["full_name"]
            if candidate
            else "",

        "role":
            user["role"]

    }
