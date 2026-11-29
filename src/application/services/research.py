"""Application-facing operations for research."""
from src.backend.evidence.source_scope import source_scopes as load_scopes
from src.infrastructure.persistence.repositories import hypotheses as hypotheses_store
from src.infrastructure.persistence.repositories import project_review as project_review_store
from src.infrastructure.persistence.repositories import research_briefs as research_briefs_store
from src.infrastructure.persistence.connection import ResearchSession as connect
from src.infrastructure.persistence.repositories import knowledge_browser as knowledge_browser_store
from src.infrastructure.persistence.repositories import research_project as research_project_store
from src.infrastructure.persistence.repositories import source_scope as source_scope_store


def hypotheses_append_revision(session, parameters):
    return session.insert(hypotheses_store.append_revision, parameters)


def hypotheses_ensure_revisions(session):
    return session.write(hypotheses_store.ensure_revisions)


def hypotheses_revisions(session, parameters):
    return session.rows(hypotheses_store.revisions, parameters)


def project_review_ensure_reviews(session):
    return session.write(project_review_store.ensure_reviews)


def project_review_insert_review(session, parameters):
    return session.insert(project_review_store.insert_review, parameters)


def project_review_reviews(session, parameters):
    return session.rows(project_review_store.reviews, parameters)


def research_briefs_briefs(session):
    return session.rows(research_briefs_store.briefs)


def research_briefs_ensure_briefs(session):
    return session.write(research_briefs_store.ensure_briefs)


def research_briefs_insert_brief(session, parameters):
    return session.insert(research_briefs_store.insert_brief, parameters)


def research_briefs_update_brief(session, parameters):
    return session.write(research_briefs_store.update_brief, parameters)


def knowledge_browser_tables(session):
    return session.rows(knowledge_browser_store.tables)


def research_project_brief_content(session, parameters):
    return session.one(research_project_store.brief_content, parameters)


def research_project_ensure_materials(session):
    return session.write(research_project_store.ensure_materials)


def research_project_hypothesis_revisions(session, parameters):
    return session.rows(research_project_store.hypothesis_revisions, parameters)


def research_project_insert_material(session, parameters):
    return session.insert(research_project_store.insert_material, parameters)


def research_project_materials(session, parameters):
    return session.rows(research_project_store.materials, parameters)


def research_project_report_payloads(session):
    return session.rows(research_project_store.report_payloads)


def research_project_reviews(session, parameters):
    return session.rows(research_project_store.reviews, parameters)


def research_project_scenario_inputs(session):
    return session.rows(research_project_store.scenario_inputs)


def source_scope_ordered_notes(session, parameters):
    return session.rows(source_scope_store.ordered_notes, parameters)


def source_scopes(session, brief_id):
    return session.perform(load_scopes, brief_id)

import json

def records(db, brief_id):
    tables = {r[0] for r in knowledge_browser_tables(db)}
    brief = json.loads(research_project_brief_content(db, (brief_id,))[0])
    yield '研究问题与人群', brief['研究问题'], brief
    if 'literature_notes' in tables:
        for key, raw in source_scope_ordered_notes(db, (brief_id,)):
            note = json.loads(raw)
            yield '文献', f"#{key} {note['文献题名']}", note
    if 'hypothesis_revisions' in tables:
        seen_hypotheses = set()
        for key, version, raw in research_project_hypothesis_revisions(db, (brief_id,)):
            note = json.loads(raw)
            if key not in seen_hypotheses and note.get('实验或外部数据验证计划'):
                yield '当前验证计划', f"{note.get('研究进度', '未登记计划')} · {note['陈述']}", {
                    '假设标识': key, '版本': version, **note}
            seen_hypotheses.add(key)
            yield '假设', f"v{version} {note['陈述']}", dict(note, hypothesis_id=key)
    if 'scenarios' in tables:
        for title, raw in research_project_scenario_inputs(db):
            scenario = json.loads(raw)
            if (scenario.get('task') or {}).get('brief_id') == brief_id:
                yield '情景', title, scenario
    if 'report_archive' in tables:
        for title, raw in research_project_report_payloads(db):
            report = json.loads(raw)
            if (report.get('research_task') or {}).get('brief_id') == brief_id:
                yield '报告', title, report
                yield '模型与参数', title, {'模型': report.get('model_description'), '参数集': report.get('parameter_set')}
    if 'project_reviews' in tables:
        for target, owner, state, reason, recorded in research_project_reviews(db, (brief_id,)):
            kind, title, payload = json.loads(target)
            yield '审查历史', f'{state} · {title}', dict(责任人=owner, 状态=state, 意见=reason,
                                                   时间=recorded, 目标类型=kind, 原始版本=payload)
    for kind, title, detail in research_project_materials(db, (brief_id,)):
        yield kind, title, detail


def save_brief(session, identity, content):
    if identity is None:
        return research_briefs_insert_brief(session, (content,))
    research_briefs_update_brief(session, (content, identity))
    return identity
