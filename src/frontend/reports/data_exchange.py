"""Local JSON exchange for current report inputs and literature notes."""
import json
from pathlib import Path
from tkinter import filedialog, messagebox


def choose_json(parent):
    path = filedialog.askopenfilename(parent=parent, filetypes=[('JSON', '*.json')])
    if not path:
        return None
    value = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(value, dict):
        raise ValueError('文件顶层须为带版本标识的 JSON 对象。')
    return value


def import_report(parent, regimen, navigate):
    from src.application.services.reports import normalize_context
    from src.frontend.regimen.regimen_ui import editor_item
    from src.application.services.reports import simulate

    try:
        report = choose_json(parent)
        if report is None:
            return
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
        simulate(rows, context, inspect_only=True)
        task = inputs.get('task')
        if task is not None:
            if not isinstance(task, dict) or not isinstance(task.get('description'), dict) or not isinstance(task['description'].get('研究问题'), str):
                raise ValueError('研究任务缺少有效的问题说明。')
            task = {'description': task['description'], 'imported_brief_id': task.get('brief_id')}
        if not messagebox.askokcancel('导入研究输入', f'用文件中的 {len(rows)} 个物质、基线及任务说明替换当前编辑内容？历史结果仍保存在原文件中。', parent=parent):
            return
        regimen.rows, regimen.context, regimen.task_snapshot = rows, context, task
        regimen.scenario_id = None
        regimen.refresh()
        navigate('regimen')
    except (ValueError, KeyError, OSError, TypeError, AttributeError, OverflowError, RecursionError) as exc:
        messagebox.showerror('报告输入未导入', str(exc), parent=parent)
