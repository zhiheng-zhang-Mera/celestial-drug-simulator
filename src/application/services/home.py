"""Application-facing operations for home."""
from src.backend.simulation.engine import load_catalog
from src.infrastructure.persistence.repositories import knowledge_browser as knowledge_browser_store
from src.infrastructure.persistence.repositories import workspace as workspace_store
from src.infrastructure.persistence.connection import ResearchSession as connect
from src.infrastructure.persistence.connection import remember_report


def knowledge_browser_tables(session):
    return session.rows(knowledge_browser_store.tables)


def workspace_literature_contents(session):
    return session.rows(workspace_store.literature_contents)


def workspace_recent_briefs(session):
    return session.rows(workspace_store.recent_briefs)


def workspace_recent_exports(session):
    return session.rows(workspace_store.recent_exports)


def workspace_overview():
    import json
    from contextlib import closing
    with closing(connect()) as session:
        tables = {row[0] for row in knowledge_browser_tables(session)}
        briefs = [(key, json.loads(raw)['研究问题'], edited)
                  for key, raw, edited in workspace_recent_briefs(session)] if 'briefs' in tables else []
        pending = sum(json.loads(raw).get('复核进度') != '人工已复核'
                      for raw, in workspace_literature_contents(session)) if 'literature_notes' in tables else 0
        return briefs, pending, workspace_recent_exports(session)
