"""Append-only reviews for a frozen project item and explicit public excerpts."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText


def open_review(parent, db, brief_id, item):
    kind, title, payload = item
    snapshot = json.dumps(item, ensure_ascii=False, sort_keys=True)
    version = hashlib.sha256(snapshot.encode()).hexdigest()
    db.execute("""CREATE TABLE IF NOT EXISTS project_reviews (
        id INTEGER PRIMARY KEY, brief_id INTEGER NOT NULL, version TEXT NOT NULL,
        target TEXT NOT NULL, owner TEXT NOT NULL, state TEXT NOT NULL, reason TEXT NOT NULL,
        excerpt TEXT NOT NULL, recorded TEXT DEFAULT CURRENT_TIMESTAMP)""")
    win = tk.Toplevel(parent)
    win.title(f'项目审查 · {kind} · {title}')
    win.transient(parent)
    win.grab_set()
    history = tk.Listbox(win, width=85, height=6, exportselection=False)
    history.pack(fill='x')
    rows = []
    state = tk.StringVar(win, value='待分工')
    owner = tk.StringVar(win)
    bar = ttk.Frame(win)
    bar.pack(fill='x')
    ttk.Label(bar, text='责任人').pack(side='left')
    ttk.Entry(bar, textvariable=owner).pack(side='left')
    ttk.Combobox(bar, state='readonly', textvariable=state,
                 values=('待分工', '审核中', '提出异议', '待修改', '待复核', '已复核')).pack(side='left')
    ttk.Label(win, text='任务、评论或修改理由（仅本机）').pack(anchor='w')
    reason = ScrolledText(win, height=4)
    reason.pack(fill='x')
    ttk.Label(win, text='可分享摘录（自行填写并移除姓名、标识及敏感信息）').pack(anchor='w')
    excerpt = ScrolledText(win, height=4)
    excerpt.pack(fill='x')

    def refresh():
        rows[:] = db.execute("""SELECT owner,state,reason,excerpt,recorded FROM project_reviews
            WHERE brief_id=? AND version=? ORDER BY id DESC""", (brief_id, version))
        history.delete(0, 'end')
        for person, status, _, _, date in rows:
            history.insert('end', f'{date} UTC · {status} · {person}')

    def select(_event):
        if history.curselection():
            person, status, text, public, _ = rows[history.curselection()[0]]
            owner.set(person)
            state.set(status)
            for widget, value in ((reason, text), (excerpt, public)):
                widget.delete('1.0', 'end')
                widget.insert('end', value)

    def save():
        person, text = owner.get().strip(), reason.get('1.0', 'end-1c').strip()
        if not person or not text:
            messagebox.showinfo('缺少审查记录', '请填写责任人和意见或修改理由。', parent=win)
            return
        try:
            with db:
                db.execute("""INSERT INTO project_reviews(brief_id,version,target,owner,state,reason,excerpt)
                    VALUES (?,?,?,?,?,?,?)""", (brief_id, version, snapshot, person, state.get(), text,
                                               excerpt.get('1.0', 'end-1c').strip()))
            refresh()
        except sqlite3.Error as exc:
            messagebox.showerror('审查保存失败', str(exc), parent=win)

    def export():
        public = excerpt.get('1.0', 'end-1c').strip()
        if not public:
            messagebox.showinfo('分享摘录', '请先填写可分享摘录。', parent=win)
            return
        if not messagebox.askokcancel('核对将导出的全文', '请核对对象去标识化、研究授权和来源再分发许可。导出全文如下：\n\n' + public, parent=win):
            return
        path = filedialog.asksaveasfilename(parent=win, defaultextension='.txt', filetypes=[('文本', '*.txt')])
        if path:
            try:
                Path(path).write_text(public, encoding='utf-8')
            except OSError as exc:
                messagebox.showerror('导出失败', str(exc), parent=win)

    history.bind('<<ListboxSelect>>', select)
    ttk.Button(bar, text='追加审查记录', command=save).pack(side='left')
    ttk.Button(bar, text='预览并导出摘录', command=export).pack(side='left')
    refresh()
    parent.wait_window(win)
    parent.grab_set()
