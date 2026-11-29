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
    from src.application.services.reports import restore_inputs

    try:
        report = choose_json(parent)
        if report is None:
            return
        rows, context, task = restore_inputs(report)
        if not messagebox.askokcancel('导入研究输入', f'用文件中的 {len(rows)} 个物质、基线及任务说明替换当前编辑内容？历史结果仍保存在原文件中。', parent=parent):
            return
        regimen.rows, regimen.context, regimen.task_snapshot = rows, context, task
        regimen.scenario_id = None
        regimen.refresh()
        navigate('regimen')
    except (ValueError, KeyError, OSError, TypeError, AttributeError, OverflowError, RecursionError) as exc:
        messagebox.showerror('报告输入未导入', str(exc), parent=parent)
