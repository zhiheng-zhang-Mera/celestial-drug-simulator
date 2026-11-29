"""Per-brief literature notes and extraction review queue."""
import json
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from pathlib import Path
from tkinter.scrolledtext import ScrolledText
from src.frontend.data_exchange import choose_json
from src.backend.source_scope import SCOPE_FIELDS

EVIDENCE_TYPES = ('缺失或未知', '观察或实验测量', '临床研究报告', '权威资料或指南',
                  '文献机制', '参数化资料', '用户自定义参数', '合成或示例数据', '假设情景')


def evidence_status(record):
    kind = record.get('证据类型') or EVIDENCE_TYPES[0]
    reviewed = record.get('复核进度') == '人工已复核'
    if record.get('摘录方式') == '自动提取' and not reviewed:
        return f'自动提取待复核 · {kind}'
    if kind == '参数化资料':
        return '经审核的参数化资料' if reviewed else '参数化资料待复核'
    return kind


CONFLICT_FIELDS = {
    '参数对照名称': (), '参数定义': (), '原始单位': (),
    '资料时效': ('未核验', '已核对', '已过期', '已被取代'),
    '替代来源标识': (), '原文核验': ('未核验', '可核验', '无法核验'),
    '再分发状态': ('未知', '允许', '禁止'), '待补资料': (), '取舍与理由': (),
}

FIELDS = {
    '文献题名': (), '引用信息或标识符': (), '原文定位': (), '关键数据与单位': (),
    '文献结论': (), '研究方法': (), '局限与适用范围': (),
    '支持或冲突的文献及理由': (), '依赖本条的参数': (), '依赖本条的研究结论': (),
    '摘录方式': ('人工摘录', '自动提取'), '复核进度': ('未完成提取', '待人工复核', '人工已复核'),
    '证据类型': EVIDENCE_TYPES, '来源可靠性与依据': (), '研究设计质量与依据': (),
    '当前人群适用性': (), '参数不确定性': (), '复核人': (), '来源名称': (), '来源类型': (), '发布或更新时间': (),
    '适用人群': (), '适用途径与制剂': (), '资料版本': (), '许可与再分发限制': (),
    **dict.fromkeys(SCOPE_FIELDS, ()),
    '风险类别': ('未分类', '观察证据支持的不良效应', '暴露变化信号', '多机制共同作用线索', '待证实机制风险', '模型未覆盖', '资料不足无法判断'),
    '数据治理状态': ('草稿', '待审核', '已审核', '已发布', '已过期', '已撤回', '存在冲突', '不适用于当前情景', '仅供假设使用'),
    '结论治理状态': ('草稿', '待审核', '已审核', '已发布', '已过期', '已撤回', '存在冲突', '不适用于当前情景', '仅供假设使用'),
    **CONFLICT_FIELDS,
}


def open_literature(parent, db, brief_id):
    if brief_id is None:
        messagebox.showinfo('文献记录', '请先保存或选择研究任务。', parent=parent)
        return
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS literature_notes (
            id INTEGER PRIMARY KEY, brief_id INTEGER NOT NULL, content TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS literature_revisions (
            id INTEGER PRIMARY KEY, note_id INTEGER NOT NULL, saved TEXT DEFAULT CURRENT_TIMESTAMP,
            content TEXT NOT NULL)""")
    except sqlite3.Error as exc:
        messagebox.showerror('无法打开文献记录', str(exc), parent=parent)
        return
    win = tk.Toplevel(parent)
    win.title('文献与研究记录')
    win.transient(parent)
    win.grab_set()
    inputs = {}
    tabs = ttk.Notebook(win)
    tabs.grid(row=0, column=1, columnspan=2, rowspan=6, sticky='nsew')
    groups = {
        '文献摘录': list(FIELDS)[:12],
        '适用范围': [key for key in SCOPE_FIELDS if key not in list(FIELDS)[:12]],
        '冲突与缺失': list(CONFLICT_FIELDS),
        '证据评价': ['证据类型', '来源可靠性与依据', '研究设计质量与依据', '当前人群适用性', '参数不确定性', '复核人'],
    }
    groups['来源信息'] = [key for key in FIELDS if all(key not in group for group in groups.values())]
    for title, labels in groups.items():
        page = ttk.Frame(tabs)
        tabs.add(page, text=title)
        page.columnconfigure(1, weight=1)
        for index, label in enumerate(labels):
            choices = FIELDS[label]
            ttk.Label(page, text=label).grid(row=index, column=0, sticky='w', padx=8)
            value = tk.StringVar(win)
            inputs[label] = value
            if choices:
                field = ttk.Combobox(page, textvariable=value, values=choices, state='readonly')
            else:
                field = ttk.Entry(page, textvariable=value, width=65)
            field.grid(row=index, column=1, sticky='ew')
    win.columnconfigure(2, weight=1)
    pending = tk.BooleanVar(win)
    notes = tk.Listbox(win, width=38, exportselection=False)
    notes.grid(row=1, column=0, rowspan=5, sticky='nsew')
    rows = []
    active = None

    def edit(item=None):
        nonlocal active
        active, record = item if item else (None, {})
        for label, choices in FIELDS.items():
            inputs[label].set(record.get(label, choices[0] if choices else ''))

    def refresh():
        rows.clear()
        notes.delete(0, 'end')
        for identity, raw in db.execute('SELECT id, content FROM literature_notes WHERE brief_id=? ORDER BY id DESC', (brief_id,)):
            record = json.loads(raw)
            if pending.get() and record['复核进度'] == '人工已复核':
                continue
            rows.append((identity, record))
            notes.insert('end', f"#{identity} [{record['复核进度']} · {evidence_status(record)}] {record['文献题名']}")

    def select(_event):
        index = notes.curselection()
        if index:
            edit(rows[index[0]])

    def new():
        notes.selection_clear(0, 'end')
        edit()

    def save():
        record = {label: value.get().strip() for label, value in inputs.items()}
        if not record['文献题名']:
            messagebox.showinfo('文献记录', '请输入文献题名。', parent=win)
            return
        if record['复核进度'] == '人工已复核' and not all((record['复核人'], record['引用信息或标识符'])):
            messagebox.showinfo('缺少复核记录', '请填写复核人及可追溯的引用信息。', parent=win)
            return
        if record['证据类型'] == '参数化资料' and record['复核进度'] == '人工已复核':
            if not record['关键数据与单位'] or not record['原文定位']:
                messagebox.showinfo('参数审核', '请填写关键参数与单位及原文定位。', parent=win)
                return
        raw = json.dumps(record, ensure_ascii=False)
        try:
            with db:
                if active is None:
                    identity = db.execute('INSERT INTO literature_notes(brief_id,content) VALUES (?,?)', (brief_id, raw)).lastrowid
                else:
                    prior = db.execute('SELECT content FROM literature_notes WHERE id=? AND brief_id=?',
                                       (active, brief_id)).fetchone()
                    if prior is None:
                        raise sqlite3.IntegrityError('所选文献已不存在，请重新选择。')
                    latest = db.execute('SELECT content FROM literature_revisions WHERE note_id=? ORDER BY id DESC LIMIT 1',
                                        (active,)).fetchone()
                    if latest != prior:
                        db.execute("INSERT INTO literature_revisions(note_id,saved,content) VALUES (?,'旧版记录，登记时间未知',?)", (active, prior[0]))
                    db.execute('UPDATE literature_notes SET content=? WHERE id=? AND brief_id=?', (raw, active, brief_id))
                    identity = active
                if active is None or raw != prior[0]:
                    db.execute('INSERT INTO literature_revisions(note_id,content) VALUES (?,?)', (identity, raw))
            refresh()
            new()
            for index, item in enumerate(rows):
                if item[0] == identity:
                    notes.selection_set(index)
                    edit(item)
                    break
        except sqlite3.Error as exc:
            messagebox.showerror('保存失败', str(exc), parent=win)

    def history():
        if active is None:
            messagebox.showinfo('来源历史', '请先选择已保存的来源。', parent=win)
            return
        revisions = list(db.execute('SELECT saved,content FROM literature_revisions WHERE note_id=? ORDER BY id DESC',
                                    (active,)))
        if not revisions:
            current = db.execute('SELECT content FROM literature_notes WHERE id=? AND brief_id=?', (active, brief_id)).fetchone()
            if current:
                revisions.append(('旧版记录，登记时间未知', current[0]))
        viewer = tk.Toplevel(win)
        viewer.title('来源版本历史')
        body = ScrolledText(viewer, width=85, height=24, wrap='word')
        body.pack(fill='both', expand=True)
        for number, (saved, content) in enumerate(revisions):
            body.insert('end', f"记录版本 {len(revisions)-number} · {saved}\n")
            for key, value in json.loads(content).items():
                if value:
                    body.insert('end', f'{key}：{value}\n')
            body.insert('end', '\n')
        body.configure(state='disabled')
        viewer.transient(win)
        viewer.grab_set()
        win.wait_window(viewer)
        win.grab_set()

    def compare_sources():
        grouped = {}
        for identity, raw in db.execute('SELECT id,content FROM literature_notes WHERE brief_id=? ORDER BY id', (brief_id,)):
            note = json.loads(raw)
            key = note.get('参数对照名称', '').strip() or f'未登记对照参数 · #{identity}'
            grouped.setdefault(key, []).append((identity, note))
        viewer = tk.Toplevel(win)
        viewer.title('本任务来源差异与缺失')
        body = ScrolledText(viewer, width=94, height=26, wrap='word')
        body.pack(fill='both', expand=True)
        dimensions = ('关键数据与单位', '参数定义', '原始单位', '适用人群', '适用途径与制剂')
        for key, notes_group in grouped.items():
            body.insert('end', f'{key} · {len(notes_group)} 条记录\n')
            differences = [field for field in dimensions if len({
                note.get(field, '').strip() for _, note in notes_group if note.get(field, '').strip()
            }) > 1]
            if differences:
                body.insert('end', '原文表述不同，需核对：' + '、'.join(differences) + '\n')
            for identity, note in notes_group:
                body.insert('end', f"  #{identity} {note['文献题名']}\n")
                for field in (*dimensions, '引用信息或标识符', '原文定位', '资料时效', '替代来源标识',
                              '原文核验', '再分发状态', '待补资料', '取舍与理由'):
                    body.insert('end', f"    {field}：{note.get(field) or '未提供'}\n")
            body.insert('end', '\n')
        if not grouped:
            body.insert('end', '本任务尚无已保存的文献记录。')
        body.configure(state='disabled')
        viewer.transient(win)
        viewer.grab_set()
        win.wait_window(viewer)
        win.grab_set()

    def filter_notes():
        refresh()
        new()

    notes.bind('<<ListboxSelect>>', select)
    ttk.Checkbutton(win, text='仅显示待处理文献', variable=pending, command=filter_notes).grid(row=0, column=0)
    ttk.Button(win, text='对照来源与缺失', command=compare_sources).grid(row=7, column=1)
    ttk.Button(win, text='来源版本历史', command=history).grid(row=6, column=1)
    ttk.Button(win, text='新增文献', command=new).grid(row=6, column=0)
    def exchange(importing):
        try:
            if importing:
                doc = choose_json(win)
                if doc is None:
                    return
                note = doc.get('note')
                if doc.get('schema') != 'literature-note/1' or not isinstance(note, dict):
                    raise ValueError('需要 literature-note/1 文件及 note 对象。')
                if set(note) - FIELDS.keys() or not all(isinstance(v, str) for v in note.values()):
                    raise ValueError('摘录含未知字段或非文本值。')
                if not note.get('文献题名') or not note.get('引用信息或标识符'):
                    raise ValueError('导入摘录需要题名和引用信息。')
                if note.get('摘录方式') not in FIELDS['摘录方式']:
                    raise ValueError('请注明摘录方式。')
                if note.get('证据类型', EVIDENCE_TYPES[0]) not in EVIDENCE_TYPES:
                    raise ValueError('未知证据类型。')
                new()
                for key, field in inputs.items():
                    field.set(note.get(key, EVIDENCE_TYPES[0] if key == '证据类型' else ''))
                inputs['复核进度'].set('待人工复核')
                inputs['复核人'].set('')
            else:
                note = {key: field.get().strip() for key, field in inputs.items()}
                if not note['文献题名'] or not note['引用信息或标识符']:
                    raise ValueError('导出摘录需要题名和引用信息。')
                if note.get('再分发状态') == '禁止':
                    raise ValueError('该记录标注禁止再分发，请先核对来源许可。')
                path = filedialog.asksaveasfilename(parent=win, defaultextension='.json', filetypes=[('JSON', '*.json')])
                if path:
                    Path(path).write_text(json.dumps({'schema': 'literature-note/1', 'note': note},
                                                     ensure_ascii=False, indent=2), encoding='utf-8')
        except (ValueError, OSError, RecursionError) as exc:
            messagebox.showerror('文献交换失败', str(exc), parent=win)

    ttk.Button(win, text='导入为待复核草稿', command=lambda: exchange(True)).grid(row=7, column=0)
    ttk.Button(win, text='导出当前摘录', command=lambda: exchange(False)).grid(row=7, column=2)
    ttk.Button(win, text='保存文献记录', command=save).grid(row=6, column=2)
    refresh()
    edit()
    parent.wait_window(win)
    parent.grab_set()
