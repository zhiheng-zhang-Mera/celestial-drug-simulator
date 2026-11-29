"""SQLite operations for report archive."""


def ensure_archive(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS report_archive ( id INTEGER PRIMARY KEY, title TEXT NOT NULL, tags TEXT NOT NULL, notes TEXT NOT NULL, saved TEXT DEFAULT CURRENT_TIMESTAMP, payload TEXT NOT NULL)'
    )


def reports(db):
    return db.execute(
        'SELECT id,title,tags,saved FROM report_archive ORDER BY id DESC'
    )


def insert_report(db, parameters):
    return db.execute(
        'INSERT INTO report_archive(title,tags,notes,payload) VALUES (?,?,?,?)',
        parameters
    )


def get_report(db, parameters):
    return db.execute(
        'SELECT title,tags,notes,saved,payload FROM report_archive WHERE id=?',
        parameters
    )


def report_detail(db, parameters):
    return db.execute(
        'SELECT title,tags,notes,payload FROM report_archive WHERE id=?',
        parameters
    )
