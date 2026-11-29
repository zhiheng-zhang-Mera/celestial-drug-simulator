"""SQLite operations for subject profiles."""


def ensure_profiles(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS subject_profiles ( id INTEGER PRIMARY KEY, alias TEXT NOT NULL UNIQUE, context TEXT NOT NULL, edited TEXT NOT NULL)'
    )


def profiles(db):
    return db.execute(
        'SELECT id,alias,context,edited FROM subject_profiles ORDER BY edited DESC,id DESC'
    )


def insert_profile(db, parameters):
    return db.execute(
        'INSERT INTO subject_profiles(alias,context,edited) VALUES (?,?,?)',
        parameters
    )


def update_profile(db, parameters):
    return db.execute(
        'UPDATE subject_profiles SET context=?,edited=? WHERE id=?',
        parameters
    )


def delete_profile(db, parameters):
    return db.execute(
        'DELETE FROM subject_profiles WHERE id=?',
        parameters
    )
