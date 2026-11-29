"""Append-only local report snapshots."""
from src.application.services.research_session import open_session
from src.application.services.reports import (
    affected_reports, exportable_report,
    reassessment,
    render as render_peer_report,
    report_archive_ensure_archive,
    report_archive_get_report,
    report_archive_insert_report,
    report_archive_report_detail,
    report_archive_reports,
)
from contextlib import closing
import json
from src.infrastructure.persistence.errors import StorageError
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

from src.frontend.results.result_inspector import inspect_report
from tkinter.scrolledtext import ScrolledText


def archive_window(parent, connect, regimen, catalog_id, navigate=None):
    try:
        db = open_session(connect, report_archive_ensure_archive)
    except (StorageError, OSError) as exc:
        messagebox.showerror('无法打开报告档案', str(exc), parent=parent)
        return
    win = tk.Toplevel(parent)
    win.title('本机报告档案')
    win.transient(parent.winfo_toplevel())
    win.grab_set()
    win.bind('<Destroy>', lambda event: db.close() if event.widget is win else None)
    listing = tk.Listbox(win, width=92, height=10, exportselection=False)
    listing.pack(fill='both', expand=True)
    fields = []
    for label in ('标题', '标签', '备注'):
        row = ttk.Frame(win)
        row.pack(fill='x')
        ttk.Label(row, text=label).pack(side='left')
        value = tk.StringVar(win)
        fields.append(value)
        ttk.Entry(row, textvariable=value).pack(side='left', expand=True, fill='x')
    ids = []

    def refresh():
        ids.clear()
        listing.delete(0, 'end')
        for identity, title, tags, saved in report_archive_reports(db):
            ids.append(identity)
            listing.insert('end', f'#{identity} · {saved} UTC · {title} · {tags}')

    def save():
        title, tags, notes = (field.get().strip() for field in fields)
        if regimen.result is None or not title:
            messagebox.showinfo('报告归档', '请先完成模拟并填写标题。', parent=win)
            return
        try:
            report_archive_insert_report(db, (title, tags, notes, json.dumps(regimen.result, ensure_ascii=False, allow_nan=False)))
            refresh()
            listing.selection_set(0)
        except (StorageError, ValueError) as exc:
            messagebox.showerror('归档失败', str(exc), parent=win)

    def handle(action):
        chosen = listing.curselection()
        if not chosen:
            messagebox.showinfo('报告档案', '请先选择一份历史报告。', parent=win)
            return
        try:
            title, tags, notes, saved, raw = report_archive_get_report(db, (ids[chosen[0]],))
            report = json.loads(raw)
            revision = reassessment(report, catalog_id)
            if action == 'inspect':
                inspect_report(win, report)
            elif action in ('summary', 'full'):
                viewer = tk.Toplevel(win)
                viewer.title(title + (' · 摘要' if action == 'summary' else ' · 详情'))
                body = ScrolledText(viewer, width=90, height=32, wrap='word')
                body.pack(fill='both', expand=True)
                body.insert('end', render_peer_report(title, tags, notes, saved, revision, report, detailed=action == 'full'))
                body.configure(state='disabled')
                viewer.transient(win)
                viewer.grab_set()
                win.wait_window(viewer)
                win.grab_set()
            elif action == 'copy':
                inputs = report.get('run_inputs')
                if not inputs:
                    raise ValueError('此旧报告缺少原始输入快照，无法还原。')
                if messagebox.askokcancel('复制到编辑器', '用报告输入替换当前编辑中的方案和基线？', parent=win):
                    regimen.rows, regimen.context = inputs['rows'], inputs['context']
                    regimen.task_snapshot = inputs.get('task')
                    regimen.scenario_id = None
                    regimen.refresh()
                    win.destroy()
                    if navigate:
                        navigate('regimen')
            else:
                if not messagebox.askokcancel('导出内容检查', '文本报告包含研究问题、完整基线、方案、备注及证据快照。请确认保存位置和分享范围。', parent=win):
                    return
                path = filedialog.asksaveasfilename(parent=win, defaultextension='.txt', filetypes=[('文本报告', '*.txt')])
                if not path:
                    return
                content = render_peer_report(title, tags, notes, saved, revision, exportable_report(report))
                Path(path).write_text(content, encoding='utf-8')
        except (OSError, StorageError, ValueError, KeyError) as exc:
            messagebox.showerror('报告操作失败', str(exc), parent=win)

    def detail(_event):
        index = listing.curselection()
        if index:
            title, tags, notes, raw = report_archive_report_detail(db, (ids[index[0]],))
            for field, value in zip(fields, (title, tags, notes)):
                field.set(value)
            status.set(reassessment(json.loads(raw), catalog_id))

    listing.bind('<<ListboxSelect>>', detail)
    status = tk.StringVar(win, value='保存的快照包含本次方案、生理资料、运行结果和证据，仅存于本机。')
    ttk.Label(win, textvariable=status).pack(anchor='w')
    search = ttk.Frame(win)
    search.pack(fill='x')
    query = tk.StringVar(win)
    ttk.Label(search, text='来源、参数或机制名称').pack(side='left')
    ttk.Entry(search, textvariable=query).pack(side='left', expand=True, fill='x')

    def trace_changes():
        if not query.get().strip():
            return
        hits = affected_reports(db, query.get())
        viewer = tk.Toplevel(win)
        viewer.title('可能受影响的归档结论')
        body = ScrolledText(viewer, width=85, height=18, wrap='word')
        body.pack(fill='both', expand=True)
        body.insert('end', '\n'.join(hits) or '归档结论的已记录依赖中未找到匹配项。旧报告可能缺少完整追踪字段。')
        body.configure(state='disabled')
        viewer.transient(win)
        viewer.grab_set()
        win.wait_window(viewer)
        win.grab_set()

    ttk.Button(search, text='反查受影响的结论', command=trace_changes).pack(side='left')
    bar = ttk.Frame(win)
    bar.pack(fill='x')
    for label, callback in [('归档当前结果', save), ('摘要', lambda: handle('summary')), ('详细报告', lambda: handle('full')), ('查看历史快照', lambda: handle('inspect')),
                            ('复制为新任务', lambda: handle('copy')), ('导出文本报告', lambda: handle('export'))]:
        ttk.Button(bar, text=label, command=callback).pack(side='left')
    refresh()
