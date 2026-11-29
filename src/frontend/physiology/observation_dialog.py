"""Edit optional observations inside the parent context draft."""
import tkinter as tk
from tkinter import ttk, messagebox
from src.application.services.physiology import FIELDS, STATES, normalize_observations


def edit_observations(parent, observations):
    win = tk.Toplevel(parent)
    win.title('研究相关生理观察')
    win.transient(parent)
    win.grab_set()
    rows = list(observations)
    listing = tk.Listbox(win, width=36, exportselection=False)
    listing.grid(row=0, column=0, rowspan=len(FIELDS), sticky='nsew')
    values = {}
    active = None
    for i, (key, label) in enumerate(FIELDS.items()):
        ttk.Label(win, text=label).grid(row=i, column=1, sticky='w')
        var = tk.StringVar(win)
        values[key] = var
        widget = (ttk.Combobox(win, textvariable=var, values=STATES, state='readonly')
                  if key == 'state' else ttk.Entry(win, textvariable=var, width=44))
        widget.grid(row=i, column=2, sticky='ew')

    def select(index=None):
        nonlocal active
        active = index
        record = rows[index] if index is not None else {}
        for key, var in values.items():
            var.set(record.get(key, '未提供' if key == 'state' else ''))

    def refresh():
        listing.delete(0, 'end')
        for row in rows:
            listing.insert('end', f"{row['name']} · {row['state']} · {row['date']}")

    def store():
        try:
            record, = normalize_observations([{key: var.get() for key, var in values.items()}])
        except ValueError as exc:
            messagebox.showerror('无法保存观察', str(exc), parent=win)
            return
        if active is None:
            rows.append(record)
        else:
            rows[active] = record
        observations[:] = rows
        refresh()
        select()

    def remove():
        if active is not None:
            rows.pop(active)
            observations[:] = rows
            refresh()
            select()

    def new():
        listing.selection_clear(0, 'end')
        select()

    listing.bind('<<ListboxSelect>>', lambda _: select(listing.curselection()[0]) if listing.curselection() else None)
    controls = ttk.Frame(win)
    controls.grid(row=len(FIELDS), columnspan=3)
    for label, callback in [('新增观察', new), ('移除所选', remove), ('写入本次基线草稿', store), ('返回基线', win.destroy)]:
        ttk.Button(controls, text=label, command=callback).pack(side='left')
    refresh()
    select()
    parent.wait_window(win)
    parent.grab_set()
