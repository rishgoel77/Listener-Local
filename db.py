import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path("listener.db")


def init_db():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS day (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE NOT NULL,
                title TEXT
            );

            CREATE TABLE IF NOT EXISTS entry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_id INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                raw_text TEXT NOT NULL,
                FOREIGN KEY(day_id) REFERENCES day(id)
            );

            CREATE TABLE IF NOT EXISTS summary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_id INTEGER NOT NULL,
                generated_at TEXT NOT NULL,
                summary_text TEXT NOT NULL,
                context_used TEXT,
                FOREIGN KEY(day_id) REFERENCES day(id)
            );

            CREATE TABLE IF NOT EXISTS action_item (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_id INTEGER NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL,
                due_date TEXT,
                FOREIGN KEY(day_id) REFERENCES day(id)
            );

            CREATE TABLE IF NOT EXISTS tag (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            );

            CREATE TABLE IF NOT EXISTS entry_tag (
                entry_id INTEGER NOT NULL,
                tag_id INTEGER NOT NULL,
                PRIMARY KEY(entry_id, tag_id),
                FOREIGN KEY(entry_id) REFERENCES entry(id),
                FOREIGN KEY(tag_id) REFERENCES tag(id)
            );
            """
        )
        conn.commit()


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()


def get_or_create_day_id(conn: sqlite3.Connection, date_str: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM day WHERE date = ?", (date_str,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO day(date) VALUES (?)", (date_str,))
    conn.commit()
    return cur.lastrowid

