"""Save, branch and compare local research scenarios."""
from src.application.services.research_session import open_session
from src.application.services.regimen import (
    prepare_scenarios,
    records as scenarios,
    scenario_dialog_get_scenario,
    scenario_dialog_insert_scenario,
    scenario_dialog_scenarios,
)
import json
from src.infrastructure.persistence.errors import StorageError
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText


def open_scenarios(parent, connect, regimen, navigate):
    try:
        db = open_session(connect, prepare_scenarios)
    except (OSError, StorageError) as exc:
        messagebox.showerror('无法打开情景', str(exc), parent=parent)
        return
    win = tk.Toplevel(parent)
    win.title('本机研究情景')
    win.transient(parent.winfo_toplevel())
    win.grab_set()
    win.bind('<Destroy>', lambda event: db.close() if event.widget is win else None)
    ttk.Label(win, text='情景保存在本机，包含方案、生理资料和研究任务说明。').pack(anchor='w')
    listing = tk.Listbox(win, width=88, height=8, selectmode='extended', exportselection=False)
    listing.pack(fill='x')
    title = tk.StringVar(win)
    notes = tk.StringVar(win)
    for label, var in [('新情景名称', title), ('说明', notes)]:
        row = ttk.Frame(win)
        row.pack(fill='x')
        ttk.Label(row, text=label).pack(side='left')
        ttk.Entry(row, textvariable=var).pack(side='left', fill='x', expand=True)
    output = ScrolledText(win, height=14, wrap='none', state='disabled')
    output.pack(fill='both', expand=True)
    ids = []

    def inputs():
        return dict(rows=regimen.rows, context=regimen.context, task=regimen.task_snapshot)

    def refresh():
        ids.clear()
        listing.delete(0, 'end')
        for identity, ancestor, name, note, date in scenario_dialog_scenarios(db):
            ids.append(identity)
            origin = f' · 源自 #{ancestor}' if ancestor else ''
            listing.insert('end', f'#{identity} {name}{origin} · {date} UTC · {note}')

    def save():
        name = title.get().strip()
        if not name:
            messagebox.showinfo('情景名称', '请为新快照命名。', parent=win)
            return
        try:
            row = scenario_dialog_insert_scenario(db, (getattr(regimen, 'scenario_id', None), name, notes.get(), scenarios.serialize(inputs())))
            regimen.scenario_id = row
            refresh()
            listing.selection_set(0)
            title.set('')
            notes.set('')
        except (ValueError, StorageError) as exc:
            messagebox.showerror('情景保存失败', str(exc), parent=win)

    def read(index):
        row = scenario_dialog_get_scenario(db, (ids[index],))
        return row[0], json.loads(row[1])

    def action(restore=False, template=False):
        selected = listing.curselection()
        if len(selected) not in ((1,) if restore else (1, 2)):
            messagebox.showinfo('选择情景', '请选择一个情景，或选两个情景进行比较。', parent=win)
            return
        try:
            name, stored = read(selected[0])
            other_name, other = read(selected[1]) if len(selected) == 2 else ('当前方案', inputs())
            delta = scenarios.compare(stored, other, name, other_name)
            output.configure(state='normal')
            output.delete('1.0', 'end')
            output.insert('1.0', delta)
            output.configure(state='disabled')
            if template:
                if messagebox.askokcancel('套用方案模板', f'从「{name}」复制给药条目到当前方案？当前生理基线和研究任务继续使用。', parent=win):
                    regimen.rows = stored['rows']
                    regimen.scenario_id = ids[selected[0]]
                    regimen.refresh()
                    win.destroy()
                    navigate('regimen')
                return
            if restore and messagebox.askokcancel('恢复情景', f'用「{name}」替换当前方案、基线和任务？未保存的当前更改将丢失。', parent=win):
                rows, context, task = stored['rows'], stored['context'], stored['task']
                regimen.rows, regimen.context, regimen.task_snapshot = rows, context, task
                regimen.scenario_id = ids[selected[0]]
                regimen.refresh()
                regimen.status.set(f'已恢复「{name}」。编辑后另存即可建立分支。')
                win.destroy()
                navigate('regimen')
        except (ValueError, KeyError, StorageError) as exc:
            messagebox.showerror('无法读取情景', str(exc), parent=win)

    controls = ttk.Frame(win)
    controls.pack(fill='x')
    for label, callback in [('另存当前输入', save), ('比较输入', action), ('仅套用方案模板', lambda: action(True, True)), ('恢复所选情景', lambda: action(True))]:
        ttk.Button(controls, text=label, command=callback).pack(side='left')
    refresh()
