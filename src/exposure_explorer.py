"""Inspect sampled exposure curves without interpolating across dose events."""
import csv
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

COLORS = ('#245687', '#975629', '#377359', '#894969', '#544a90')


def open_exposure(parent, result):
    win = tk.Toplevel(parent)
    win.title('暴露与给药时刻')
    curves = result['curves']
    times = result['times_h']
    entries = {row['name']: row for row in result['entries']}
    ttk.Label(win, text='模型采样浓度（mg/L）随相对时间（h）的变化。短竖线为给药事件；数字对应物质序号。').pack(anchor='w')
    listing = tk.Listbox(win, selectmode='extended', exportselection=False, height=4)
    listing.pack(fill='x')
    for index, curve in enumerate(curves, 1):
        listing.insert('end', f"{index}. {curve['name']} · {curve['interpretation']}")
    listing.selection_set(0, 'end')
    canvas = tk.Canvas(win, width=780, height=300, bg='white')
    canvas.pack(fill='both', expand=True)
    info = tk.StringVar(win)
    ttk.Label(win, textvariable=info, wraplength=760).pack(anchor='w')
    ttk.Label(win, text='当前模型没有估计置信区间或物质间暴露修正。图中展示保存的采样点，实际峰值可能位于点间。').pack(anchor='w')

    def dose_hours(name):
        row = entries[name]
        return [i * row['interval_h'] for i in range(row['count'])]

    def redraw(_event=None):
        canvas.delete('all')
        selected = listing.curselection()
        if not selected or not times:
            info.set('当前选择没有可绘制的暴露结果。请查看报告中的途径、参数和模型限制。')
            return
        right = max(100, canvas.winfo_width() - 26)
        bottom = max(75, canvas.winfo_height() - 48)
        left, top = 85, 24
        horizon = max(times)
        peak = max(max(curves[i]['values']) for i in selected)
        canvas.create_line(left, top, left, bottom, right, bottom)
        for j in range(5):
            fraction = j / 4
            x = left + fraction * (right - left)
            y = bottom - fraction * (bottom - top)
            canvas.create_text(x, bottom + 20, text=f'{horizon * fraction:.4g} h')
            canvas.create_text(left - 5, y, text=f'{peak * fraction:.4g}', anchor='e')
        details = []
        for i in selected:
            curve = curves[i]
            color = COLORS[i % len(COLORS)]
            for t, value in zip(times, curve['values']):
                x = left + (t / horizon if horizon else 0) * (right - left)
                y = bottom - (value / peak if peak else 0) * (bottom - top)
                canvas.create_oval(x-1, y-1, x+1, y+1, fill=color, outline='')
            row = entries[curve['name']]
            for t in dose_hours(curve['name']):
                x = left + (t / horizon if horizon else 0) * (right - left)
                canvas.create_line(x, bottom, x, bottom+7, fill=color)
            last_y = bottom - (curve['values'][-1] / peak if peak else 0) * (bottom-top)
            canvas.create_text(right+3, last_y, text=str(i+1), fill=color, anchor='w')
            details.append(f"{i+1}. {curve['name']}：剂量 {row['dose_mg']} mg，容积 {row['volume_l']} L，半衰期 {row['half_life_h']} h；参数来源：{row.get('source') or '用户假设，未注明来源'}")
        info.set('\n'.join(details))

    def export():
        selected = listing.curselection()
        if not selected:
            return
        path = filedialog.asksaveasfilename(parent=win, defaultextension='.csv', filetypes=[('CSV', '*.csv')])
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8-sig', newline='') as file:
                writer = csv.writer(file)
                writer.writerow(['substance', 'time_h', 'model_concentration_mg_l', 'interpretation', 'snapshot_id'])
                for i in selected:
                    curve = curves[i]
                    for t, value in zip(times, curve['values']):
                        writer.writerow([curve['name'], t, value, curve['interpretation'], result['snapshot_id']])
        except OSError as exc:
            messagebox.showerror('导出失败', str(exc), parent=win)

    ttk.Button(win, text='导出所选曲线采样点', command=export).pack(anchor='w')
    listing.bind('<<ListboxSelect>>', redraw)
    canvas.bind('<Configure>', redraw)
    redraw()
