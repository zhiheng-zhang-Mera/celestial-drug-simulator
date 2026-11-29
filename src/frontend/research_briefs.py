"""Local research briefs, ordered by the most recent edit."""
import sqlite3
import tkinter as tk
from src.frontend.hypotheses import open_hypotheses
from src.frontend.literature import open_literature
from src.backend.source_scope import source_scopes
from src.frontend.research_project import open_project
from pathlib import Path
from tkinter import messagebox, ttk

FIELDS = (
    '研究问题', '目的', '研究对象或人群', '条件和范围', '主要终点',
    '次要终点', '比较情景', '预期用途', '范围之外', '研究类型',
)


POPULATION_FIELDS = (
    '纳入条件', '排除条件', '人口学特征', '已记录的生理特征', '疾病或相关状态',
    '对象来源', '资料质量', '人群代表性', '适用范围', '数据层级',
    '缺失数据', '测量不确定性',
)


def open_briefs(parent, brief_id=None, on_start=None):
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
    tabs = ttk.Notebook(dialog)
    tabs.grid(row=0, column=1, columnspan=2, rowspan=len(FIELDS), sticky='nsew')
    values = {}
    for title, fields in [('研究问题', FIELDS), ('模拟设置', ('物质范围（单一或多个）', '关注的时间范围', '生理背景与外部条件', '关联项目或历史方案')), ('对象与人群', POPULATION_FIELDS),
                          ('授权与伦理', ('研究对象代号（去标识化）', '授权依据与用途范围', '伦理审批编号或说明', '数据使用条件', '允许分享的资料范围'))]:
        page = ttk.Frame(tabs)
        tabs.add(page, text=title)
        page.columnconfigure(1, weight=1)
        for row, label in enumerate(fields):
            ttk.Label(page, text=label).grid(row=row, column=0, sticky='w', padx=8)
            value = tk.StringVar(dialog)
            if label == '数据层级':
                widget = ttk.Combobox(page, textvariable=value, state='readonly',
                                      values=('未提供', '个体记录', '群体统计', '混合资料'))
                value.set('未提供')
            else:
                widget = ttk.Entry(page, textvariable=value, width=55)
            widget.grid(row=row, column=1, sticky='ew')
            values[label] = value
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
        for name, value in values.items():
            value.set(record.get(name, '未提供' if name == '数据层级' else ''))

    def select(_event):
        selected = listing.curselection()
        if selected:
            edit(rows[selected[0]])

    def save():
        nonlocal active
        record = {name: value.get().strip() for name, value in values.items()}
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
            return active, record
        except sqlite3.Error as exc:
            messagebox.showerror('保存失败', str(exc), parent=dialog)

    def start():
        saved = save()
        if saved is None:
            return
        identity, record = saved
        scopes = source_scopes(db, identity)
        dialog.destroy()
        on_start(identity, record, scopes)

    if on_start:
        ttk.Button(dialog, text='保存并关联到当前方案', command=start).grid(row=len(FIELDS)+1, column=2)

    def new():
        listing.selection_clear(0, 'end')
        edit()

    ttk.Button(dialog, text='研究假设与历史', command=lambda: open_hypotheses(dialog, db, active)).grid(row=len(FIELDS), column=1)
    ttk.Button(dialog, text='文献与研究记录', command=lambda: open_literature(dialog, db, active)).grid(row=len(FIELDS)+1, column=1)
    ttk.Button(dialog, text='项目空间', command=lambda: open_project(dialog, db, active)).grid(row=len(FIELDS)+1, column=0)
    listing.bind('<<ListboxSelect>>', select)
    ttk.Button(dialog, text='新建研究任务', command=new).grid(row=len(FIELDS), column=0)
    ttk.Button(dialog, text='保存研究任务', command=save).grid(row=len(FIELDS), column=2)
    dialog.bind('<Destroy>', lambda event: db.close() if event.widget is dialog else None)
    reload()
    if brief_id is not None:
        for index, row in enumerate(rows):
            if row[0] == brief_id:
                listing.selection_set(index)
                listing.see(index)
                edit(row)
                break
