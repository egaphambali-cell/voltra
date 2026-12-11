"""SQLite storage for generated programs."""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "gym_ai.db"


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS programs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                profile_json TEXT NOT NULL,
                program_json TEXT NOT NULL,
                valid INTEGER NOT NULL,
                attempts INTEGER NOT NULL,
                seconds REAL NOT NULL,
                model TEXT
            )
            """
        )


def save_program(profile, program, valid, attempts, seconds, model):
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO programs (created_at, profile_json, program_json, valid, attempts, seconds, model) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.now().isoformat(timespec="seconds"),
                json.dumps(profile, ensure_ascii=False),
                json.dumps(program, ensure_ascii=False),
                1 if valid else 0,
                attempts,
                seconds,
                model,
            ),
        )
        return cur.lastrowid


def list_programs(limit=20):
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, created_at, profile_json, valid FROM programs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_program(program_id):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM programs WHERE id = ?", (program_id,)).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["profile"] = json.loads(data.pop("profile_json"))
    data["program"] = json.loads(data.pop("program_json"))
    return data


def delete_program(program_id):
    """Permanently remove one saved program."""
    with _connect() as conn:
        conn.execute("DELETE FROM programs WHERE id = ?", (program_id,))