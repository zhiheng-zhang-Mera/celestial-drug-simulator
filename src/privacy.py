"""Local privacy information and consistent SQLite backup."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


def open_privacy(parent, connect):
    win = tk.Toplevel(parent)
    win.title('隐私与本机数据')
    current = Path.home() / '.celestial-drug-simulator' / 'research.sqlite'
    paragraphs = [
        f'本机研究数据库：{current}。其中包含主动保存的任务、假设、文献、对象档案、情景、收藏和归档报告。',
        '本次编辑中的基线与方案在内存中。导出的 JSON、文本或 CSV 位于自行选择的位置。删除对象档案后，已保存的情景、报告和备份仍各有副本。',
        '公开药物目录及标签缓存位于程序的数据目录。方案分析开启在线模式时，仅查询可识别且途径受支持的目录成分。研究对象资料、剂量、基因和备注均留在本机。',
        'Mayo 名称更新与方案标签查询是独立的网络操作。打开来源链接也会由浏览器访问相应站点。',
        '备份包含整个本机研究数据库，可能含个人健康资料。公开资料缓存、已导出文件和未保存的输入需分别管理。',
        f'恢复时请先关闭程序并保留当前数据库及同目录中的 SQLite 辅助文件。将原数据库和辅助文件移到独立目录，再把自己的备份复制到 {current}，随后重新打开程序。',
    ]
    for paragraph in paragraphs:
        ttk.Label(win, text=paragraph, wraplength=600, justify='left').pack(anchor='w', padx=12, pady=5)

    def backup():
        target = filedialog.asksaveasfilename(parent=win, defaultextension='.sqlite',
                                              filetypes=[('本机数据库备份', '*.sqlite')])
        if not target:
            return
        temp = None
        try:
            destination = Path(target).resolve()
            if destination.parent == current.parent.resolve():
                raise ValueError('请将备份保存到研究数据库目录之外。')
            with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as file:
                temp = Path(file.name)
            with closing(connect()) as source, closing(sqlite3.connect(temp)) as copy:
                source.backup(copy)
            os.replace(temp, destination)
            messagebox.showinfo('备份已保存', str(destination), parent=win)
        except (ValueError, OSError, sqlite3.Error) as exc:
            messagebox.showerror('备份失败', str(exc), parent=win)
        finally:
            if temp:
                temp.unlink(missing_ok=True)

    ttk.Button(win, text='备份本机研究数据库', command=backup).pack(anchor='w', padx=12, pady=8)
