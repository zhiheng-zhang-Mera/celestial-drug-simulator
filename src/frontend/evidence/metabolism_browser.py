"""Browse the imported research knowledge separately from simulation output."""
import json
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText

from src.application.contracts.simulation import TaskState
from src.application.services.metabolism import VIEWS, KINDS, SOURCES, TABLES, find, import_xml, inspect_record, joint_profile, review, activate, versions, source_inventory
from src.application.tasks.manager import TaskManager


def open_metabolism(parent):
    win = tk.Toplevel(parent)
    win.title('药理与代谢知识')
    view = tk.StringVar(win, value='知识浏览')
    tasks = ttk.Frame(win)
    tasks.pack(fill='x')
    for label in VIEWS:
        ttk.Radiobutton(tasks, text=label, variable=view, value=label,
                        command=lambda: (kind.set(''), page(0))).pack(side='left')
    bar = ttk.Frame(win)
    bar.pack(fill='x')
    query, kind, provider = (tk.StringVar(win) for _ in range(3))
    provider.set('DrugBank')
    ttk.Combobox(bar, values=tuple(SOURCES), textvariable=provider, state='readonly', width=12).pack(side='left')
    job = TaskManager(import_xml)
    search_job = TaskManager(lambda request: find(*request))
    position = 0
    records = []
    status = tk.StringVar(win)
    def load():
        choose = filedialog.askopenfilenames if provider.get() in TABLES else filedialog.askopenfilename
        path = choose(parent=win, title='选择本机数据库导出文件', filetypes=[(provider.get(), TABLES[provider.get()][1])] if provider.get() in TABLES else [('XML', '*.xml')])
        if path:
            mode = 'Local Licensed Data'
            if provider.get() == 'DrugBank':
                mode = simpledialog.askstring('DrugBank 接入模式','Academic 或 Licensed', parent=win)
                if mode not in ('Academic','Licensed'):
                    return
            if provider.get() == 'Manual Research':
                mode = 'Manual Research'
            basis = simpledialog.askstring('本机使用授权', '填写该文件的许可名称、版本或授权依据：', parent=win)
            if not basis or not basis.strip():
                return
            job.submit((provider.get(), path, mode, basis.strip()))
            importer.configure(state='disabled')
            status.set('正在建立本机索引…')
            win.after(150, poll)

    def poll():
        task = job.current()
        if task.state in (TaskState.CREATED, TaskState.RUNNING, TaskState.QUEUED):
            win.after(150, poll)
            return
        importer.configure(state='normal')
        if task.error:
            messagebox.showerror('导入失败', task.error.message, parent=win)
            status.set('原索引已保留。')
        elif task.result:
            page(0)
            win.title(f'药理与代谢知识 · 最近导入 {task.result} 条来源记录')

    importer = ttk.Button(bar, text='导入来源文件', command=load)
    importer.pack(side='left')
    ttk.Entry(bar, textvariable=query, width=30).pack(side='left')
    ttk.Combobox(bar, textvariable=kind, values=('', *KINDS), state='readonly', width=16).pack(side='left')
    ttk.Button(bar, text='查询', command=lambda: page(0)).pack(side='left')
    ttk.Label(win, text='按名称、标识或样本查询；两个 DrugBank 标识用 + 连接可查询药物对。').pack(anchor='w')
    def manage():
        dialog = tk.Toplevel(win)
        dialog.title('本地知识快照')
        snapshots = versions()
        info = ScrolledText(dialog, height=10, width=95, wrap='word')
        info.pack(fill='both', expand=True)
        info.insert('end', json.dumps(source_inventory(),ensure_ascii=False,indent=2))
        info.configure(state='disabled')
        choices = tk.Listbox(dialog, width=110)
        choices.pack(fill='both', expand=True)
        for source, digest, filename, stamp, active in snapshots:
            choices.insert('end', f"{'当前' if active else '历史'} · {source} · {filename} · {stamp} · {digest[:16]}")
        restore_job = TaskManager(lambda selection: activate(*selection))

        def finish_restore():
            task = restore_job.current()
            if task.state in (TaskState.CREATED, TaskState.RUNNING, TaskState.QUEUED):
                dialog.after(120, finish_restore)
            elif task.error:
                restore_button.configure(state='normal')
                messagebox.showerror('快照切换失败', task.error.message, parent=dialog)
            else:
                dialog.destroy()
                page(0)

        def restore():
            if choices.curselection():
                source, digest, _, _, active = snapshots[choices.curselection()[0]]
                if not active and messagebox.askyesno('切换快照', f'启用 {source} 的 {digest[:16]}？', parent=dialog):
                    restore_button.configure(state='disabled')
                    restore_job.submit((source, digest))
                    dialog.after(120, finish_restore)
        restore_button = ttk.Button(dialog, text='启用所选历史版本', command=restore)
        restore_button.pack()
    ttk.Button(bar, text='来源版本', command=manage).pack(side='left')
    listing = tk.Listbox(win, width=90, height=12, exportselection=False)
    listing.pack(fill='both', expand=True)
    detail = ScrolledText(win, width=90, height=16, wrap='word')
    detail.pack(fill='both', expand=True)
    footer = ttk.Frame(win)
    footer.pack(fill='x')
    prev = ttk.Button(footer, text='上一页', command=lambda: page(max(0, position-50)))
    nxt = ttk.Button(footer, text='下一页', command=lambda: page(position+50))
    for widget in (prev, nxt):
        widget.pack(side='left')
    ttk.Label(footer, textvariable=status).pack(side='left')
    def page(offset):
        token = search_job.submit((query.get(), kind.get(), offset, view.get()))
        status.set('正在检索本机索引…')
        def collect():
            task = search_job.current()
            if task.identity != token:
                return
            if task.state == TaskState.FAILED:
                status.set(f'查询失败：{task.error.message}')
            elif task.state == TaskState.COMPLETED:
                display(offset, *task.result)
            elif task.state != TaskState.CANCELLED:
                win.after(100, collect)
        win.after(50, collect)

    def display(offset, matches, more):
        nonlocal position, records
        records = matches
        position = offset
        listing.delete(0, 'end')
        detail.delete('1.0', 'end')
        for row in records:
            listing.insert('end', f"{row['来源']} · {row['标识']} · {row['名称']} · {row['资料类别']} {row['关联标识']}")
        prev.configure(state='normal' if offset else 'disabled')
        nxt.configure(state='normal' if more else 'disabled')
        status.set(f'第 {offset//50+1} 页，{len(records)} 条。' if records else '暂无匹配记录。可导入来源 XML 或调整查询。')

    direction = tk.StringVar(win, value='双向')
    depth = tk.StringVar(win, value='2')
    ttk.Combobox(tasks, width=5, textvariable=direction, values=('双向','上游','下游'), state='readonly').pack(side='left')
    ttk.Combobox(tasks, width=3, textvariable=depth, values=('1','2','3','4'), state='readonly').pack(side='left')
    details_job = TaskManager(lambda args: inspect_record(*args))
    def select(_):
        if listing.curselection():
            detail.delete('1.0', 'end')
            item = records[listing.curselection()[0]]
            token = details_job.submit((item,direction.get(),int(depth.get())))
            def collect_detail():
                task = details_job.current()
                chosen = listing.curselection()
                if token != task.identity or not chosen or records[chosen[0]] is not item:
                    return
                if task.state == TaskState.COMPLETED:
                    detail.delete('1.0','end')
                    detail.insert('end',json.dumps(task.result,ensure_ascii=False,indent=2))
                elif task.error:
                    status.set(task.error.message)
                else:
                    win.after(80,collect_detail)
            win.after(50,collect_detail)
    for value in (direction,depth):
        value.trace_add('write', lambda *_: select(None))
    def add_review():
        if not listing.curselection():
            return
        item = records[listing.curselection()[0]]
        state = simpledialog.askstring('复核状态', 'VERIFIED / CONFLICTED / AMBIGUOUS / UNRESOLVED', parent=win)
        if state is None:
            return
        reviewer = simpledialog.askstring('复核人', '姓名或本机研究代号', parent=win)
        reason = simpledialog.askstring('理由', '填写证据位置、对照条件和判断依据', parent=win)
        if reviewer and reason:
            try:
                review(item, state.strip().upper(), reason, reviewer)
                select(None)
            except ValueError as exc:
                messagebox.showerror('复核未保存', str(exc), parent=win)
    ttk.Button(footer, text='复核所选事实', command=add_review).pack(side='right')
    def calculate_profile():
        if not listing.curselection():
            return
        item = records[listing.curselection()[0]]
        time_h = simpledialog.askfloat('原研究参数定量分析', '计算时间（小时）', parent=win, minvalue=0.0)
        if time_h is None:
            return
        try:
            output = joint_profile(item, time_h)
        except (ValueError, ArithmeticError, TypeError) as exc:
            messagebox.showinfo('定量条件不足', str(exc), parent=win)
            return
        detail.delete('1.0', 'end')
        detail.insert('end', json.dumps(output, ensure_ascii=False, indent=2))
    ttk.Button(footer, text='研究参数联合分析', command=calculate_profile).pack(side='right')
    listing.bind('<<ListboxSelect>>', select)
    page(0)
