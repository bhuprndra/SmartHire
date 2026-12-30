import os
from pathlib import Path
from datetime import datetime, timedelta, timezone
import jwt
from dotenv import load_dotenv
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
load_dotenv(Path(__file__).resolve().parents[1] / '.env')
SECRET_KEY = os.getenv('JWT_SECRET_KEY', '')
ALGORITHM = os.getenv('JWT_ALGORITHM', 'HS256')
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRE_MINUTES', '60'))
if len(SECRET_KEY) < 32 or ALGORITHM != 'HS256' or ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise RuntimeError('Configure JWT_SECRET_KEY (at least 32 characters), HS256 and positive expiry')
password_hasher = PasswordHasher()

def hash_password(password):
    return password_hasher.hash(password)

def verify_password(plain_password, hashed_password):
    try:
        return password_hasher.verify(hashed_password, plain_password)
    except (VerificationError, InvalidHashError):
        return False

def create_access_token(username, role):
    now = datetime.now(timezone.utc)
    return jwt.encode({'sub': username, 'role': role, 'iat': now, 'exp': now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)}, SECRET_KEY, algorithm=ALGORITHM)

def decode_access_token(token):
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={'require': ['sub', 'role', 'iat', 'exp']})
