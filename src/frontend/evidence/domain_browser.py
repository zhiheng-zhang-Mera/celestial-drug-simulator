import json
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from src.application.services.evidence import LABELS, discover


def open_domains(parent, catalog):
    modules, issues = discover(catalog)
    win = tk.Toplevel(parent)
    win.title('领域资料与覆盖范围')
    ttk.Label(win, text='共享功能：任务、方案、运行检查和报告均可独立使用。').pack(anchor='w')
    view = ScrolledText(win, width=85, height=25, wrap='word')
    view.pack(fill='both', expand=True)
    details = tk.BooleanVar(win, value=False)

    def refresh():
        view.configure(state='normal')
        view.delete('1.0', 'end')
        populate(view, modules, issues, details.get())
        view.configure(state='disabled')

    ttk.Checkbutton(win, text='展开原始研究记录', variable=details, command=refresh).pack(anchor='w')
    refresh()


def populate(view, modules, issues, details):
    for module in modules:
        view.insert('end', module['name'] + '\n')
        for key, label in LABELS.items():
            value = module[key]
            view.insert('end', f"{label}：{('、'.join(value) if isinstance(value, list) else value) or '未登记'}\n")
        view.insert('end', f"可查来源记录 {len(module['available'])} 条；缺失引用：{'、'.join(module['missing']) or '无'}\n")
        for study in module['available'] if details else ():
            view.insert('end', json.dumps(study, ensure_ascii=False, indent=2) + '\n')
    view.insert('end', '\n候选研究方向（尚待评估，不代表已支持，顺序不表示优先级）\n')
    for direction in ('一般药理与药代动力学', '心血管药理', '内分泌与生殖系统', '代谢与体重调节',
                      '神经与精神药理', '免疫与炎症', '肿瘤药理', '感染与抗微生物治疗',
                      '皮肤与组织药理', '肝肾功能与药物处置', '营养、补充剂和食物相关相互作用'):
        view.insert('end', f'· {direction}\n')
    if not modules:
        view.insert('end', '尚无可加载的领域资料。\n')
    view.insert('end', '\n'.join(issues))
    view.configure(state='disabled')
