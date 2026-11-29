"""Browse the saved evidence and run artifacts belonging to one research brief."""
import json
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
from src.frontend.project_review import open_review


def records(db, brief_id):
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    brief = json.loads(db.execute('SELECT content FROM briefs WHERE id=?', (brief_id,)).fetchone()[0])
    yield '研究问题与人群', brief['研究问题'], brief
    if 'literature_notes' in tables:
        for key, raw in db.execute('SELECT id,content FROM literature_notes WHERE brief_id=? ORDER BY id', (brief_id,)):
            note = json.loads(raw)
            yield '文献', f"#{key} {note['文献题名']}", note
    if 'hypothesis_revisions' in tables:
        seen_hypotheses = set()
        for key, version, raw in db.execute('SELECT hypothesis_id,revision,content FROM hypothesis_revisions WHERE brief_id=? ORDER BY rowid DESC', (brief_id,)):
            note = json.loads(raw)
            if key not in seen_hypotheses and note.get('实验或外部数据验证计划'):
                yield '当前验证计划', f"{note.get('研究进度', '未登记计划')} · {note['陈述']}", {
                    '假设标识': key, '版本': version, **note}
            seen_hypotheses.add(key)
            yield '假设', f"v{version} {note['陈述']}", dict(note, hypothesis_id=key)
    if 'scenarios' in tables:
        for title, raw in db.execute('SELECT title,inputs FROM scenarios ORDER BY id DESC'):
            scenario = json.loads(raw)
            if (scenario.get('task') or {}).get('brief_id') == brief_id:
                yield '情景', title, scenario
    if 'report_archive' in tables:
        for title, raw in db.execute('SELECT title,payload FROM report_archive ORDER BY id DESC'):
            report = json.loads(raw)
            if (report.get('research_task') or {}).get('brief_id') == brief_id:
                yield '报告', title, report
                yield '模型与参数', title, {'模型': report.get('model_description'), '参数集': report.get('parameter_set')}
    if 'project_reviews' in tables:
        for target, owner, state, reason, recorded in db.execute(
                'SELECT target,owner,state,reason,recorded FROM project_reviews WHERE brief_id=? ORDER BY id DESC', (brief_id,)):
            kind, title, payload = json.loads(target)
            yield '审查历史', f'{state} · {title}', dict(责任人=owner, 状态=state, 意见=reason,
                                                   时间=recorded, 目标类型=kind, 原始版本=payload)
    for kind, title, detail in db.execute('SELECT kind,title,detail FROM project_materials WHERE brief_id=? ORDER BY id DESC', (brief_id,)):
        yield kind, title, detail


def open_project(parent, db, brief_id):
    if brief_id is None:
        messagebox.showinfo('项目空间', '请先选择或保存研究任务。', parent=parent)
        return
    db.execute("""CREATE TABLE IF NOT EXISTS project_materials (
        id INTEGER PRIMARY KEY, brief_id INTEGER NOT NULL, kind TEXT NOT NULL,
        title TEXT NOT NULL, detail TEXT NOT NULL)""")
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
            with db:
                db.execute('INSERT INTO project_materials(brief_id,kind,title,detail) VALUES (?,?,?,?)',
                           (brief_id, kind.get(), name, body))
        except sqlite3.Error as exc:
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
