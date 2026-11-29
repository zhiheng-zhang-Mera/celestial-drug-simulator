"""Application-facing operations for evidence."""
from src.backend.domains.domain_registry import LABELS, discover
from src.backend.reports.report_model import load_reviews
from src.external.source_registry import MAYO_URL, load_snapshot, refresh_sources
from src.infrastructure.persistence.repositories import knowledge_browser as knowledge_browser_store


def knowledge_browser_activities(session):
    return session.rows(knowledge_browser_store.activities)


def knowledge_browser_brief_index(session):
    return session.rows(knowledge_browser_store.brief_index)


def knowledge_browser_ensure_activity(session):
    return session.write(knowledge_browser_store.ensure_activity)


def knowledge_browser_ensure_item(session, parameters):
    return session.insert(knowledge_browser_store.ensure_item, parameters)


def knowledge_browser_literature_index(session):
    return session.rows(knowledge_browser_store.literature_index)


def knowledge_browser_mark_viewed(session, parameters):
    return session.write(knowledge_browser_store.mark_viewed, parameters)


def knowledge_browser_report_index(session):
    return session.rows(knowledge_browser_store.report_index)


def knowledge_browser_substance_index(session):
    return session.rows(knowledge_browser_store.substance_index)


def knowledge_browser_tables(session):
    return session.rows(knowledge_browser_store.tables)


def knowledge_browser_toggle_favorite(session, parameters):
    return session.write(knowledge_browser_store.toggle_favorite, parameters)


def refresh_public_sources(_request=None):
    from src.external.delivery import describe
    snapshot = refresh_sources()
    for key in ('diplotypes', 'pair', 'mayo'):
        record = snapshot[key]
        record['delivery'] = describe('Mayo' if key == 'mayo' else 'CPIC', record,
                                      retrieved_at=snapshot['retrieved_at'])
    return snapshot


def record_visit(db, key, favorite):
    with db:
        knowledge_browser_ensure_item(db, key)
        if favorite:
            knowledge_browser_toggle_favorite(db, key)
        else:
            knowledge_browser_mark_viewed(db, key)

import json
from src.application.services.substances import load_entries, profile_for

def documents(db, catalog):
    for entry in load_entries():
        key = entry['identity']
        yield '物质', key, entry['display'], [entry, profile_for(key), catalog['compounds'].get(key)]
    for key, review in load_reviews().get('drugs', {}).items():
        yield '机制', key, review.get('canonical_name', key), review
    for item in catalog['interactions']:
        yield '研究证据', item['id'], ' × '.join([item['perpetrator'], item['victim']]), item
    tables = {row[0] for row in knowledge_browser_tables(db)}
    if 'briefs' in tables:
        for key, raw in knowledge_browser_brief_index(db):
            doc = json.loads(raw)
            yield '研究任务', str(key), doc['研究问题'], doc
    if 'report_archive' in tables:
        for key, title, tags, notes, raw in knowledge_browser_report_index(db):
            yield '历史报告', str(key), title, {'标签': tags, '备注': notes, '报告': json.loads(raw)}
    if 'substance_sources' in tables:
        for key, raw in knowledge_browser_substance_index(db):
            doc = json.loads(raw)
            yield '本地物质来源', str(key), doc['名称'], doc
    if 'literature_notes' in tables:
        for key, raw in knowledge_browser_literature_index(db):
            doc = json.loads(raw)
            yield '文献', str(key), doc['文献题名'], doc
