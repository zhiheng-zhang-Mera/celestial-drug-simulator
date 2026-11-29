"""Manage isolated, local research-subject profiles."""
import json
import sqlite3
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from src.backend.context import normalize_context
from src.frontend.context_dialog import edit_context


def open_profiles(parent, connect, regimen):
    try:
        db = connect()
        db.execute("""CREATE TABLE IF NOT EXISTS subject_profiles (
            id INTEGER PRIMARY KEY, alias TEXT NOT NULL UNIQUE, context TEXT NOT NULL,
            edited TEXT NOT NULL)""")
    except (OSError, sqlite3.Error) as exc:
        messagebox.showerror('无法打开档案', str(exc), parent=parent)
        return
    win = tk.Toplevel(parent)
    win.title('研究对象档案 · 本机')
    win.transient(parent.winfo_toplevel())
    win.grab_set()
    win.bind('<Destroy>', lambda event: db.close() if event.widget is win else None)
    ttk.Label(win, text='请用研究代号识别对象。每份档案独立保存，可选用其副本作为当前方案的基线。').pack(anchor='w')
    listing = tk.Listbox(win, width=76, height=10, exportselection=False)
    listing.pack(fill='both', expand=True)
    rows = []

    def refresh(selected_id=None):
        rows[:] = db.execute('SELECT id,alias,context,edited FROM subject_profiles ORDER BY edited DESC,id DESC')
        listing.delete(0, 'end')
        for index, (identity, alias, _, edited) in enumerate(rows):
            listing.insert('end', f'{alias} · {edited}')
            if identity == selected_id:
                listing.selection_set(index)

    def selected():
        index = listing.curselection()
        if not index:
            messagebox.showinfo('研究对象档案', '请先选择研究对象。', parent=win)
            return None
        return rows[index[0]]

    def edit(new=False):
        if new:
            alias = simpledialog.askstring('新建对象', '本机唯一研究代号', parent=win)
            if not alias or not alias.strip():
                return
            identity, alias, draft = None, alias.strip(), {}
        else:
            row = selected()
            if not row:
                return
            identity, alias, raw, _ = row
            draft = json.loads(raw)

        def save(value):
            now = datetime.now(timezone.utc).isoformat(timespec='seconds')
            raw = json.dumps(value, ensure_ascii=False, allow_nan=False)
            try:
                with db:
                    if identity is None:
                        cursor = db.execute('INSERT INTO subject_profiles(alias,context,edited) VALUES (?,?,?)',
                                            (alias, raw, now))
                        saved = cursor.lastrowid
                    else:
                        db.execute('UPDATE subject_profiles SET context=?,edited=? WHERE id=?', (raw, now, identity))
                        saved = identity
            except sqlite3.Error as exc:
                raise ValueError(f'档案保存失败，请核对研究代号：{exc}') from exc
            refresh(saved)

        dialog = edit_context(win, draft, save)
        dialog.title(f'研究对象 · {alias}')
        win.wait_window(dialog)
        win.grab_set()

    def use():
        row = selected()
        if not row:
            return
        _, alias, raw, _ = row
        if not messagebox.askokcancel('使用对象档案', f'用「{alias}」的全部基线替换当前方案的基线？', parent=win):
            return
        context = json.loads(raw)
        normalize_context(context)
        regimen.context = context
        regimen.invalidate()
        if regimen.body:
            regimen.body.render()
        regimen.status.set(f'已载入「{alias}」的基线副本。')
        win.destroy()
        parent.refresh()

    def export():
        row = selected()
        if not row:
            return
        _, alias, raw, edited = row
        if not messagebox.askokcancel('导出个人资料', '文件含研究代号及填写的生理、基因或测量资料。继续保存到本机？', parent=win):
            return
        path = filedialog.asksaveasfilename(parent=win, defaultextension='.json', filetypes=[('JSON', '*.json')])
        if path:
            try:
                payload = dict(schema='subject-profile/1', alias=alias, edited=edited, context=json.loads(raw))
                Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
            except OSError as exc:
                messagebox.showerror('档案导出失败', str(exc), parent=win)

    def remove():
        row = selected()
        if row and messagebox.askyesno('删除本机档案', f'永久删除「{row[1]}」？已复制到方案、报告或导出文件的资料须分别管理。', parent=win):
            try:
                with db:
                    db.execute('DELETE FROM subject_profiles WHERE id=?', (row[0],))
            except sqlite3.Error as exc:
                messagebox.showerror('档案删除失败', str(exc), parent=win)
            refresh()

    bar = ttk.Frame(win)
    bar.pack(fill='x')
    for label, callback in [('新建空白档案', lambda: edit(True)), ('编辑所选', edit),
                            ('用于当前方案', use), ('导出所选', export), ('删除所选', remove)]:
        ttk.Button(bar, text=label, command=callback).pack(side='left')
    refresh()
