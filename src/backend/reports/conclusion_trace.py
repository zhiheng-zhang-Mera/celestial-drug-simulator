"""Trace conclusions using only the contents of the saved run."""
from src.infrastructure.persistence.repositories import conclusion_trace as conclusion_trace_store
import json


def conclusions(report):
    traces = []
    entries = {e['name']: e for e in report.get('entries', [])}
    for curve in report.get('curves', []):
        name = curve['name']
        item = entries.get(name, {})
        traces.append(dict(conclusion=name + ' · 模型浓度时间序列', substances=[name],
                           inputs={k: item.get(k) for k in ('dose_mg', 'volume_l', 'half_life_h', 'interval_h', 'count', 'route')},
                           sources=[item.get('parameter_source') or item.get('source') or '用户假设，来源未注明'],
                           assumptions=curve.get('interpretation'), processing=report.get('sampling'),
                           uncertainty=item.get('gaps', [])))
    for chain in report.get('action_chains', []):
        for edge in chain['edges']:
            traces.append(dict(conclusion=edge['target'], substances=[chain['name']],
                               inputs={'关系起点': edge['origin'], '适用条件': edge['conditions']},
                               sources=edge['sources'], assumptions=edge['relation'],
                               processing=edge['evidence'], uncertainty=edge['uncertainty']))
    for scope in (report.get('research_task') or {}).get('source_scopes', []):
        if scope.get('dependent_conclusion'):
            traces.append(dict(conclusion=scope['dependent_conclusion'], substances=[scope['fields'].get('适用物质')],
                               inputs=scope['fields'], sources=[scope.get('citation'), scope['title']],
                               assumptions='研究者登记的依赖关系', processing=scope.get('parameter'),
                               uncertainty=scope['fields'].get('局限与适用范围')))
    return {'模型版本': report.get('simulator_version'), '资料快照': report.get('snapshot_id'),
            '输入摘要': report.get('input_sha256'), '结论依据': traces}


def affected_reports(db, query):
    key = query.strip().casefold()
    if not key:
        return []
    found = []
    for identity, title, raw in conclusion_trace_store.report_snapshots(db):
        for trace in conclusions(json.loads(raw))['结论依据']:
            if key in json.dumps(trace, ensure_ascii=False).casefold():
                found.append(f"#{identity} {title} · {trace['conclusion']}")
    return found
