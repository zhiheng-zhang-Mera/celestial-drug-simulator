"""Local research briefs, ordered by the most recent edit."""
import sqlite3
import tkinter as tk
from src.hypotheses import open_hypotheses
from pathlib import Path
from tkinter import messagebox, ttk

FIELDS = (
    '研究问题', '目的', '研究对象或人群', '条件和范围', '主要终点',
    '次要终点', '比较情景', '预期用途', '范围之外', '研究类型',
)


def open_briefs(parent):
    import json

    folder = Path.home() / '.celestial-drug-simulator'
    try:
        folder.mkdir(exist_ok=True)
        db = sqlite3.connect(folder / 'research.sqlite')
        db.execute('CREATE TABLE IF NOT EXISTS briefs '
                   '(id INTEGER PRIMARY KEY, content TEXT NOT NULL, edited TEXT NOT NULL)')
    except (OSError, sqlite3.Error) as exc:
        messagebox.showerror('无法打开本机研究记录', str(exc), parent=parent)
        return

    dialog = tk.Toplevel(parent)
    dialog.title('研究任务 · 本机保存')
    dialog.transient(parent)
    dialog.grab_set()
    listing = tk.Listbox(dialog, width=32, exportselection=False)
    listing.grid(row=0, column=0, rowspan=len(FIELDS), sticky='nsew')
    values = []
    for index, label in enumerate(FIELDS):
        ttk.Label(dialog, text=label).grid(row=index, column=1, sticky='w', padx=8)
        value = tk.StringVar(dialog)
        ttk.Entry(dialog, textvariable=value, width=55).grid(row=index, column=2, sticky='ew')
        values.append(value)
    dialog.columnconfigure(2, weight=1)
    rows = []
    active = None

    def reload():
        rows[:] = db.execute('SELECT id, content FROM briefs ORDER BY edited DESC, id DESC')
        listing.delete(0, 'end')
        for _, content in rows:
            listing.insert('end', json.loads(content).get(FIELDS[0], ''))

    def edit(item=None):
        nonlocal active
        active, record = (None, {}) if item is None else (item[0], json.loads(item[1]))
        for name, value in zip(FIELDS, values):
            value.set(record.get(name, ''))

    def select(_event):
        selected = listing.curselection()
        if selected:
            edit(rows[selected[0]])

    def save():
        nonlocal active
        record = {name: value.get().strip() for name, value in zip(FIELDS, values)}
        if not record[FIELDS[0]]:
            messagebox.showinfo('研究任务', '请先填写研究问题。', parent=dialog)
            return
        content = json.dumps(record, ensure_ascii=False)
        try:
            with db:
                if active is None:
                    cursor = db.execute("INSERT INTO briefs(content, edited) VALUES (?, CURRENT_TIMESTAMP)", (content,))
                    saved_id = cursor.lastrowid
                else:
                    db.execute("UPDATE briefs SET content=?, edited=CURRENT_TIMESTAMP WHERE id=?", (content, active))
                    saved_id = active
            active = saved_id
            reload()
            listing.selection_set(next(i for i, row in enumerate(rows) if row[0] == active))
        except sqlite3.Error as exc:
            messagebox.showerror('保存失败', str(exc), parent=dialog)

    def new():
        listing.selection_clear(0, 'end')
        edit()

    ttk.Button(dialog, text='研究假设与历史', command=lambda: open_hypotheses(dialog, db, active)).grid(row=len(FIELDS), column=1)
    listing.bind('<<ListboxSelect>>', select)
    ttk.Button(dialog, text='新建研究任务', command=new).grid(row=len(FIELDS), column=0)
    ttk.Button(dialog, text='保存研究任务', command=save).grid(row=len(FIELDS), column=2)
    dialog.bind('<Destroy>', lambda event: db.close() if event.widget is dialog else None)
    reload()
