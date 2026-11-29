from contextlib import closing
from pathlib import Path
from src.infrastructure.filesystem.paths import research_database
import sqlite3


def connect():
    path = research_database()
    path.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS report_files (
        path TEXT PRIMARY KEY, saved TEXT NOT NULL)""")
    return db


def remember_report(path):
    with closing(connect()) as db, db:
        db.execute('INSERT OR REPLACE INTO report_files VALUES (?, CURRENT_TIMESTAMP)',
                   (str(Path(path).resolve()),))
