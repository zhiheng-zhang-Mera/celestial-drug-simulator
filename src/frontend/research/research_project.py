"""Browse the saved evidence and run artifacts belonging to one research brief."""
from src.application.services.research import (
    records,
    research_project_ensure_materials,
    research_project_insert_material,
)
import json
from src.infrastructure.persistence.errors import StorageError
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
from src.frontend.research.project_review import open_review


def open_project(parent, db, brief_id):
    if brief_id is None:
        messagebox.showinfo('项目空间', '请先选择或保存研究任务。', parent=parent)
        return
    research_project_ensure_materials(db)
    win = tk.Toplevel(parent)
    win.title(f'研究项目空间 · #{brief_id}')
    win.transient(parent)
    win.grab_set()
    listing = tk.Listbox(win, width=75, height=8, exportselection=False)
    listing.pack(fill='x')
    view = ScrolledText(win, width=85, height=15, wrap='word', state='disabled')
    view.pack(fill='both', expand=True)
    items = []

    def refresh():
        items[:] = records(db, brief_id)
        listing.delete(0, 'end')
        for kind, title, _ in items:
            listing.insert('end', f'{kind} · {title}')

    def show(_event):
        selected = listing.curselection()
        if selected:
            payload = items[selected[0]][2]
            view.configure(state='normal')
            view.delete('1.0', 'end')
            view.insert('end', payload if isinstance(payload, str) else json.dumps(payload, indent=2, ensure_ascii=False))
            view.configure(state='disabled')

    bar = ttk.Frame(win)
    bar.pack(fill='x')
    kind = tk.StringVar(win, value='数据集')
    title = tk.StringVar(win)
    ttk.Combobox(bar, textvariable=kind, state='readonly', values=('数据集', '讨论', '待解决问题'), width=12).pack(side='left')
    ttk.Label(bar, text='标题').pack(side='left')
    ttk.Entry(bar, textvariable=title).pack(side='left', fill='x', expand=True)
    ttk.Label(win, text='数据来源、位置和版本，或讨论内容').pack(anchor='w')
    detail = tk.Text(win, width=75, height=3)
    detail.pack(fill='x')

    def add():
        name, body = title.get().strip(), detail.get('1.0', 'end-1c').strip()
        if not name or not body:
            messagebox.showinfo('项目资料', '请填写标题和内容。', parent=win)
            return
        try:
            research_project_insert_material(db, (brief_id, kind.get(), name, body))
        except StorageError as exc:
            messagebox.showerror('无法保存资料', str(exc), parent=win)
            return
        title.set('')
        detail.delete('1.0', 'end')
        refresh()

    def review():
        selected = listing.curselection()
        if not selected or items[selected[0]][0] == '审查历史':
            messagebox.showinfo('项目审查', '请先选择要审查的项目资料。', parent=win)
            return
        open_review(win, db, brief_id, items[selected[0]])
        refresh()

    ttk.Button(bar, text='审查所选资料', command=review).pack(side='left')
    listing.bind('<<ListboxSelect>>', show)
    ttk.Button(bar, text='登记项目资料', command=add).pack(side='left')
    refresh()
    parent.wait_window(win)
    parent.grab_set()
