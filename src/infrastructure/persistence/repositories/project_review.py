"""SQLite operations for project review."""


def ensure_reviews(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS project_reviews ( id INTEGER PRIMARY KEY, brief_id INTEGER NOT NULL, version TEXT NOT NULL, target TEXT NOT NULL, owner TEXT NOT NULL, state TEXT NOT NULL, reason TEXT NOT NULL, excerpt TEXT NOT NULL, recorded TEXT DEFAULT CURRENT_TIMESTAMP)'
    )


def reviews(db, parameters):
    return db.execute(
        'SELECT owner,state,reason,excerpt,recorded FROM project_reviews WHERE brief_id=? AND version=? ORDER BY id DESC',
        parameters
    )


def insert_review(db, parameters):
    return db.execute(
        'INSERT INTO project_reviews(brief_id,version,target,owner,state,reason,excerpt) VALUES (?,?,?,?,?,?,?)',
        parameters
    )
