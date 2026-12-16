from pydantic import BaseModel, Field
from typing import Optional


# ============================================================
# REGISTER
# ============================================================

class RegisterRequest(BaseModel):

    name: str

    phone: str

    email: str

    password: str

    confirm_password: str


# ============================================================
# LOGIN
# ============================================================

class LoginRequest(BaseModel):

    email: str

    password: str


# ============================================================
# ASSESSMENT ANSWER
# ============================================================

class AnswerSubmission(BaseModel):

    question_id: str

    answer_text: str = Field(max_length=20000)

    time_taken_seconds: Optional[int] = Field(default=None, ge=0)

    tab_switch_count: int = Field(default=0, ge=0)

    paste_count: int = Field(default=0, ge=0)

    copy_question_count: int = Field(default=0, ge=0)