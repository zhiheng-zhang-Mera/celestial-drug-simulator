"""Append-only hypothesis revisions attached to a local research brief."""
import json
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from uuid import uuid4

FIELDS = {
    '陈述': (),
    '记录类别': ('假设', '有来源的事实', '推断', '待验证机制'),
    '依据与来源': (),
    '成立条件': (),
    '竞争性解释': (),
    '依赖此项的结论': (),
    '审查状态': ('待验证', '修订', '否定', '保留'),
    '待补充的数据': (),
    '最薄弱的证据环节及原因': (),
    '实验或外部数据验证计划': (),
    '预期支持结果及模型影响': (),
    '预期不支持结果及模型影响': (),
    '研究进度': ('未登记计划', '拟定中', '待取得资料', '待比较', '待复核', '已结束'),
    '后续任务': (),
}


def open_hypotheses(parent, db, brief_id):
    if brief_id is None:
        messagebox.showinfo('研究假设', '请先保存或选择研究任务。', parent=parent)
        return
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS hypothesis_revisions (
            brief_id INTEGER NOT NULL, hypothesis_id TEXT NOT NULL,
            revision INTEGER NOT NULL, content TEXT NOT NULL,
            recorded TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (brief_id, hypothesis_id, revision))""")
    except sqlite3.Error as exc:
        messagebox.showerror('无法打开假设记录', str(exc), parent=parent)
        return
    win = tk.Toplevel(parent)
    win.title('研究假设与历史版本')
    win.transient(parent)
    win.grab_set()
    history = tk.Listbox(win, width=48, exportselection=False)
    history.grid(row=0, column=0, rowspan=len(FIELDS), sticky='nsew')
    inputs = {}
    for row, (label, choices) in enumerate(FIELDS.items()):
        ttk.Label(win, text=label).grid(row=row, column=1, sticky='w')
        field = tk.StringVar(win)
        inputs[label] = field
        if choices:
            widget = ttk.Combobox(win, textvariable=field, values=choices, state='readonly')
        else:
            widget = ttk.Entry(win, textvariable=field, width=58)
        widget.grid(row=row, column=2, sticky='ew')

    rows = []
    current = None

    def refresh():
        rows[:] = db.execute("""SELECT hypothesis_id, revision, content, recorded
            FROM hypothesis_revisions WHERE brief_id=? ORDER BY rowid DESC""", (brief_id,))
        history.delete(0, 'end')
        for _, revision, content, recorded in rows:
            record = json.loads(content)
            history.insert('end', f"v{revision} · {record.get('研究进度', '未登记计划')} · {record['审查状态']} · {record['陈述']} · {recorded} UTC")

    def display(item=None):
        nonlocal current
        current = item
        record = json.loads(item[2]) if item else {}
        for key, options in FIELDS.items():
            inputs[key].set(record.get(key, options[0] if options else ''))

    def select(_event):
        indexes = history.curselection()
        if indexes:
            display(rows[indexes[0]])

    def new():
        history.selection_clear(0, 'end')
        display()

    def save():
        record = {key: field.get().strip() for key, field in inputs.items()}
        if not record['陈述'] or (record['记录类别'] == '有来源的事实' and not record['依据与来源']):
            messagebox.showinfo('缺少资料', '请填写陈述，并为事实提供来源。', parent=win)
            return
        if record['研究进度'] != '未登记计划' and not record['实验或外部数据验证计划']:
            messagebox.showinfo('缺少计划', '请填写要验证的问题及拟使用的实验或外部资料。', parent=win)
            return
        identity = current[0] if current else uuid4().hex
        revision = current[1] + 1 if current else 1
        try:
            with db:
                db.execute("""INSERT INTO hypothesis_revisions
                    (brief_id,hypothesis_id,revision,content) VALUES (?,?,?,?)""",
                    (brief_id, identity, revision, json.dumps(record, ensure_ascii=False)))
        except sqlite3.IntegrityError:
            messagebox.showinfo('已有后续版本', '请从最新版本继续修订，或另建假设。', parent=win)
            return
        except sqlite3.Error as exc:
            messagebox.showerror('保存失败', str(exc), parent=win)
            return
        refresh()
        history.selection_set(0)
        display(rows[0])

    history.bind('<<ListboxSelect>>', select)
    ttk.Button(win, text='另建假设', command=new).grid(row=len(FIELDS), column=0)
    ttk.Button(win, text='保存新版本', command=save).grid(row=len(FIELDS), column=2)
    refresh()
    display()
    parent.wait_window(win)
    parent.grab_set()
