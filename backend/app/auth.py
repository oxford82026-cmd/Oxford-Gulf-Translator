import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/auth", tags=["authentication"])
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_PATH = Path(os.getenv("AUTH_DB_PATH", "/data/oxford_gulf_auth.sqlite3"))


def _secret():
    configured = os.getenv("AUTH_TOKEN_SECRET")
    if configured:
        return configured
    if DATABASE_URL:
        raise RuntimeError("AUTH_TOKEN_SECRET must be configured when DATABASE_URL is used.")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    secret_file = DB_PATH.parent / ".auth_token_secret"
    if not secret_file.exists():
        secret_file.write_text(secrets.token_urlsafe(48), encoding="utf-8")
        try:
            secret_file.chmod(0o600)
        except OSError:
            pass
    return secret_file.read_text(encoding="utf-8").strip()


TOKEN_SECRET = _secret()
bearer = HTTPBearer(auto_error=False)


@contextmanager
def _db():
    if DATABASE_URL:
        import psycopg
        conn = psycopg.connect(DATABASE_URL)
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id BIGSERIAL PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at BIGINT NOT NULL
                )
            """)
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, salt TEXT NOT NULL, password_hash TEXT NOT NULL, created_at INTEGER NOT NULL)")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def _execute(conn, sql, params=()):
    if DATABASE_URL:
        sql = sql.replace("?", "%s")
    return conn.execute(sql, params)


def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=256)


def _token(username: str) -> str:
    if not TOKEN_SECRET:
        raise HTTPException(503, "Server authentication secret is not configured.")
    payload = f"{username}:{int(time.time()) + 86400 * 7}"
    sig = hmac.new(TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return payload + ":" + sig


def require_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    if not credentials or not TOKEN_SECRET:
        raise HTTPException(401, "Please sign in.")
    try:
        username, expiry, signature = credentials.credentials.rsplit(":", 2)
        payload = f"{username}:{expiry}"
        expected = hmac.new(TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if int(expiry) < int(time.time()) or not hmac.compare_digest(signature, expected):
            raise ValueError()
        with _db() as conn:
            found = _execute(conn, "SELECT 1 FROM users WHERE username=?", (username,)).fetchone()
        if not found:
            raise ValueError()
        return username
    except Exception:
        raise HTTPException(401, "Session expired. Please sign in again.")


@router.get("/status")
def auth_status():
    with _db() as conn:
        count = _execute(conn, "SELECT COUNT(*) FROM users").fetchone()[0]
    return {"setup_required": count == 0}


@router.post("/setup")
def setup(data: Credentials):
    with _db() as conn:
        if _execute(conn, "SELECT COUNT(*) FROM users").fetchone()[0]:
            raise HTTPException(409, "The first account has already been created.")
        salt = secrets.token_bytes(16)
        _execute(conn, "INSERT INTO users(username,salt,password_hash,created_at) VALUES(?,?,?,?)",
                 (data.username, salt.hex(), _hash(data.password, salt), int(time.time())))
    return {"access_token": _token(data.username), "token_type": "bearer"}


@router.post("/login")
def login(data: Credentials):
    with _db() as conn:
        row = _execute(conn, "SELECT salt,password_hash FROM users WHERE username=?", (data.username,)).fetchone()
    if not row or not hmac.compare_digest(_hash(data.password, bytes.fromhex(row[0])), row[1]):
        raise HTTPException(401, "Incorrect username or password.")
    return {"access_token": _token(data.username), "token_type": "bearer"}
