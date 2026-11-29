"""SQLite operations for hypotheses."""


def ensure_revisions(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS hypothesis_revisions ( brief_id INTEGER NOT NULL, hypothesis_id TEXT NOT NULL, revision INTEGER NOT NULL, content TEXT NOT NULL, recorded TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (brief_id, hypothesis_id, revision))'
    )


def revisions(db, parameters):
    return db.execute(
        'SELECT hypothesis_id, revision, content, recorded FROM hypothesis_revisions WHERE brief_id=? ORDER BY rowid DESC',
        parameters
    )


def append_revision(db, parameters):
    return db.execute(
        'INSERT INTO hypothesis_revisions (brief_id,hypothesis_id,revision,content) VALUES (?,?,?,?)',
        parameters
    )
