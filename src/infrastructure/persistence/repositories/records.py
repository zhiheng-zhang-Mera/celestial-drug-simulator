"""SQLite operations for records."""


def ensure_scenarios(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS scenarios ( id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES scenarios(id), title TEXT NOT NULL, notes TEXT NOT NULL, inputs TEXT NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)'
    )
