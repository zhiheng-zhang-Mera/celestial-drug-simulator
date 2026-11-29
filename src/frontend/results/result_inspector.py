"""Read-only inspection of saved simulator outputs without recomputation."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from src.application.services.results import sections, compare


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
