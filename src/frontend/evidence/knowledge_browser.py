"""Search local knowledge and retain explicit bookmarks and viewing history."""
from src.application.services.evidence import (
    knowledge_browser_store,
    load_reviews,
)
import json
from src.infrastructure.persistence.errors import StorageError
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
from urllib.parse import urlsplit
import webbrowser

from src.application.services.substances import (
    load_entries,
    profile_for,
)


def documents(db, catalog):
    for entry in load_entries():
        key = entry['identity']
        yield '物质', key, entry['display'], [entry, profile_for(key), catalog['compounds'].get(key)]
    for key, review in load_reviews().get('drugs', {}).items():
        yield '机制', key, review.get('canonical_name', key), review
    for item in catalog['interactions']:
        yield '研究证据', item['id'], ' × '.join([item['perpetrator'], item['victim']]), item
    tables = {row[0] for row in knowledge_browser_store.tables(db)}
    if 'briefs' in tables:
        for key, raw in knowledge_browser_store.brief_index(db):
            doc = json.loads(raw)
            yield '研究任务', str(key), doc['研究问题'], doc
    if 'report_archive' in tables:
        for key, title, tags, notes, raw in knowledge_browser_store.report_index(db):
            yield '历史报告', str(key), title, {'标签': tags, '备注': notes, '报告': json.loads(raw)}
    if 'substance_sources' in tables:
        for key, raw in knowledge_browser_store.substance_index(db):
            doc = json.loads(raw)
            yield '本地物质来源', str(key), doc['名称'], doc
    if 'literature_notes' in tables:
        for key, raw in knowledge_browser_store.literature_index(db):
            doc = json.loads(raw)
            yield '文献', str(key), doc['文献题名'], doc


def source_urls(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from source_urls(item)
    elif isinstance(value, list):
        for item in value:
            yield from source_urls(item)
    elif isinstance(value, str) and value.startswith(('https://', 'http://')) and not any(c.isspace() for c in value):
        if urlsplit(value).hostname:
            yield value


def open_knowledge(parent, connect, catalog):
    try:
        db = connect()
        knowledge_browser_store.ensure_activity(db)
        docs = {(kind, key): (title, data, json.dumps(data, ensure_ascii=False).casefold())
                for kind, key, title, data in documents(db, catalog)}
    except (ValueError, StorageError, OSError) as exc:
        messagebox.showerror('无法打开知识库', str(exc), parent=parent)
        return
    win = tk.Toplevel(parent)
    win.title('知识检索与收藏')
    win.bind('<Destroy>', lambda event: db.close() if event.widget is win else None)
    filters = ttk.Frame(win)
    filters.pack(fill='x')
    query, kind, scope = (tk.StringVar(win, value=v) for v in ('', '全部类型', '全部资料'))
    ttk.Label(filters, text='名称、机制、途径、人群或证据状态').pack(side='left')
    ttk.Entry(filters, textvariable=query).pack(side='left', expand=True, fill='x')
    for var, options in [(kind, ['全部类型', *sorted({k for k, _ in docs})]), (scope, ['全部资料', '收藏', '最近查看'])]:
        ttk.Combobox(filters, textvariable=var, values=options, state='readonly', width=10).pack(side='left')
    listing = tk.Listbox(win, width=88, height=9, exportselection=False)
    listing.pack(fill='x')
    visible = []
    details = ScrolledText(win, wrap='word', height=13, state='disabled')
    details.pack(fill='both', expand=True)
    link = tk.StringVar(win)
    links = ttk.Combobox(win, state='readonly', textvariable=link)
    links.pack(fill='x')

    def refresh(*_):
        activity = {(k, i): (f, v) for k, i, f, v in knowledge_browser_store.activities(db)}
        listing.delete(0, 'end')
        visible.clear()
        words = query.get().casefold().split()
        for key in sorted(docs, key=lambda key: -(activity.get(key, (0, 0))[1] or 0)):
            title, _, searchable = docs[key]
            favorite, viewed = activity.get(key, (0, None))
            if kind.get() not in ('全部类型', key[0]) or (scope.get() == '收藏' and not favorite) or (scope.get() == '最近查看' and not viewed):
                continue
            if all(word in title.casefold() or word in searchable for word in words):
                visible.append(key)
                listing.insert('end', f"{'★ ' if favorite else ''}{key[0]} · {title}")

    def select(favorite=False):
        selection = listing.curselection()
        if not selection:
            return
        key = visible[selection[0]]
        title, data, _ = docs[key]
        try:
            with db:
                knowledge_browser_store.ensure_item(db, key)
                if favorite:
                    knowledge_browser_store.toggle_favorite(db, key)
                else:
                    knowledge_browser_store.mark_viewed(db, key)
        except StorageError as exc:
            messagebox.showerror('无法更新浏览记录', str(exc), parent=win)
            return
        details.configure(state='normal')
        details.delete('1.0', 'end')
        details.insert('end', title + '\n\n' + json.dumps(data, ensure_ascii=False, indent=2))
        details.configure(state='disabled')
        urls = list(dict.fromkeys(source_urls(data)))
        links.configure(values=urls)
        link.set(urls[0] if urls else '')
        refresh()
        if key in visible:
            listing.selection_set(visible.index(key))

    bar = ttk.Frame(win)
    bar.pack(fill='x')
    ttk.Button(bar, text='查看所选', command=select).pack(side='left')
    ttk.Button(bar, text='收藏 / 取消收藏', command=lambda: select(True)).pack(side='left')
    ttk.Button(bar, text='浏览器打开所选来源', command=lambda: webbrowser.open(link.get()) if link.get() else None).pack(side='left')
    listing.bind('<Double-1>', lambda _: select())
    for var in (query, kind, scope):
        var.trace_add('write', refresh)
    refresh()
