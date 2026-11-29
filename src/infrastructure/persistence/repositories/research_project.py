"""SQLite operations for research project."""


def brief_content(db, parameters):
    return db.execute(
        'SELECT content FROM briefs WHERE id=?',
        parameters
    )


def hypothesis_revisions(db, parameters):
    return db.execute(
        'SELECT hypothesis_id,revision,content FROM hypothesis_revisions WHERE brief_id=? ORDER BY rowid DESC',
        parameters
    )


def scenario_inputs(db):
    return db.execute(
        'SELECT title,inputs FROM scenarios ORDER BY id DESC'
    )


def report_payloads(db):
    return db.execute(
        'SELECT title,payload FROM report_archive ORDER BY id DESC'
    )


def reviews(db, parameters):
    return db.execute(
        'SELECT target,owner,state,reason,recorded FROM project_reviews WHERE brief_id=? ORDER BY id DESC',
        parameters
    )


def materials(db, parameters):
    return db.execute(
        'SELECT kind,title,detail FROM project_materials WHERE brief_id=? ORDER BY id DESC',
        parameters
    )


def ensure_materials(db):
    return db.execute(
        'CREATE TABLE IF NOT EXISTS project_materials ( id INTEGER PRIMARY KEY, brief_id INTEGER NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL)'
    )


def insert_material(db, parameters):
    return db.execute(
        'INSERT INTO project_materials(brief_id,kind,title,detail) VALUES (?,?,?,?)',
        parameters
    )
