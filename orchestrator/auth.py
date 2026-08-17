import os
import time

import bcrypt
import jwt
from fastapi import Header, HTTPException

from db import get_connection

JWT_SECRET = os.environ.get("JARVIS_JWT_SECRET")
if not JWT_SECRET:
    raise RuntimeError(
        "JARVIS_JWT_SECRET is not set. Generate one (e.g. `python -c \"import secrets; "
        "print(secrets.token_hex(32))\"`) and set it in the environment before starting the server."
    )

TOKEN_TTL_SECONDS = 60 * 60 * 4  # 4 hours


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_token(username: str) -> str:
    payload = {"sub": username, "exp": int(time.time()) + TOKEN_TTL_SECONDS}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def has_account() -> bool:
    conn = get_connection()
    row = conn.execute("SELECT 1 FROM users LIMIT 1").fetchone()
    conn.close()
    return row is not None


def register_first_account(username: str, password: str) -> str | None:
    """Creates the single dashboard login. Only succeeds if no account exists
    yet — this is a single-user app, so there's no open signup once it's
    configured. Returns a session token on success, None if an account
    already exists."""
    if has_account():
        return None
    conn = get_connection()
    conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, hash_password(password)),
    )
    conn.commit()
    conn.close()
    return create_token(username)


def authenticate(username: str, password: str) -> str | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT password_hash FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    if row is None or not verify_password(password, row["password_hash"]):
        return None
    return create_token(username)


def require_auth(authorization: str = Header(default="")) -> str:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload["sub"]
