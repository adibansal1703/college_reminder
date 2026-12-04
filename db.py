import sqlite3
import json
import logging
from typing import Optional, List, Dict, Any
from config import config

logger = logging.getLogger(__name__)

def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    path = db_path or config.DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Optional[str] = None):
    """Initializes SQLite database tables for messages and tasks."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram_msg_id INTEGER UNIQUE,
        sender TEXT,
        text TEXT,
        received_at TEXT,
        important INTEGER DEFAULT 0,
        category TEXT,
        summary TEXT,
        raw_llm_json TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message_id INTEGER,
        title TEXT NOT NULL,
        deadline TEXT,
        links TEXT,
        status TEXT DEFAULT 'pending',
        reminders_sent INTEGER DEFAULT 0,
        FOREIGN KEY (message_id) REFERENCES messages (id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully.")

def save_message(
    telegram_msg_id: int,
    sender: str,
    text: str,
    received_at: str,
    important: bool,
    category: str,
    summary: str,
    raw_llm_json: str,
    db_path: Optional[str] = None
) -> int:
    """Saves raw/analyzed message into SQLite. Returns message database ID."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO messages (telegram_msg_id, sender, text, received_at, important, category, summary, raw_llm_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(telegram_msg_id) DO UPDATE SET
            text=excluded.text,
            important=excluded.important,
            category=excluded.category,
            summary=excluded.summary,
            raw_llm_json=excluded.raw_llm_json
        """, (
            telegram_msg_id,
            sender,
            text,
            received_at,
            1 if important else 0,
            category,
            summary,
            raw_llm_json
        ))
        conn.commit()
        msg_id = cursor.lastrowid
        return msg_id
    finally:
        conn.close()

def save_task(
    message_id: int,
    title: str,
    deadline: Optional[str],
    links: List[str],
    db_path: Optional[str] = None
) -> int:
    """Saves extracted task into SQLite. Returns task database ID."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    try:
        links_json = json.dumps(links or [])
        cursor.execute("""
        INSERT INTO tasks (message_id, title, deadline, links, status, reminders_sent)
        VALUES (?, ?, ?, ?, 'pending', 0)
        """, (message_id, title, deadline, links_json))
        conn.commit()
        task_id = cursor.lastrowid
        return task_id
    finally:
        conn.close()

def get_pending_tasks(db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Returns all pending tasks with deadlines."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("""
        SELECT t.id, t.message_id, t.title, t.deadline, t.links, t.status, t.reminders_sent, m.text as original_text
        FROM tasks t
        LEFT JOIN messages m ON t.message_id = m.id
        WHERE t.status = 'pending' AND t.deadline IS NOT NULL
        """)
        rows = cursor.fetchall()
        tasks = []
        for r in rows:
            task_dict = dict(r)
            task_dict["links"] = json.loads(r["links"]) if r["links"] else []
            tasks.append(task_dict)
        return tasks
    finally:
        conn.close()

def increment_reminders_sent(task_id: int, db_path: Optional[str] = None):
    """Increments the count of reminders sent for a specific task."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("""
        UPDATE tasks SET reminders_sent = reminders_sent + 1 WHERE id = ?
        """, (task_id,))
        conn.commit()
    finally:
        conn.close()

def mark_task_done(task_id: int, db_path: Optional[str] = None):
    """Marks task as done."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("""
        UPDATE tasks SET status = 'done' WHERE id = ?
        """, (task_id,))
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialization check complete.")
