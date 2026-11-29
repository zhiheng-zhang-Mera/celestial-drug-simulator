"""Browse independent substance sources and keep local product records."""
import json
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from uuid import uuid4

from src.external.drug_library import profile_for
from src.external.pharmacopoeia import load_entries

FIELDS = ('名称', '商品名及别名', '活性成分与标签含量', '剂型、浓度及途径', '母体或活性代谢物标识',
          '来源与原文位置', '资料状态', '冲突或缺失说明')
STATES = ('待审核', '资料缺失', '存在冲突', '已过期', '已撤回')


def open_catalog(parent, connect, catalog):
    try:
        index = load_entries()
        db = connect()
        db.execute("""CREATE TABLE IF NOT EXISTS substance_sources
                    (id INTEGER PRIMARY KEY, identity TEXT NOT NULL, payload TEXT NOT NULL)""")
    except (sqlite3.Error, ValueError, OSError) as exc:
        messagebox.showerror('目录读取失败', str(exc), parent=parent)
        return
    win = tk.Toplevel(parent)
    win.title('物质目录与来源对照')
    win.bind('<Destroy>', lambda event: db.close() if event.widget is win else None)
    bar = ttk.Frame(win)
    bar.pack(fill='x')
    query = tk.StringVar(win)
    scope = tk.StringVar(win, value='全部')
    ttk.Label(bar, text='名称、成分或来源').pack(side='left')
    ttk.Entry(bar, textvariable=query).pack(side='left')
    ttk.Combobox(bar, state='readonly', values=('全部', '含本地资料', *STATES),
                 textvariable=scope, width=14).pack(side='left')
    listing = tk.Listbox(win, width=78, height=7, exportselection=False)
    listing.pack(fill='x')
    panels = ttk.Panedwindow(win, orient='horizontal')
    panels.pack(fill='both', expand=True)
    displays = []
    for title in ('目录与公开来源', '本地登记的独立来源'):
        pane = ttk.Labelframe(panels, text=title)
        panels.add(pane, weight=1)
        view = ScrolledText(pane, width=43, height=14, wrap='word', state='disabled')
        view.pack(fill='both', expand=True)
        displays.append(view)
    visible = []

    def details():
        pick = listing.curselection()
        item = visible[pick[0]] if pick else None
        for view, content in zip(displays, item[2:] if item else ([], [])):
            view.configure(state='normal')
            view.delete('1.0', 'end')
            view.insert('end', '\n\n'.join(json.dumps(x, ensure_ascii=False, indent=2) for x in content)
                        or '尚无该来源资料')
            view.configure(state='disabled')

    def refresh(*_):
        records = {}
        source_map = {s['id']: s for s in catalog['sources']}
        for entry in index:
            key = entry['identity']
            public = [entry]
            profile = profile_for(key)
            if profile:
                public.append(profile)
            compound = catalog['compounds'].get(key)
            if compound:
                public.append(compound)
                if compound.get('source_id') in source_map:
                    public.append(source_map[compound['source_id']])
            records[key] = (key, entry['display'], public, [])
        for key, raw in db.execute('SELECT identity,payload FROM substance_sources ORDER BY id'):
            note = json.loads(raw)
            records.setdefault(key, (key, note['名称'], [], []))[3].append(note)
        listing.delete(0, 'end')
        visible.clear()
        for item in records.values():
            key, name, public, local = item
            if scope.get() == '含本地资料' and not local:
                continue
            if scope.get() in STATES and not any(n['资料状态'] == scope.get() for n in local):
                continue
            if query.get().strip().casefold() not in json.dumps(item, ensure_ascii=False).casefold():
                continue
            visible.append(item)
            listing.insert('end', f'{name} · {key} · 本地来源 {len(local)} 条')
        details()

    def edit(link):
        sel = listing.curselection()
        if link and not sel:
            messagebox.showinfo('来源登记', '请先选择要关联的物质。', parent=win)
            return
        key, name = visible[sel[0]][:2] if link else ('local-' + uuid4().hex, '')
        form = tk.Toplevel(win)
        form.title('本地来源登记')
        form.transient(win)
        form.grab_set()
        values = {}
        for i, label in enumerate(FIELDS):
            var = tk.StringVar(form, value=name if i == 0 else '')
            values[label] = var
            ttk.Label(form, text=label).grid(row=i, column=0, sticky='w')
            if label == '资料状态':
                widget = ttk.Combobox(form, state='readonly', values=STATES, textvariable=var)
                var.set(STATES[0])
            else:
                widget = ttk.Entry(form, width=50, textvariable=var)
            widget.grid(row=i, column=1, sticky='ew')

        def save():
            note = {label: var.get().strip() for label, var in values.items()}
            if not note['名称'] or not note['来源与原文位置']:
                messagebox.showinfo('缺少资料', '请填写名称及来源；个人记录可注明自述。', parent=form)
                return
            try:
                with db:
                    db.execute('INSERT INTO substance_sources(identity,payload) VALUES (?,?)',
                               (key, json.dumps(note, ensure_ascii=False)))
            except sqlite3.Error as exc:
                messagebox.showerror('无法保存来源', str(exc), parent=form)
                return
            form.destroy()
            refresh()
        ttk.Button(form, text='保存本地来源', command=save).grid(row=len(FIELDS), column=1)
    ttk.Button(bar, text='新增本地物质', command=lambda: edit(False)).pack(side='left')
    ttk.Button(bar, text='为所选物质登记来源', command=lambda: edit(True)).pack(side='left')
    listing.bind('<<ListboxSelect>>', lambda _: details())
    query.trace_add('write', refresh)
    scope.trace_add('write', refresh)
    refresh()
