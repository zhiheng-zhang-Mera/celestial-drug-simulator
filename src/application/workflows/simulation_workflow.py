"""Assemble a simulation and its research context before label lookup."""
import copy
import sqlite3
from src.application.contracts.simulation import PreflightResult, SimulationRequest, SimulationResult
from src.backend.simulation.preflight import inspect_inputs
from src.backend.evidence.source_scope import compare as compare_source_scopes
from src.backend.interactions.combination import summarize as combination_summary
from src.backend.mechanisms.action_chain import build_chains
from src.backend.physiology.system_relations import system_view
from src.backend.validation import external_comparison
from src.backend.uncertainty.run_uncertainty import summarize as summarize_uncertainty
from src.backend.interactions import pair_research
from src.backend.pharmacokinetics import time_course
from src.backend.tissues import tissue_research
from src.backend.simulation.engine import simulate


def run(rows, context, task_snapshot, check):
    result = simulate(copy.deepcopy(rows), copy.deepcopy(context))
    result['run_inputs'] = copy.deepcopy(dict(rows=rows, context=context, task=task_snapshot))
    result['preflight'] = check
    result['uncertainty'] = summarize_uncertainty(result, check)
    result['tissue_comparison'] = tissue_research.compare_tissues(result['entries'])
    result['external_comparison'] = external_comparison.comparison_report(result)
    result['time_windows'] = time_course.summarize(result)
    result['pair_research'] = pair_research.research_view(result)
    if task_snapshot:
        result['research_task'] = copy.deepcopy(task_snapshot)
        fields = task_snapshot['description']
        missing = [name for name in ('主要终点', '关注的时间范围', '研究类型') if not fields.get(name)]
        result['research_task']['limitations'] = [
            f'{name}未指定；结果仅按当前方案展示，相关研究问题仍需人工解释。' for name in missing
        ]
    return result


def preflight(rows, context, task_snapshot) -> PreflightResult:
    check = inspect_inputs(rows, context)
    if task_snapshot and not check['blocked']:
        comparisons = compare_source_scopes(task_snapshot.get('source_scopes', []),
                                            task_snapshot['description'], rows)
        check['source_applicability'] = comparisons
        for item in comparisons:
            notes = list(item['differences'])
            if item['missing']:
                notes.append('来源未注明：' + '、'.join(item['missing']))
            if notes:
                check['findings'].append(('警告', f"《{item['source']['title']}》外推风险待复核：" + ' '.join(notes)))
    return check


def attach_evidence(result, items, online):
    from src.application.services.substances import analyze_labels
    result['label_analysis'] = analyze_labels(items, online=online)
    result['combination_coverage'] = combination_summary(result)
    result['action_chains'] = build_chains(result)
    result['system_relations'] = system_view(result['action_chains'])

def execute(request: SimulationRequest) -> SimulationResult:
    """Execute an approved input snapshot and retain partial evidence on provider failure."""
    if request.check['blocked']:
        raise ValueError('方案未通过运行前检查。')
    inputs = request.inputs
    result = run(inputs['rows'], inputs['context'], inputs['task'], request.check)
    issues = []
    if request.use_knowledge:
        try:
            from src.infrastructure.persistence.metabolism_index import report_references
            compounds = {e['compound_id'] for e in result['entries'] if e.get('kind') == 'catalog'}
            from src.backend.interactions.knowledge_ddi import compare_candidates
            knowledge = report_references(sorted(compounds))
            knowledge['配对机制研究'] = compare_candidates(knowledge['匹配'])
            result['pharmacology_knowledge'] = knowledge
        except (OSError, ValueError, sqlite3.Error) as exc:
            result['pharmacology_knowledge'] = {'状态': '知识库不可用', '原因': str(exc)}
            issues.append('知识参考未加载，原模拟结果已保留。')
    try:
        attach_evidence(result, inputs['rows'], request.online)
    except Exception as exc:
        issues.append(str(exc) or type(exc).__name__)
    records = (result.get('label_analysis') or {}).get('records', [])
    issues.extend(str(row.get('error') or row['cache_error']) for row in records
                  if row.get('error') or row.get('cache_error'))
    result['run_status'] = {
        'state': '部分完成' if issues else '已完成',
        'evidence': '资料受限' if any(row.get('gaps') for row in result['entries']) else '按模型范围输出',
        'exposure': '可查看采样点' if result['curves'] else '不适用',
        'errors': issues, 'review': '结果需复核',
    }
    return SimulationResult(result, not issues)
