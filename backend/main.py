"""
Notes Platform — Backend API (FastAPI + PostgreSQL)
Endpoints:
  GET  /api/health  → liveness check (always 200 if the process is up)
  GET  /api/ready   → readiness check (200 only when DB is reachable)
  GET  /api/notes   → list all notes
  POST /api/notes   → create a new note {"text": "..."}
"""

import os
import time
import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# ---------------------------------------------------------------------------
# Database configuration — all values come from Kubernetes Secret / ConfigMap
# ---------------------------------------------------------------------------
DB_HOST = os.environ["DB_HOST"]          # injected from app-config (ConfigMap)
DB_USER = os.environ["POSTGRES_USER"]    # injected from db-secret (Secret)
DB_PASS = os.environ["POSTGRES_PASSWORD"]
DB_NAME = os.environ["POSTGRES_DB"]

DSN = f"host={DB_HOST} dbname={DB_NAME} user={DB_USER} password={DB_PASS}"


def get_conn():
    """Open and return a new database connection."""
    return psycopg.connect(DSN)


# ---------------------------------------------------------------------------
# Startup: retry until Postgres is ready (the DB pod may still be initialising)
# ---------------------------------------------------------------------------
def wait_for_db(retries: int = 30, delay: float = 2.0):
    """Block until a DB connection succeeds or we exhaust retries."""
    for attempt in range(1, retries + 1):
        try:
            conn = get_conn()
            # Create the notes table if it does not already exist
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS notes (
                        id   SERIAL PRIMARY KEY,
                        text TEXT NOT NULL
                    )
                    """
                )
            conn.commit()
            conn.close()
            print(f"[startup] DB ready after {attempt} attempt(s).")
            return
        except Exception as exc:
            print(f"[startup] attempt {attempt}/{retries} failed: {exc}. Retrying in {delay}s…")
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database after multiple retries.")


# Run the startup check before the ASGI server starts accepting requests
wait_for_db()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------
class NoteIn(BaseModel):
    text: str   # the note body sent by the client


class NoteOut(BaseModel):
    id: int
    text: str


# ---------------------------------------------------------------------------
# API version string (used by the rolling-update demo to show which image is live)
# ---------------------------------------------------------------------------
VERSION = "v1"


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    """Liveness probe — Kubernetes restarts the pod if this returns non-2xx."""
    return {"status": "ok", "version": VERSION}


@app.get("/api/ready")
def ready():
    """
    Readiness probe — Kubernetes removes the pod from the Service endpoints
    until this returns 200, so traffic only reaches healthy pods.
    """
    try:
        conn = get_conn()
        conn.close()
        return {"status": "ready", "version": VERSION}
    except Exception as exc:
        # 503 tells Kubernetes the pod is not ready; no restart triggered
        raise HTTPException(status_code=503, detail=f"DB unavailable: {exc}")


@app.get("/api/notes", response_model=list[NoteOut])
def list_notes():
    """Return all notes from the database."""
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT id, text FROM notes ORDER BY id")
            rows = cur.fetchall()
        conn.close()
        return [{"id": row[0], "text": row[1]} for row in rows]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/notes", response_model=NoteOut, status_code=201)
def create_note(note: NoteIn):
    """Insert a new note and return it with its assigned id."""
    if not note.text.strip():
        raise HTTPException(status_code=400, detail="Note text cannot be empty.")
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO notes (text) VALUES (%s) RETURNING id, text",
                (note.text.strip(),),
            )
            row = cur.fetchone()
        conn.commit()
        conn.close()
        return {"id": row[0], "text": row[1]}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

