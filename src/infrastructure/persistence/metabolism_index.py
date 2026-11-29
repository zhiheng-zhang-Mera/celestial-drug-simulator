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
        CREATE TABLE IF NOT EXISTS links(ref TEXT,provider TEXT,accession TEXT,PRIMARY KEY(ref,provider,accession));
        CREATE INDEX IF NOT EXISTS links_origin ON links(provider,accession);
        CREATE TABLE IF NOT EXISTS studies(pmid TEXT,provider TEXT,fact_id INTEGER,PRIMARY KEY(pmid,provider,fact_id));
        CREATE INDEX IF NOT EXISTS studies_provider ON studies(provider);
        CREATE TABLE IF NOT EXISTS edges(provider TEXT, accession TEXT, subject TEXT, predicate TEXT, object TEXT, fact_id INTEGER);
        CREATE INDEX IF NOT EXISTS edges_from ON edges(subject);
        CREATE INDEX IF NOT EXISTS edges_to ON edges(object);
        CREATE INDEX IF NOT EXISTS fact_identity ON facts(provider,accession);
        CREATE TABLE IF NOT EXISTS grants(provider TEXT,digest TEXT,mode TEXT,basis TEXT,
            PRIMARY KEY(provider,digest));
        CREATE TABLE IF NOT EXISTS reviews(provider TEXT,digest TEXT,assertion TEXT,state TEXT,
            reason TEXT,reviewer TEXT,recorded TEXT);
        CREATE TABLE IF NOT EXISTS snapshots(provider TEXT, digest TEXT, filename TEXT, imported TEXT,
            PRIMARY KEY(provider,digest));
        CREATE TABLE IF NOT EXISTS archived_facts AS SELECT *, CAST(NULL AS TEXT) AS digest FROM facts WHERE 0;
        CREATE INDEX IF NOT EXISTS archived_version ON archived_facts(provider,digest);
        CREATE INDEX IF NOT EXISTS fact_name ON facts(name COLLATE NOCASE);
        CREATE INDEX IF NOT EXISTS fact_partner ON facts(partner);
    """)
    if db.execute('PRAGMA user_version').fetchone()[0] < 2:
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                if db.execute('PRAGMA user_version').fetchone()[0] < 2:
                    for (provider,) in db.execute('SELECT provider FROM imports').fetchall():
                        rebuild_edges(db, provider)
                    db.execute('PRAGMA user_version = 2')
        except BaseException:
            db.close()
            raise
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


def rebuild_edges(db, provider):
    from src.knowledge.identity import references, studies
    from src.knowledge.relationships import assertions
    for table in ('links','studies'):
        db.execute(f'DELETE FROM {table} WHERE provider=?', (provider,))
    db.execute('DELETE FROM edges WHERE provider=?', (provider,))
    for rowid, accession, kind, partner, raw in db.execute(
            'SELECT rowid,accession,kind,partner,details FROM facts WHERE provider=?', (provider,)):
        detail = json.loads(raw)
        db.executemany('INSERT OR IGNORE INTO links VALUES(?,?,?)',
                       [(ref,provider,accession) for ref in references(provider, accession, kind, detail)])
        db.executemany('INSERT OR IGNORE INTO studies VALUES(?,?,?)',
                       [(pmid,provider,rowid) for pmid in studies(detail)])
        for subject, predicate, target in assertions(provider, accession, kind, partner, detail):
            db.execute('INSERT INTO edges VALUES(?,?,?,?,?,?)', (provider, accession, subject, predicate, target, rowid))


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
        rebuild_edges(db, provider)
        db.execute('INSERT OR REPLACE INTO imports VALUES(?,?,?,?)', (provider, saved[0], digest, saved[1]))


def replace(provider, filename, rows, digest, mode="本地资料", basis="历史接口未登记"):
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
        rebuild_edges(db, provider)
        db.execute('INSERT OR REPLACE INTO grants VALUES(?,?,?,?)', (provider, digest.hexdigest(), mode, basis))
        db.execute('INSERT OR REPLACE INTO imports VALUES(?,?,?,?)',
                   (provider, filename, digest.hexdigest(), datetime.now(timezone.utc).isoformat()))
    return count


def search(query, kind, offset, categories=(), hypotheses=False):
    term = '%' + query.strip().replace('!', '!!').replace('%', '!%').replace('_', '!_') + '%'
    pair = [value.strip().upper() for value in query.split('+')]
    if len(pair) == 2 and all(re.fullmatch(r'DB[0-9]+', value) for value in pair):
        if categories and '药物相互作用' not in categories:
            return []
        with closing(connect()) as db:
            return db.execute("""SELECT f.provider, accession, name, kind, partner, details, version,
                filename, digest, imported FROM facts f JOIN imports i ON i.provider=f.provider
                WHERE f.provider='DrugBank' AND kind='药物相互作用' AND (?='' OR kind=?)
                  AND ((accession=? AND partner=?) OR (accession=? AND partner=?))
                ORDER BY accession, f.rowid LIMIT 51 OFFSET ?""",
                (kind, kind, *pair, *reversed(pair), offset)).fetchall()
    condition = ''
    if categories:
        condition = ' AND kind IN (' + ','.join('?' for _ in categories) + ')'
    if hypotheses:
        condition += " AND json_extract(details,'$.evidence_type')='research_hypothesis'"
    with closing(connect()) as db:
        return db.execute(f"""SELECT f.provider, accession, name, kind, partner, details, version,
            filename, digest, imported FROM facts f JOIN imports i ON i.provider=f.provider
            WHERE (?='' OR kind=?) AND (name LIKE ? ESCAPE '!' OR accession LIKE ? ESCAPE '!'
            OR partner LIKE ? ESCAPE '!' OR details LIKE ? ESCAPE '!') {condition}
            ORDER BY name, accession, kind, f.rowid LIMIT 51 OFFSET ?""",
            (kind, kind, term, term, term, term, *categories, offset)).fetchall()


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

def neighbors(seed, depth=2, limit=80, direction="双向"):
    clause = {"上游":"e.object=?", "下游":"e.subject=?", "双向":"(e.subject=? OR e.object=?)"}[direction]
    with closing(connect()) as db:
        db.execute('BEGIN')
        frontier, seen, output = [seed], {seed}, []
        used = set()
        for distance in range(1, min(max(depth, 1), 4) + 1):
            next_nodes = []
            for node in frontier:
                for row in db.execute(f"""SELECT e.subject,e.predicate,e.object,e.provider,e.accession,
                        i.digest,f.version,e.fact_id FROM edges e JOIN imports i USING(provider)
                        JOIN facts f ON f.rowid=e.fact_id WHERE {clause}
                        ORDER BY e.rowid LIMIT ?""", ((*([node]*clause.count('?')), limit + 1))):
                    if row in used:
                        continue
                    used.add(row)
                    output.append(dict(zip(('主体','关系','客体','来源','原记录','快照','版本','索引行'), row),
                                       距离=distance))
                    if len(output) >= limit:
                        return output
                    for endpoint in (row[0], row[2]):
                        if endpoint not in seen:
                            seen.add(endpoint)
                            next_nodes.append(endpoint)
            frontier = next_nodes
        return output

def report_references(compounds):
    """Read one consistent snapshot. Only identifiers and provenance leave the local index."""
    path = research_database().with_name('metabolism.sqlite')
    if not path.exists():
        return {'状态': '尚未建立本机知识库', '来源版本': [], '匹配': {}}
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('BEGIN')
        sources = [dict(来源=p, 快照=h, 更新时间=t) for p,h,t in
                   db.execute('SELECT provider,digest,imported FROM imports ORDER BY provider')]
        matches = {}
        for compound in compounds:
            ids = db.execute("""SELECT DISTINCT accession FROM facts WHERE provider='DrugBank'
                AND kind='药物身份' AND name=? COLLATE NOCASE LIMIT 2""", (compound,)).fetchall()
            if len(ids) != 1:
                matches[compound] = {'身份状态': 'AMBIGUOUS' if ids else 'UNRESOLVED'}
                continue
            accession = ids[0][0]
            refs = db.execute("""SELECT DISTINCT predicate,object FROM edges WHERE subject=?
                ORDER BY predicate,object LIMIT 51""", ('DrugBank:' + accession,)).fetchall()
            matches[compound] = {'身份状态': 'PROVISIONAL', '名称候选': accession, '关系索引': refs[:50],
                                 '截断': len(refs)>50}
        candidates = {record['名称候选']: record for record in matches.values() if '名称候选' in record}
        for accession, record in candidates.items():
            record['方案内直接配对'] = [target for target in candidates if target != accession and db.execute(
                "SELECT 1 FROM facts WHERE provider='DrugBank' AND accession=? AND kind='药物相互作用' AND partner=? LIMIT 1",
                (accession, target)).fetchone()]
        return {'状态': '本机参考', '来源版本': sources, '匹配': matches}

def review_history(provider, digest, key):
    with closing(connect()) as db:
        return db.execute("""SELECT state,reason,reviewer,recorded FROM reviews WHERE provider=? AND digest=?
            AND assertion=? ORDER BY rowid DESC""", (provider,digest,key)).fetchall()


def record_review(provider, digest, key, state, reason, reviewer):
    if state not in ('VERIFIED','CONFLICTED','AMBIGUOUS','UNRESOLVED') or not reason.strip() or not reviewer.strip():
        raise ValueError('复核需要状态、理由和复核人。')
    with closing(connect()) as db, db:
        db.execute('INSERT INTO reviews VALUES(?,?,?,?,?,?,?)',
                   (provider,digest,key,state,reason.strip(),reviewer.strip(),datetime.now(timezone.utc).isoformat()))


def grant_for(provider, digest):
    with closing(connect()) as db:
        return db.execute('SELECT mode,basis FROM grants WHERE provider=? AND digest=?', (provider,digest)).fetchone()

def cross_sources(provider, accession, pmids):
    with closing(connect()) as db:
        mappings = db.execute("""SELECT DISTINCT b.ref,b.provider,b.accession FROM links a JOIN links b
            ON a.ref=b.ref WHERE a.provider=? AND a.accession=? AND b.provider<>a.provider
            ORDER BY b.provider,b.accession LIMIT 100""", (provider,accession)).fetchall()
        occurrences = {pmid: db.execute("SELECT provider,count(*) FROM studies WHERE pmid=? GROUP BY provider",
                                        (pmid,)).fetchall() for pmid in sorted(pmids)}
    return {'候选跨库映射': mappings, '不同文献ID数': len(pmids), '各来源收录次数': occurrences,
            '解释': '同一 PMID 只计一次文献；独立研究数需核对队列与研究设计。'}
