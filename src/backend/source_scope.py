"""Compare explicitly recorded source conditions with the active regimen and brief."""
import json

SCOPE_FIELDS = ('适用物质', '适用制剂', '给药途径代码', '适用人群', '生理或疾病条件',
                '观察时间范围', '研究终点', '数据采集方法', '局限与适用范围')


def source_scopes(db, brief_id):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='literature_notes'").fetchone():
        return []
    scopes = []
    for identity, raw in db.execute('SELECT id,content FROM literature_notes WHERE brief_id=? ORDER BY id', (brief_id,)):
        note = json.loads(raw)
        scopes.append(dict(id=identity, title=note['文献题名'], citation=note.get('引用信息或标识符'),
                           data_state=note.get('数据治理状态'), conclusion_state=note.get('结论治理状态'),
                           risk=note.get('风险类别'), quality=note.get('研究设计质量与依据'),
                           conflict_note=note.get('支持或冲突的文献及理由'),
                           parameter_uncertainty=note.get('参数不确定性'),
                           dependent_conclusion=note.get('依赖本条的研究结论'), parameter=note.get('依赖本条的参数'),
                           fields={key: note.get(key, '') for key in SCOPE_FIELDS}))
    return scopes


def compare(scopes, brief, entries):
    findings = []
    for scope in scopes:
        fields = scope['fields']
        substance = fields['适用物质'].strip().casefold()
        matches = [e for e in entries if substance and substance in
                   (e['name'].casefold(), str(e.get('compound_id', '')).casefold())]
        issues = []
        if not matches:
            issues.append('来源物质缺失或未与当前条目精确对应。')
        for entry in matches:
            route = fields['给药途径代码']
            if route and route != entry['route']:
                issues.append(f"{entry['name']} 途径超出资料范围：{entry['route']} / 来源 {route}。")
            preparation = entry.get('preparation') or (entry.get('parameter_source') or {}).get('formulation')
            if fields['适用制剂'] and preparation != fields['适用制剂']:
                issues.append(f"{entry['name']} 的制剂一致性待核对。")
        for key, task_key in [('适用人群', '研究对象或人群'), ('观察时间范围', '关注的时间范围'),
                              ('生理或疾病条件', '疾病或相关状态'), ('研究终点', '主要终点')]:
            source, task = fields[key], brief.get(task_key)
            if source and task and source.strip().casefold() != task.strip().casefold():
                issues.append(f'{key}需核对：资料「{source}」，任务「{task}」。')
            elif source and not task:
                issues.append(f'当前任务缺少用于核对「{key}」的说明。')
        missing = [key for key in SCOPE_FIELDS if not fields[key]]
        findings.append(dict(source=scope, differences=issues, missing=missing))
    return findings
