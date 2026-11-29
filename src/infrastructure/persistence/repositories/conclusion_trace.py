"""SQLite operations for conclusion trace."""


def report_snapshots(db):
    return db.execute(
        'SELECT id,title,payload FROM report_archive ORDER BY id DESC'
    )
