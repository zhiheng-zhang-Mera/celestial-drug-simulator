"""Daily dose, reminder and laboratory journal."""
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from src import storage
from src.butler_sync import publish
from src.backend.pharmacokinetics.logged_timeline import logged_residual


class DailyDashboard(ttk.Frame):
    def __init__(self, parent, regimen, navigate):
        super().__init__(parent, padding=16)
        self.regimen = regimen
        self.navigate = navigate
        ttk.Label(self, text="今日计划与实际记录").pack(anchor="w")
        self.compounds = ttk.Combobox(self, state="readonly", width=48)
        self.compounds.pack(anchor="w", pady=8)
        actions = ttk.Frame(self)
        actions.pack(fill="x")
        for label, callback in (
            ("编辑方案", lambda: navigate("regimen")),
            ("已服用", lambda: self.dose("taken")), ("已漏服", lambda: self.dose("missed")),
            ("设置提醒", self.reminder), ("查看人体", self.show_body),
        ):
            ttk.Button(actions, text=label, command=callback).pack(side="left")
        self.schedule = ttk.Label(self)
        self.schedule.pack(anchor="w", pady=5)
        labs = ttk.Frame(self)
        labs.pack(fill="x")
        self.marker = ttk.Combobox(labs, values=sorted(storage.LABS), state="readonly")
        self.marker.current(0)
        self.marker.pack(side="left")
        ttk.Button(labs, text="记录检测值", command=self.lab).pack(side="left")
        self.residual = ttk.Label(self)
        self.residual.pack(anchor="w")
        self.hour = tk.IntVar(value=24)
        self.slider = tk.Scale(self, from_=0, to=24, orient="horizontal", variable=self.hour,
                               showvalue=False, command=lambda _: self.show_hour())
        self.slider.pack(fill="x")
        self.compounds.bind("<<ComboboxSelected>>", lambda _: self.show_hour())
        self.history = tk.Listbox(self, height=14)
        self.history.pack(fill="both", expand=True, pady=8)

    def show_hour(self):
        if not hasattr(self, "timeline"):
            return
        instant, amounts = self.timeline[self.hour.get()]
        index = self.compounds.current()
        row = self.regimen.rows[index] if 0 <= index < len(self.regimen.rows) else {}
        amount = amounts.get(row.get("compound_id") or row.get("name"))
        value = "无可用模型参数或记录" if amount is None else f"{amount:.3g} mg"
        self.residual.configure(text=f"{instant:%m-%d %H:%M} · 按计划量和半衰期估算的剩余量（假设）  {value}")

    def show_body(self):
        index = self.compounds.current()
        if 0 <= index < len(self.regimen.rows):
            row = self.regimen.rows[index]
            self.regimen.body.drug = row
            self.regimen.body.choice.set(row["name"])
            self.regimen.body.render()
        self.navigate("body")

    def selected(self):
        index = self.compounds.current()
        if index < 0 or index >= len(self.regimen.rows):
            messagebox.showinfo("记录", "请先在方案中选择物质。", parent=self)
            return None
        row = self.regimen.rows[index]
        return row.get("compound_id") or row["name"], row["name"]

    def dose(self, status):
        selected = self.selected()
        if selected:
            storage.log_dose(selected[0], datetime.now().astimezone().isoformat(), status)
            self.refresh()

    def reminder(self):
        selected = self.selected()
        if not selected:
            return
        answer = simpledialog.askstring("每日提醒", "本地时间 HH:MM，清空以移除此提醒", parent=self)
        if answer is None:
            return
        rows = [row for row in storage.load_state("reminders", []) if row["compound_id"] != selected[0]]
        if answer.strip():
            rows.append(dict(compound_id=selected[0], name=selected[1], time=answer.strip()))
        try:
            publish(rows)
        except (ValueError, OSError) as exc:
            messagebox.showerror("提醒", str(exc), parent=self)
            return
        storage.save_state("reminders", rows)
        self.refresh()

    def lab(self):
        amount = simpledialog.askfloat("检测记录", self.marker.get(), minvalue=0, parent=self)
        if amount is not None:
            storage.log_lab(self.marker.get(), amount, datetime.now().astimezone().isoformat())
            self.refresh()

    def refresh(self):
        names = [row["name"] for row in self.regimen.rows]
        self.compounds.configure(values=names)
        if self.compounds.get() not in names:
            self.compounds.set(names[0] if names else "")
        reminders = sorted(storage.load_state("reminders", []), key=lambda r: r["time"])
        self.schedule.configure(text="今日提醒  " + "   ".join(r["time"] + " " + r["name"] for r in reminders))
        self.history.delete(0, "end")
        cutoff = datetime.now().astimezone() - timedelta(hours=24)
        events = storage.records("dose_logs")
        self.timeline = logged_residual(events, datetime.now().astimezone())
        self.show_hour()
        rows = events + storage.records("biomarker_logs")
        for row in sorted(rows, key=lambda r: r["timestamp"], reverse=True):
            instant = datetime.fromisoformat(row["timestamp"]).astimezone()
            if "compound_id" in row:
                if instant < cutoff:
                    continue
                detail = row["compound_id"] + "  " + ("已服用" if row["status"] == "taken" else "已漏服")
            else:
                detail = f'{row["marker"]}  {row["amount"]:g}'
            self.history.insert("end", f"{instant:%Y-%m-%d %H:%M}    {detail}")
