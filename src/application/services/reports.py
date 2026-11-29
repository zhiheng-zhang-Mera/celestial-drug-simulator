"""Application-facing operations for reports."""
from src.application.contracts.simulation import ReportExport
from src.backend.pharmacokinetics.model_description import reassessment
from src.backend.physiology.context import normalize_context
from src.backend.reports.conclusion_trace import affected_reports as find_affected_reports
from src.backend.reports.peer_report import render
from src.backend.simulation.engine import simulate
from src.infrastructure.persistence.repositories import report_archive as report_archive_store


def exportable_report(report):
    knowledge = report.get('pharmacology_knowledge')
    if not knowledge:
        return report
    provenance = {key: knowledge[key] for key in ('状态','来源版本') if key in knowledge}
    provenance['分发范围'] = '仅来源标识、时间与版本；许可资料和派生关系保留在本机研究快照。'
    return dict(report, pharmacology_knowledge=provenance)


def export_report(request: ReportExport) -> str | None:
    from src.infrastructure.filesystem.json_storage import write_json
    from src.infrastructure.persistence.connection import remember_report
    from src.infrastructure.persistence.errors import StorageError
    write_json(request.path, exportable_report(request.report))
    try:
        remember_report(request.path)
    except (OSError, StorageError) as exc:
        return str(exc)
    return None


def report_archive_ensure_archive(session):
    return session.write(report_archive_store.ensure_archive)


def report_archive_get_report(session, parameters):
    return session.one(report_archive_store.get_report, parameters)


def report_archive_insert_report(session, parameters):
    return session.insert(report_archive_store.insert_report, parameters)


def report_archive_report_detail(session, parameters):
    return session.one(report_archive_store.report_detail, parameters)


def report_archive_reports(session):
    return session.rows(report_archive_store.reports)


def affected_reports(session, query):
    return session.perform(find_affected_reports, query)


def restore_inputs(report):
    from src.application.services.regimen_input import editor_item, validate_rows
    if report.get('schema_version') != '1.1':
        raise ValueError('仅支持 schema_version 为 1.1 的模拟报告。')
    inputs = report.get('run_inputs')
    if not isinstance(inputs, dict) or not isinstance(inputs.get('rows'), list) or not isinstance(inputs.get('context'), dict):
        raise ValueError('缺少 run_inputs.rows 或 context；旧报告仍可查阅，无法完整还原。')
    rows = []
    for row in inputs['rows']:
        if not isinstance(row, dict) or not isinstance(row.get('name'), str) or row.get('kind') not in ('catalog', 'synthetic', 'custom'):
            raise ValueError('物质条目缺少有效的名称或类别。')
        rebuilt = editor_item(row, row['route'], custom=row['kind'] == 'custom',
                              advanced=row['kind'] == 'synthetic', category=row.get('category', 'medicine'))
        if rebuilt['compound_id'] != row.get('compound_id', '') or rebuilt['kind'] != row['kind']:
            raise ValueError(f"{row['name']} 的身份与当前目录不一致，请人工核对。")
        rows.append(rebuilt)
    context = inputs['context']
    normalize_context(context)
    validate_rows(rows, context)
    task = inputs.get('task')
    if task is not None:
        if not isinstance(task, dict) or not isinstance(task.get('description'), dict) or not isinstance(task['description'].get('研究问题'), str):
            raise ValueError('研究任务缺少有效的问题说明。')
        task = {'description': task['description'], 'imported_brief_id': task.get('brief_id')}
    return rows, context, task
