"""Accounts in Postgres: sign-up, login with limits, revocable sessions, and the `current_user` dependency."""
import functools
import hashlib
import hmac
import os
import threading
import time

import jwt
import psycopg
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel

router = APIRouter()

SECRET_ENV = "JWT_SECRET"
TOKEN_DAYS = 7
MAX_EMAIL_FAILURES = 5    # failed logins per email per window before that email is locked
MAX_IP_FAILURES = 20      # failed logins per IP per window (stops guessing across many emails)
LOCKOUT_MINUTES = 15

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS users ("
    "id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, "
    "password_hash TEXT NOT NULL, created_at TIMESTAMPTZ DEFAULT now())",
    # Bumped by "sign out everywhere"; tokens carry the version they were issued with.
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS token_version INT NOT NULL DEFAULT 0",
    "CREATE TABLE IF NOT EXISTS login_failures ("
    "id BIGSERIAL PRIMARY KEY, email TEXT NOT NULL, ip TEXT NOT NULL DEFAULT '', at TIMESTAMPTZ NOT NULL DEFAULT now())",
    "CREATE INDEX IF NOT EXISTS login_failures_email_at ON login_failures (email, at)",
    "CREATE INDEX IF NOT EXISTS login_failures_ip_at ON login_failures (ip, at)",
]

# One connection per warm function instance, reused across requests. The lock serializes queries in
# case the instance serves requests concurrently (Fluid compute); auth queries take milliseconds.
_db_conn = None
_db_lock = threading.Lock()
_schema_ready = False


def sql(query, params=()):
    """Run one statement and return its rows ([] for statements without results).

    Reconnects once if the connection was dropped (Neon closes idle connections when it scales to zero)."""
    global _db_conn, _schema_ready
    with _db_lock:
        for attempt in range(2):
            try:
                if _db_conn is None or _db_conn.closed:
                    _db_conn = psycopg.connect(
                        os.getenv("DATABASE_URL") or os.environ["POSTGRES_URL"],
                        autocommit=True, connect_timeout=10,
                        prepare_threshold=None,  # no server-side prepared statements: Neon's pooler is PgBouncer
                    )
                if not _schema_ready:
                    for stmt in SCHEMA:
                        _db_conn.execute(stmt)
                    _schema_ready = True
                cur = _db_conn.execute(query, params)
                return cur.fetchall() if cur.description else []
            except psycopg.OperationalError:
                try:
                    _db_conn.close()
                except Exception:
                    pass
                _db_conn = None
                if attempt:
                    raise


def _scrypt(pw, salt):
    return hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)


def hash_pw(pw):
    salt = os.urandom(16)
    return salt.hex() + ":" + _scrypt(pw, salt).hex()


def check_pw(pw, stored):
    salt, h = stored.split(":")
    return hmac.compare_digest(_scrypt(pw, bytes.fromhex(salt)).hex(), h)


@functools.cache
def _dummy_hash():
    """Checked against when the email is unknown, so a login takes the same time either way."""

    return hash_pw(os.urandom(16).hex())


def make_token(email, version):
    payload = {"sub": email, "ver": version, "exp": int(time.time()) + TOKEN_DAYS * 86400}
    return jwt.encode(payload, os.environ[SECRET_ENV], algorithm="HS256")


def current_user(authorization: str = Header(default="")):
    """Valid signature AND the user still exists AND the token has not been revoked."""

    try:
        claims = jwt.decode(authorization.removeprefix("Bearer "), os.environ[SECRET_ENV], algorithms=["HS256"])
        email, version = claims["sub"], claims.get("ver", 0)  # tokens issued before revocation existed count as version 0
    except Exception:
        raise HTTPException(401, "Please sign in")
    
    # Database errors are left to surface as 500s: a hiccup must not sign everyone out.
    row = sql("SELECT token_version FROM users WHERE email = %s", (email,))
    if not row or row[0][0] != version:
        raise HTTPException(401, "Your session has ended. Please sign in again")
    return email


def client_ip(request: Request):
    # Vercel overwrites X-Forwarded-For with the real client IP, so clients cannot spoof it.
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "")


class Creds(BaseModel):
    email: str
    password: str


@router.post("/api/register")
def register(c: Creds):
    email = c.email.strip().lower()
    if "@" not in email or len(c.password) < 8:
        raise HTTPException(400, "Use a valid email and a password of at least 8 characters")
    count = sql("SELECT count(*) FROM users")[0][0]
    if count > 0 and os.getenv("ALLOW_SIGNUP") != "true":
        raise HTTPException(403, "Sign-ups are closed")
    try:
        sql("INSERT INTO users (email, password_hash) VALUES (%s, %s)", (email, hash_pw(c.password)))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "That email is already registered")
    return {"token": make_token(email, 0)}


@router.post("/api/login")
def login(c: Creds, request: Request):
    email, ip = c.email.strip().lower(), client_ip(request)
    window = f"{LOCKOUT_MINUTES} minutes"
    by_email, by_ip = sql(
        "SELECT count(*) FILTER (WHERE email = %s), count(*) FILTER (WHERE ip = %s AND ip <> '') "
        "FROM login_failures WHERE at > now() - %s::interval AND (email = %s OR ip = %s)",
        (email, ip, window, email, ip),
    )[0]
    if by_email >= MAX_EMAIL_FAILURES or by_ip >= MAX_IP_FAILURES:
        raise HTTPException(429, f"Too many failed sign-in attempts. Try again in {LOCKOUT_MINUTES} minutes",
                            headers={"Retry-After": str(LOCKOUT_MINUTES * 60)})
    row = sql("SELECT password_hash, token_version FROM users WHERE email = %s", (email,))
    ok = check_pw(c.password, row[0][0] if row else _dummy_hash()) and bool(row)
    if not ok:
        sql("INSERT INTO login_failures (email, ip) VALUES (%s, %s)", (email, ip))
        sql("DELETE FROM login_failures WHERE at < now() - interval '1 day'")
        raise HTTPException(401, "Wrong email or password")
    sql("DELETE FROM login_failures WHERE email = %s", (email,))
    return {"token": make_token(email, row[0][1])}


@router.post("/api/logout-all")
def logout_all(user: str = Depends(current_user)):
    """Revoke every token issued for this account, on every device."""
    sql("UPDATE users SET token_version = token_version + 1 WHERE email = %s", (user,))
    return {"ok": True}
