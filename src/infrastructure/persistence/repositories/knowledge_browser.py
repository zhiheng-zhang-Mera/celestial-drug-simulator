"""SQLite operations for knowledge browser."""


def tables(db):
    return db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )


def brief_index(db):
    return db.execute(
        'SELECT id,content FROM briefs'
    )


def report_index(db):
    return db.execute(
        'SELECT id,title,tags,notes,payload FROM report_archive'
    )


def substance_index(db):
    return db.execute(
        'SELECT id,payload FROM substance_sources'
    )


def literature_index(db):
    return db.execute(
        'SELECT id,content FROM literature_notes'
    )


def ensure_activity(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS knowledge_activity ( kind TEXT, item TEXT, favorite INTEGER DEFAULT 0, viewed INTEGER, PRIMARY KEY(kind,item))'
    )


def activities(db):
    return db.execute(
        'SELECT * FROM knowledge_activity'
    )


def ensure_item(db, parameters):
    return db.execute(
        'INSERT OR IGNORE INTO knowledge_activity(kind,item) VALUES (?,?)',
        parameters
    )


def toggle_favorite(db, parameters):
    return db.execute(
        'UPDATE knowledge_activity SET favorite=1-favorite WHERE kind=? AND item=?',
        parameters
    )


def mark_viewed(db, parameters):
    return db.execute(
        'UPDATE knowledge_activity SET viewed=(SELECT COALESCE(MAX(viewed),0)+1 FROM knowledge_activity) WHERE kind=? AND item=?',
        parameters
    )
