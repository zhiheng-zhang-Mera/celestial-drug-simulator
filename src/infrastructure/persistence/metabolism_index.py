"""Independent local knowledge index; one atomic replacement per imported provider."""
from contextlib import closing
from datetime import datetime, timezone
import json
import re
import sqlite3

from src.infrastructure.filesystem.paths import research_database


def connect():
    path = research_database().with_name('metabolism.sqlite')
    path.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS imports(provider TEXT PRIMARY KEY, filename TEXT, digest TEXT, imported TEXT);
        CREATE TABLE IF NOT EXISTS facts(provider TEXT, accession TEXT, name TEXT, kind TEXT, partner TEXT, details TEXT, version TEXT);
        CREATE INDEX IF NOT EXISTS fact_identity ON facts(provider,accession);
        CREATE TABLE IF NOT EXISTS snapshots(provider TEXT, digest TEXT, filename TEXT, imported TEXT,
            PRIMARY KEY(provider,digest));
        CREATE TABLE IF NOT EXISTS archived_facts AS SELECT *, CAST(NULL AS TEXT) AS digest FROM facts WHERE 0;
        CREATE INDEX IF NOT EXISTS archived_version ON archived_facts(provider,digest);
        CREATE INDEX IF NOT EXISTS fact_name ON facts(name COLLATE NOCASE);
        CREATE INDEX IF NOT EXISTS fact_partner ON facts(partner);
    """)
    return db


def archive_current(db, provider):
    current = db.execute('SELECT digest,filename,imported FROM imports WHERE provider=?', (provider,)).fetchone()
    if current:
        added = db.execute('INSERT OR IGNORE INTO snapshots VALUES(?,?,?,?)', (provider, *current))
        if added.rowcount:
            db.execute('INSERT INTO archived_facts SELECT facts.*, ? FROM facts WHERE provider=?',
                       (current[0], provider))


def versions():
    with closing(connect()) as db:
        return db.execute("""SELECT provider,digest,filename,imported,1 FROM imports
            UNION ALL SELECT s.provider,s.digest,s.filename,s.imported,0 FROM snapshots s
            WHERE NOT EXISTS(SELECT 1 FROM imports i WHERE i.provider=s.provider AND i.digest=s.digest)
            ORDER BY 1,5 DESC,4 DESC""").fetchall()


def activate(provider, digest):
    with closing(connect()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        saved = db.execute('SELECT filename,imported FROM snapshots WHERE provider=? AND digest=?',
                           (provider, digest)).fetchone()
        if saved is None:
            raise ValueError('所选版本没有本机快照。')
        archive_current(db, provider)
        db.execute('DELETE FROM facts WHERE provider=?', (provider,))
        db.execute("""INSERT INTO facts SELECT provider,accession,name,kind,partner,details,version
            FROM archived_facts WHERE provider=? AND digest=?""", (provider, digest))
        db.execute('INSERT OR REPLACE INTO imports VALUES(?,?,?,?)', (provider, saved[0], digest, saved[1]))


def replace(provider, filename, rows, digest):
    with closing(connect()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        archive_current(db, provider)
        db.execute('DELETE FROM facts WHERE provider=?', (provider,))
        count = 0
        for accession, name, kind, partner, details, version in rows:
            db.execute('INSERT INTO facts VALUES(?,?,?,?,?,?,?)',
                       (provider, accession, name, kind, partner, json.dumps(details, ensure_ascii=False), version))
            count += 1
        if not count:
            raise ValueError('没有识别到有效条目，原索引已保留。')
        db.execute('INSERT OR REPLACE INTO imports VALUES(?,?,?,?)',
                   (provider, filename, digest.hexdigest(), datetime.now(timezone.utc).isoformat()))
    return count


def search(query, kind, offset):
    term = '%' + query.strip().replace('!', '!!').replace('%', '!%').replace('_', '!_') + '%'
    pair = [value.strip().upper() for value in query.split('+')]
    if len(pair) == 2 and all(re.fullmatch(r'DB[0-9]+', value) for value in pair):
        with closing(connect()) as db:
            return db.execute("""SELECT f.provider, accession, name, kind, partner, details, version,
                filename, digest, imported FROM facts f JOIN imports i ON i.provider=f.provider
                WHERE f.provider='DrugBank' AND kind='药物相互作用' AND (?='' OR kind=?)
                  AND ((accession=? AND partner=?) OR (accession=? AND partner=?))
                ORDER BY accession, f.rowid LIMIT 51 OFFSET ?""",
                (kind, kind, *pair, *reversed(pair), offset)).fetchall()
    with closing(connect()) as db:
        return db.execute("""SELECT f.provider, accession, name, kind, partner, details, version,
            filename, digest, imported FROM facts f JOIN imports i ON i.provider=f.provider
            WHERE (?='' OR kind=?) AND (name LIKE ? ESCAPE '!' OR accession LIKE ? ESCAPE '!'
            OR partner LIKE ? ESCAPE '!' OR details LIKE ? ESCAPE '!')
            ORDER BY name, accession, kind, f.rowid LIMIT 51 OFFSET ?""",
            (kind, kind, term, term, term, term, offset)).fetchall()


def identity_links(drugbank_id):
    with closing(connect()) as db:
        return db.execute("""SELECT f.provider, accession, name, details, version, filename, digest
            FROM facts f JOIN imports i ON i.provider=f.provider
            WHERE (f.provider='DrugBank' AND kind='药物身份' AND accession=?)
               OR (f.provider='HMDB' AND kind='代谢物身份' AND partner=?)
            ORDER BY f.provider, accession""", (drugbank_id, drugbank_id)).fetchall()

def drugbank_link(accession):
    with closing(connect()) as db:
        row = db.execute("SELECT partner FROM facts WHERE provider='HMDB' AND accession=? AND kind='代谢物身份'",
                         (accession,)).fetchone()
        return row[0] if row else None
