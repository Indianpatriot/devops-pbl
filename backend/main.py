"""
Notes Platform — Backend API (FastAPI + PostgreSQL)
Full CRUD endpoints:
  GET    /api/health        → liveness check
  GET    /api/ready         → readiness check (DB reachable)
  GET    /api/notes         → list all notes
  POST   /api/notes         → create a note  {"text": "..."}
  PUT    /api/notes/{id}    → update a note  {"text": "..."}
  DELETE /api/notes/{id}    → delete a note
"""

import os
import time
import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

# Allow the React frontend (served by Nginx on the same origin via Ingress) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Database configuration — all values injected as env vars by Kubernetes
# ---------------------------------------------------------------------------
DB_HOST = os.environ["DB_HOST"]           # from app-config  (ConfigMap)
DB_USER = os.environ["POSTGRES_USER"]     # from db-secret   (Secret)
DB_PASS = os.environ["POSTGRES_PASSWORD"]
DB_NAME = os.environ["POSTGRES_DB"]

DSN = f"host={DB_HOST} dbname={DB_NAME} user={DB_USER} password={DB_PASS}"


def get_conn():
    """Open and return a new psycopg3 connection."""
    return psycopg.connect(DSN)


# ---------------------------------------------------------------------------
# Startup: retry until Postgres accepts connections
# ---------------------------------------------------------------------------
def wait_for_db(retries: int = 30, delay: float = 2.0):
    for attempt in range(1, retries + 1):
        try:
            conn = get_conn()
            with conn.cursor() as cur:
                # Create the notes table once; safe to call repeatedly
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
            print(f"[startup] attempt {attempt}/{retries}: {exc}. Retrying in {delay}s…")
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database after multiple retries.")


wait_for_db()

# API version — bump to v2 for the rolling-update demo
VERSION = "v2"


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class NoteIn(BaseModel):
    text: str   # note body from the client


class NoteOut(BaseModel):
    id: int
    text: str


# ---------------------------------------------------------------------------
# Probes
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    """Liveness probe — always 200 while the process is running."""
    return {"status": "ok", "version": VERSION}


@app.get("/api/ready")
def ready():
    """Readiness probe — 200 only when the DB connection succeeds."""
    try:
        conn = get_conn()
        conn.close()
        return {"status": "ready", "version": VERSION}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"DB unavailable: {exc}")


# ---------------------------------------------------------------------------
# CRUD — Notes
# ---------------------------------------------------------------------------

@app.get("/api/notes", response_model=list[NoteOut])
def list_notes():
    """Return all notes ordered by id (oldest first)."""
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute("SELECT id, text FROM notes ORDER BY id")
        rows = cur.fetchall()
    conn.close()
    return [{"id": r[0], "text": r[1]} for r in rows]


@app.post("/api/notes", response_model=NoteOut, status_code=201)
def create_note(note: NoteIn):
    """Insert a new note and return it with its assigned id."""
    if not note.text.strip():
        raise HTTPException(status_code=400, detail="Note text cannot be empty.")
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


@app.put("/api/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: int, note: NoteIn):
    """Update the text of an existing note by id."""
    if not note.text.strip():
        raise HTTPException(status_code=400, detail="Note text cannot be empty.")
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE notes SET text = %s WHERE id = %s RETURNING id, text",
            (note.text.strip(), note_id),
        )
        row = cur.fetchone()
    conn.commit()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Note {note_id} not found.")
    return {"id": row[0], "text": row[1]}


@app.delete("/api/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    """Delete a note by id. Returns 404 if the note does not exist."""
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s RETURNING id", (note_id,))
        row = cur.fetchone()
    conn.commit()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Note {note_id} not found.")
    # 204 No Content — no body needed
