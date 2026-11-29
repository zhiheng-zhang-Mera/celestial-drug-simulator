"""Local workspace overview and index of user-exported reports."""
import json
import sqlite3
import tkinter as tk
from contextlib import closing
from pathlib import Path
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from src.frontend.research_briefs import open_briefs
from src.frontend.scenario_dialog import open_scenarios
from src.frontend.report_archive import archive_window
from src.frontend.substance_catalog import open_catalog
from src.frontend.subject_profiles import open_profiles
from src.frontend.data_exchange import import_report
from src.frontend.knowledge_browser import open_knowledge
from src.frontend.domain_browser import open_domains
from src.frontend.privacy import open_privacy


def connect():
    folder = Path.home() / '.celestial-drug-simulator'
    folder.mkdir(exist_ok=True)
    db = sqlite3.connect(folder / 'research.sqlite')
    db.execute("""CREATE TABLE IF NOT EXISTS report_files (
        path TEXT PRIMARY KEY, saved TEXT NOT NULL)""")
    return db


def remember_report(path):
    with closing(connect()) as db, db:
        db.execute('INSERT OR REPLACE INTO report_files VALUES (?, CURRENT_TIMESTAMP)',
                   (str(Path(path).resolve()),))


class Workspace(ttk.Frame):
    def __init__(self, parent, regimen, navigate, catalog):
        super().__init__(parent, padding=18)
        self.navigate = navigate
        self.regimen = regimen
        self.summary = tk.StringVar(self)
        ttk.Label(self, text='本机研究工作区').pack(anchor='w')
        ttk.Label(self, text=f"本地药物资料快照 · {catalog['snapshot_id']}").pack(anchor='w')
        ttk.Label(self, textvariable=self.summary, wraplength=900).pack(anchor='w', pady=8)
        actions = ttk.LabelFrame(self, text='研究项目、方案与模拟')
        actions.pack(fill='x')
        ttk.Button(actions, text='新建或继续研究任务', command=self.open_task).pack(side='left')
        ttk.Button(actions, text='编辑方案 / 运行模拟', command=lambda: navigate('regimen')).pack(side='left')
        ttk.Button(actions, text='情景保存与比较', command=lambda: open_scenarios(self, connect, regimen, navigate)).pack(side='left')
        library = ttk.LabelFrame(self, text='研究对象、物质与结果档案')
        library.pack(fill='x')
        ttk.Button(library, text='对象档案', command=lambda: open_profiles(self, connect, regimen)).pack(side='left')
        ttk.Button(library, text='物质目录', command=lambda: open_catalog(self, connect, catalog)).pack(side='left')
        ttk.Button(library, text='报告档案', command=lambda: archive_window(self, connect, regimen, catalog['snapshot_id'], navigate)).pack(side='left')
        ttk.Button(library, text='刷新工作区', command=self.refresh).pack(side='left')
        exchange = ttk.LabelFrame(self, text='资料交换、知识检索与治理')
        exchange.pack(fill='x')
        ttk.Button(exchange, text='导入报告中的方案', command=lambda: import_report(self, regimen, navigate)).pack(side='left')
        ttk.Button(exchange, text='隐私与备份', command=lambda: open_privacy(self, connect)).pack(side='left')
        ttk.Button(exchange, text='领域覆盖', command=lambda: open_domains(self, catalog)).pack(side='left')
        ttk.Button(exchange, text='知识检索与收藏', command=lambda: open_knowledge(self, connect, catalog)).pack(side='left')
        ttk.Label(self, text='最近研究问题（双击继续）').pack(anchor='w', pady=(14, 2))
        self.briefs = tk.Listbox(self, height=5, exportselection=False)
        self.briefs.pack(fill='x')
        self.briefs.bind('<Double-1>', self.resume)
        ttk.Label(self, text='最近已导出的模拟报告（双击查看保存时的输入、物质与结果）').pack(anchor='w', pady=(14, 2))
        self.reports = tk.Listbox(self, height=6, exportselection=False)
        self.reports.pack(fill='x')
        self.reports.bind('<Double-1>', self.read_report)
        self.ids = []
        self.paths = []

    def refresh(self):
        reg = self.regimen
        names = '、'.join(str(row.get('name', '')) for row in reg.rows) or '尚未添加物质'
        self.ids.clear()
        self.paths.clear()
        self.briefs.delete(0, 'end')
        self.reports.delete(0, 'end')
        pending = 0
        try:
            with closing(connect()) as db:
                tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if 'briefs' in tables:
                    for identity, raw, edited in db.execute('SELECT id,content,edited FROM briefs ORDER BY edited DESC,id DESC LIMIT 20'):
                        self.ids.append(identity)
                        self.briefs.insert('end', f"{edited} UTC · {json.loads(raw)['研究问题']}")
                if 'literature_notes' in tables:
                    pending = sum(json.loads(raw).get('复核进度') != '人工已复核'
                                  for raw, in db.execute('SELECT content FROM literature_notes'))
                for path, saved in db.execute('SELECT path,saved FROM report_files ORDER BY saved DESC,rowid DESC LIMIT 20'):
                    self.paths.append(path)
                    self.reports.insert('end', f'{saved} UTC · {path}')
        except (sqlite3.Error, OSError, ValueError, KeyError) as exc:
            self.summary.set(f'无法读取完整工作区：{exc}')
            return
        self.summary.set(f'当前方案 · {names}\n模拟状态 · {reg.run_state.get()} · {reg.status.get()}\n待提取或复核的文献 · {pending} 条')

    def open_task(self, brief_id=None):
        def start(identity, record, scopes):
            self.regimen.attach_task(identity, record, scopes)
            self.navigate('regimen')

        open_briefs(self, brief_id, on_start=start)

    def resume(self, _event):
        selected = self.briefs.curselection()
        if selected:
            self.open_task(self.ids[selected[0]])

    def read_report(self, _event):
        selected = self.reports.curselection()
        if not selected:
            return
        path = Path(self.paths[selected[0]])
        try:
            content = json.loads(path.read_text(encoding='utf-8-sig'))
        except (OSError, ValueError) as exc:
            messagebox.showerror('无法读取已导出的报告', str(exc), parent=self)
            return
        viewer = tk.Toplevel(self)
        viewer.title(path.name)
        text = ScrolledText(viewer, wrap='word')
        text.pack(fill='both', expand=True)
        text.insert('end', json.dumps(content, indent=2, ensure_ascii=False))
        text.configure(state='disabled')
