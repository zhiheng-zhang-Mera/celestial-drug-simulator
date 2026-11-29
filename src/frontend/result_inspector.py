"""Read-only inspection of saved simulator outputs without recomputation."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from src.backend.scenarios import compare
from src.backend.conclusion_trace import conclusions


def sections(report):
    if not isinstance(report, dict) or not all(isinstance(report.get(k), list)
                                               for k in ('entries', 'pairs', 'times_h', 'curves')):
        raise ValueError('缺少模拟报告的输入、相互作用或暴露数据。')
    entries = report['entries']
    if not all(isinstance(entry, dict) for entry in entries):
        raise ValueError('报告中的物质条目格式无效。')
    curves = report['curves']
    for curve in curves:
        if not isinstance(curve, dict) or not isinstance(curve.get('values'), list) or len(curve['values']) != len(report['times_h']):
            raise ValueError('曲线与时间轴不匹配。')
    return {
        '输入与假设': {'任务': report.get('research_task'), '物质与方案': entries,
                    '生理背景': report.get('context'), '运行检查': report.get('preflight')},
        '暴露与采样': {'相对时间 h': report['times_h'], '模型浓度 mg/L': curves, '采样说明': report.get('sampling')},
        '机制与观察证据': {'相互作用': report['pairs'], '标签资料': report.get('label_analysis'), '来源': report.get('sources')},
        '结果不确定性': report.get('uncertainty') or '该历史报告未保存分项评估。',
        '参数敏感性': report.get('sensitivity') or '无已保存的可比较扰动结果。',
        '外部参考比较': report.get('external_comparison') or '该报告未保存外部比较记录。',
        '参数集版本': report.get('parameter_set') or '该历史报告未保存独立参数集。',
        '模型说明': report.get('model_description') or '该历史报告未保存模型说明。',
        '结论依据': conclusions(report),
        '版本与解释限制': {key: report.get(key) for key in ('schema_version', 'simulator_version', 'snapshot_id',
                      'snapshot_sha256', 'validation', 'overall', 'explanation')},
    }


def inspect_report(parent, report, historical=False):
    current = sections(report)
    previous = None
    if historical:
        filename = filedialog.askopenfilename(parent=parent, title='选择用于对照的历史报告',
                                              filetypes=[('模拟报告 JSON', '*.json')])
        if not filename:
            return
        try:
            previous = sections(json.loads(Path(filename).read_text(encoding='utf-8-sig')))
        except (OSError, ValueError, RecursionError) as exc:
            messagebox.showerror('无法比较历史报告', str(exc), parent=parent)
            return
    win = tk.Toplevel(parent)
    win.title('历史与当前结果' if previous else '本次报告明细')
    if previous:
        ttk.Label(win, text='− 历史报告，+ 当前报告。模型、快照或采样时间不同会影响解释。').pack(anchor='w')
    tabs = ttk.Notebook(win)
    tabs.pack(fill='both', expand=True)
    for label, value in current.items():
        text = ScrolledText(tabs, width=96, height=28, wrap='word')
        tabs.add(text.frame, text=label)
        content = (compare(previous[label], value, '历史报告', '当前报告') if previous
                   else json.dumps(value, ensure_ascii=False, indent=2))
        text.insert('end', content)
        text.configure(state='disabled')
