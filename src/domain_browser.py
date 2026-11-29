import json
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from src.domain_registry import LABELS, discover


def open_domains(parent, catalog):
    modules, issues = discover(catalog)
    win = tk.Toplevel(parent)
    win.title('领域资料与覆盖范围')
    ttk.Label(win, text='共享功能：任务、方案、运行检查和报告均可独立使用。').pack(anchor='w')
    view = ScrolledText(win, width=85, height=25, wrap='word')
    view.pack(fill='both', expand=True)
    for module in modules:
        view.insert('end', module['name'] + '\n')
        for key, label in LABELS.items():
            value = module[key]
            view.insert('end', f"{label}：{('、'.join(value) if isinstance(value, list) else value) or '未登记'}\n")
        view.insert('end', f"可查来源记录 {len(module['available'])} 条；缺失引用：{'、'.join(module['missing']) or '无'}\n")
        for study in module['available']:
            view.insert('end', json.dumps(study, ensure_ascii=False, indent=2) + '\n')
    if not modules:
        view.insert('end', '尚无可加载的领域资料。\n')
    view.insert('end', '\n'.join(issues))
    view.configure(state='disabled')
