"""SQLite operations for scenario dialog."""


def scenarios(db):
    return db.execute(
        'SELECT id,parent_id,title,notes,created FROM scenarios ORDER BY id DESC'
    )


def insert_scenario(db, parameters):
    return db.execute(
        'INSERT INTO scenarios(parent_id,title,notes,inputs) VALUES (?,?,?,?)',
        parameters
    )


def get_scenario(db, parameters):
    return db.execute(
        'SELECT title,inputs FROM scenarios WHERE id=?',
        parameters
    )
