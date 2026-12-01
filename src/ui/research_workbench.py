"""Desktop entry to the same batch workflow used by the CLI."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from concurrent.futures import ThreadPoolExecutor

from src.backend.simulation.research_batch import batch
from src.storage import save_run


def research_controls(workspace):
    def run():
        config = filedialog.askopenfilename(parent=workspace, filetypes=[("Model JSON", "*.json")])
        if not config:
            return
        folder = filedialog.askdirectory(parent=workspace)
        if not folder:
            return
        button.configure(state="disabled")
        pool = ThreadPoolExecutor(max_workers=1)
        future = pool.submit(batch, Path(config), Path(folder))
        pool.shutdown(wait=False)
        def finish():
            if not future.done():
                workspace.after(200, finish)
                return
            button.configure(state="normal")
            try:
                result = future.result()
                save_run(result)
                plot = tk.Toplevel(workspace)
                plot.title("假设队列浓度分布")
                ttk.Label(plot, text=f"虚拟队列第 5、50 和 95 百分位 · 导出到 {folder}").pack()
                canvas = tk.Canvas(plot, width=640, height=280, bg="white")
                canvas.pack()
                rows = result["trajectory"]
                maximum = max(row[4] for row in rows) or 1
                for col, color in ((2, "#6c8793"), (3, "#17435b"), (4, "#6c8793")):
                    points = [(56 + 550*r[0]/rows[-1][0], 240 - 200*r[col]/maximum) for r in rows]
                    canvas.create_line(points, fill=color, width=2)
                canvas.create_text(45, 20, text=f"{maximum:.3g} mg/L")
                canvas.create_text(560, 260, text=f"{rows[-1][0]} h")
                ttk.Label(plot, text="局部 AUC 弹性   " + "   ".join(
                    f"{k}: {v:.2f}" for k,v in result["auc_elasticity"].items())).pack()
            except Exception as exc:
                messagebox.showerror("虚拟队列", str(exc), parent=workspace)
        workspace.after(200, finish)
    button = ttk.Button(workspace, text="运行假设 PK 模型与虚拟队列（JSON）", command=run)
    button.pack(anchor="w")
