"""SQLite operations for substance catalog."""


def ensure_sources(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS substance_sources (id INTEGER PRIMARY KEY, identity TEXT NOT NULL, payload TEXT NOT NULL)'
    )


def sources(db):
    return db.execute(
        'SELECT identity,payload FROM substance_sources ORDER BY id'
    )


def insert_source(db, parameters):
    return db.execute(
        'INSERT INTO substance_sources(identity,payload) VALUES (?,?)',
        parameters
    )
