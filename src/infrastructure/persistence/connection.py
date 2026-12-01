from contextlib import closing
from pathlib import Path
from src.infrastructure.filesystem.paths import research_database
import sqlite3


def connect():
    path = research_database()
    path.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(path)
    try:
        db.execute("PRAGMA journal_mode=WAL")
        initialize(db)
    except BaseException:
        db.close()
        raise
    return db


def remember_report(path):
    with closing(connect()) as db, db:
        db.execute('INSERT OR REPLACE INTO report_files VALUES (?, CURRENT_TIMESTAMP)',
                   (str(Path(path).resolve()),))


def initialize(db):
    """Adopt unversioned research databases without rewriting existing records."""
    if db.execute('PRAGMA user_version').fetchone()[0] == 2:
        return
    with db:
        db.execute('BEGIN IMMEDIATE')
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version > 2:
            raise sqlite3.DatabaseError('此研究数据库来自较新版本，请使用对应版本打开。')
        if version == 0:
            db.execute('CREATE TABLE IF NOT EXISTS report_files (path TEXT PRIMARY KEY, saved TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS research_migrations (version INTEGER PRIMARY KEY, applied TEXT NOT NULL)')
            db.execute('INSERT OR IGNORE INTO research_migrations VALUES (1,CURRENT_TIMESTAMP)')
        if version < 2:
            db.execute("CREATE TABLE dashboard_state (key TEXT PRIMARY KEY, payload BLOB NOT NULL)")
            db.execute("CREATE TABLE dose_logs (key TEXT PRIMARY KEY, payload BLOB NOT NULL)")
            for table in ("biomarker_logs", "research_runs"):
                db.execute(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, payload BLOB NOT NULL)")
            db.execute("INSERT INTO research_migrations VALUES (2,CURRENT_TIMESTAMP)")
            db.execute("PRAGMA user_version = 2")


class ResearchSession:
    """Own one connection for a local editing session and its transactions."""
    def __init__(self):
        self._connection = connect()
        self._depth = 0

    def perform(self, operation, *parameters):
        return operation(self._connection, *parameters)

    def close(self):
        self._connection.close()

    def __enter__(self):
        if self._depth == 0:
            self._connection.execute('BEGIN IMMEDIATE')
        self._depth += 1
        return self

    def __exit__(self, *exc):
        self._depth -= 1
        if self._depth == 0:
            return self._connection.__exit__(*exc)

    def one(self, operation, *parameters):
        cursor = self.perform(operation, *parameters)
        try:
            return cursor.fetchone()
        finally:
            cursor.close()

    def rows(self, operation, *parameters):
        cursor = self.perform(operation, *parameters)
        try:
            return cursor.fetchall()
        finally:
            cursor.close()

    def insert(self, operation, *parameters):
        with self:
            cursor = self.perform(operation, *parameters)
            try:
                return cursor.lastrowid
            finally:
                cursor.close()

    def write(self, operation, *parameters):
        with self:
            cursor = self.perform(operation, *parameters)
            cursor.close()
