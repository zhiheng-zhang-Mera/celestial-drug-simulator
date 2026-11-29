"""SQLite operations for notes."""


def ensure_notes(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS literature_notes ( id INTEGER PRIMARY KEY, brief_id INTEGER NOT NULL, content TEXT NOT NULL)'
    )


def ensure_revisions(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS literature_revisions ( id INTEGER PRIMARY KEY, note_id INTEGER NOT NULL, saved TEXT DEFAULT CURRENT_TIMESTAMP, content TEXT NOT NULL)'
    )


def newest_notes(db, parameters):
    return db.execute(
        'SELECT id, content FROM literature_notes WHERE brief_id=? ORDER BY id DESC',
        parameters
    )


def insert_note(db, parameters):
    return db.execute(
        'INSERT INTO literature_notes(brief_id,content) VALUES (?,?)',
        parameters
    )


def get_note(db, parameters):
    return db.execute(
        'SELECT content FROM literature_notes WHERE id=? AND brief_id=?',
        parameters
    )


def latest_revision(db, parameters):
    return db.execute(
        'SELECT content FROM literature_revisions WHERE note_id=? ORDER BY id DESC LIMIT 1',
        parameters
    )


def preserve_prior(db, parameters):
    return db.execute(
        "INSERT INTO literature_revisions(note_id,saved,content) VALUES (?,'旧版记录，登记时间未知',?)",
        parameters
    )


def update_note(db, parameters):
    return db.execute(
        'UPDATE literature_notes SET content=? WHERE id=? AND brief_id=?',
        parameters
    )


def append_revision(db, parameters):
    return db.execute(
        'INSERT INTO literature_revisions(note_id,content) VALUES (?,?)',
        parameters
    )


def revisions(db, parameters):
    return db.execute(
        'SELECT saved,content FROM literature_revisions WHERE note_id=? ORDER BY id DESC',
        parameters
    )
