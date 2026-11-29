"""Pre-run findings derived from the same input validation used by simulation."""
from src.backend.simulation.engine import inspect_inputs as inspect_model_inputs


def inspect_inputs(items, context):
    try:
        basis = inspect_model_inputs(items, context)
    except (ValueError, TypeError, OverflowError, KeyError) as exc:
        return {'blocked': True, 'scope': '输入需要修正', 'findings': [('阻断', str(exc))]}

    findings = [('用途限制', '仅用于研究模拟。诊断、处方、个体剂量调整和治疗决策均超出模型用途。')]
    modes = set()
    for entry in basis['entries']:
        name = entry['name']
        profile = entry.get('source_profile') or entry.get('parameter_source') or {}
        synthetic = entry.get('model_mode') == 'synthetic'
        modes.add('合成参数假设' if synthetic else '资料与方案描述')
        if entry['kind'] == 'custom':
            findings.append(('警告', f'{name}：身份待核对；仅保留本地描述。'))
        if synthetic and not entry.get('source'):
            findings.append(('警告', f'{name}：参数来源未填写，曲线仅可作为用户假设。'))
        assessment = entry['model_scope']
        if assessment['excluded_by']:
            findings.append(('信息', f"{name}：停止暴露输出，原因：" + '、'.join(assessment['excluded_by'])))
        else:
            findings.append(('信息', f"{name}：{assessment['interpretation']}。参数来源：{assessment['parameter_evidence']}"))
        findings.extend(('警告', f'{name}：{warning}') for warning in assessment['warnings'])
        if entry.get('preparation') and entry['preparation'] != profile.get('formulation'):
            findings.append(('警告', f'{name}：录入制剂与资料制剂尚未确认匹配。'))
        if profile:
            findings.append(('信息', f"{name}：资料人群为「{profile.get('population') or '未注明'}」，需核对当前对象。"))
        if entry.get('dose_mg') is None and not entry.get('administration_events'):
            findings.append(('信息', f'{name}：剂量未提供，仅能查看定性资料。'))
    findings.append(('警告', '资料冲突、有效期和人群适用性尚未独立核实；请按快照及来源复核。'))
    if len(items) > 1:
        findings.append(('警告', '两两证据不能确定整个组合的临床效应。'))
    findings.append(('信息', '输入的实际给药记录仅为研究背景，本次不会估计临床观察效应。'))
    return {'blocked': False, 'scope': '、'.join(sorted(modes)), 'findings': findings,
            'model_applicability': {entry['name']: entry['model_scope'] for entry in basis['entries']},
            'snapshot_id': basis['snapshot_id']}
