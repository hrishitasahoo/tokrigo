import sqlite3
from contextlib import closing

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS scores (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    score     INTEGER NOT NULL,
    collected INTEGER NOT NULL,
    broken    INTEGER NOT NULL,
    played_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""


def init_db(path):
    with closing(sqlite3.connect(path)) as db:
        with db:
            db.execute(CREATE_TABLE)


def save_score(path, score, collected, broken):
    init_db(path)
    with closing(sqlite3.connect(path)) as db:
        with db:
            db.execute(
                "INSERT INTO scores (score, collected, broken) VALUES (?, ?, ?)",
                (score, collected, broken),
            )


def top_scores(path, limit=5):
    init_db(path)
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute(
            "SELECT score, collected, broken FROM scores "
            "ORDER BY score DESC, id ASC LIMIT ?",
            (limit,),
        ).fetchall()
    return rows
