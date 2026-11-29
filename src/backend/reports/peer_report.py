"""Human-readable peer inspection of a frozen research report."""
import json


def render(title, tags, notes, saved, revision, report, detailed=True):
    task = (report.get('research_task') or {}).get('description', {})
    lines = [title, f'归档时间 {saved} UTC · {tags}', '', '用途：研究模拟与证据复核。观察记录描述原研究条件；模拟结果不能用于个体治疗决策。', '', '研究目的与范围']
    for key in ('研究问题', '目的', '研究对象或人群', '条件和范围', '主要终点', '范围之外'):
        lines.append(f"{key}：{task.get(key) or '未登记'}")
    lines.extend(['', '研究输入与模型'])
    for entry in report.get('entries', []):
        lines.append(f"{entry['name']} · {entry.get('route')} · {entry.get('schedule_origin') or '来源类型未记录'}")
    model = report.get('model_description') or {}
    lines.append(f"{model.get('模型', '模型未记录')} · 内核 {model.get('内核版本', '未知')}")
    lines.extend(model.get('假设', []))
    lines.extend(['', '主要结果与证据'])
    for curve in report.get('curves', []):
        values = curve.get('values', [])
        if values:
            lines.append(f"{curve['name']} · {len(values)} 个采样点，模型浓度范围 {min(values):.5g}–{max(values):.5g} mg/L")
    if not report.get('curves'):
        lines.append('本次未生成暴露曲线。')
    coverage = report.get('combination_coverage') or {}
    for pair in coverage.get('pairs', []):
        lines.append(' × '.join(pair['products']) + ' · ' + ('、'.join(pair['coverage']) or '资料缺失'))
    lines.append(report.get('explanation') or '历史报告未记录总体解释。')
    for scope in (report.get('research_task') or {}).get('source_scopes', []):
        lines.append(f"{scope['title']} · {scope.get('citation') or '引用未注明'}")
        lines.append(f"数据治理：{scope.get('data_state') or '未登记'} · 结论治理：{scope.get('conclusion_state') or '未登记'}")
        if scope.get('risk') and scope['risk'] != '未分类':
            fields = scope.get('fields') or {}
            lines.append(f"风险类别：{scope['risk']} · 适用条件：{fields.get('局限与适用范围') or '未记录'} · 证据质量：{scope.get('quality') or '未评估'} · 不确定性：{scope.get('parameter_uncertainty') or '未知'}")
    lines.extend(['', '敏感性、不确定性与外部比较'])
    for row in report.get('sensitivity', []):
        ranked = [f for f in row['factors'] if f['max_absolute_change_mg_l'] is not None]
        if ranked:
            lines.append(f"{row['substance']} · 固定 {row['time_h']:g} h，±10% 扰动下变化最大的参数之一为 {ranked[0]['parameter']}。")
    lines.append((report.get('uncertainty') or {}).get('量化边界', '历史报告未记录不确定性评估。'))
    refs = (report.get('external_comparison') or {}).get('参考记录', [])
    lines.append(f'外部参考记录 {len(refs)} 条。')
    for ref in refs:
        lines.append(f"{ref['substance']} · {ref['role']} · {ref['status']} · {ref['source']}")
    lines.extend(['', '运行限制、讨论与后续工作'])
    lines.extend(f'{level} · {text}' for level, text in (report.get('preflight') or {}).get('findings', []))
    lines.extend((report.get('run_status') or {}).get('errors', []))
    lines.append(notes or '归档时未填写讨论或后续工作。')
    knowledge = report.get('pharmacology_knowledge')
    if knowledge:
        lines.append('外部知识：' + knowledge['状态'] + '。关联仅供研究核对。')
        for item in knowledge.get('来源版本', []):
            lines.append(f"{item['来源']} · {item['快照']}")
    lines.extend(['', '复现信息', revision])
    for key in ('simulator_version', 'schema_version', 'snapshot_id', 'snapshot_sha256', 'input_sha256'):
        lines.append(f"{key}：{report.get(key) or '未保存'}")
    if not detailed:
        return '\n'.join(lines)
    lines.extend(['', '完整输入、结果与证据快照', json.dumps(report, ensure_ascii=False, indent=2)])
    return '\n'.join(lines)
