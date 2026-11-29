"""Review input findings and confirm or cancel a simulation."""
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText


def show_preflight(parent, check, set_state, on_confirm):
    window = tk.Toplevel(parent)
    set_state('等待确认')
    window.title('运行前检查')
    window.transient(parent.winfo_toplevel())
    window.grab_set()
    report = ScrolledText(window, height=16, width=76, wrap='word')
    report.pack(fill='both', expand=True)
    report.insert('end', f"本次范围：{check['scope']}\n资料快照：{check['snapshot_id']}\n\n")
    for level, detail in check['findings']:
        report.insert('end', f'[{level}] {detail}\n')
    report.configure(state='disabled')
    controls = ttk.Frame(window)
    controls.pack(fill='x')
    def cancel():
        set_state('返回修改')
        window.destroy()

    window.protocol('WM_DELETE_WINDOW', cancel)
    ttk.Button(controls, text='返回修改', command=cancel).pack(side='left')

    def proceed():
        window.destroy()
        on_confirm(check)

    ttk.Button(controls, text='按上述范围运行', command=proceed).pack(side='right')
