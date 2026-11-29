"""SQLite operations for research briefs."""


def ensure_briefs(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS briefs (id INTEGER PRIMARY KEY, content TEXT NOT NULL, edited TEXT NOT NULL)'
    )


def briefs(db):
    return db.execute(
        'SELECT id, content FROM briefs ORDER BY edited DESC, id DESC'
    )


def insert_brief(db, parameters):
    return db.execute(
        'INSERT INTO briefs(content, edited) VALUES (?, CURRENT_TIMESTAMP)',
        parameters
    )


def update_brief(db, parameters):
    return db.execute(
        'UPDATE briefs SET content=?, edited=CURRENT_TIMESTAMP WHERE id=?',
        parameters
    )
