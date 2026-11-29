"""SQLite operations for source scope."""


def has_literature(db):
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='literature_notes'"
    )


def ordered_notes(db, parameters):
    return db.execute(
        'SELECT id,content FROM literature_notes WHERE brief_id=? ORDER BY id',
        parameters
    )
