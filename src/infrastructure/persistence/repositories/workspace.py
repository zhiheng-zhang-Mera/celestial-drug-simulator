"""SQLite operations for workspace."""


def recent_briefs(db):
    return db.execute(
        'SELECT id,content,edited FROM briefs ORDER BY edited DESC,id DESC LIMIT 20'
    )


def literature_contents(db):
    return db.execute(
        'SELECT content FROM literature_notes'
    )


def recent_exports(db):
    return db.execute(
        'SELECT path,saved FROM report_files ORDER BY saved DESC,rowid DESC LIMIT 20'
    )
