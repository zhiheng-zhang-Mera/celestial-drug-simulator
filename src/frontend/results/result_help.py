"""Reading guidance scoped to a selected substance and a single saved run."""
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText


def reading_notes(result, index):
    entry = result['entries'][index]
    name = entry['name']
    curve = next((c for c in result.get('curves', []) if c['name'] == name), None)
    basic = [f"所选物质：{name}", f"给药记录来源：{entry.get('schedule_origin') or '未记录'}"]
    professional = []
    if curve:
        basic.append('时间以小时计。每个点表示该时刻的模型浓度，单位为 mg/L。')
        professional.append('本次曲线使用单室静脉推注模型。表观容积将给药量换算为模型中的浓度；半衰期决定模型中的浓度衰减速度。')
        for key, label, unit in [('dose_mg', '剂量', 'mg'), ('volume_l', '表观容积', 'L'),
                                 ('half_life_h', '半衰期', 'h'), ('interval_h', '给药间隔', 'h')]:
            professional.append(f"{label}：{entry.get(key)} {unit}")
        professional.append('曲线未包含联用修正或个体校准。')
    else:
        basic.append('本次没有该物质的浓度曲线。可查看下方记录的研究条件和资料缺口。')
        professional.append(f"给药途径：{entry.get('route')}。当前输入与模型支持范围决定能否生成暴露曲线。")
    profile = entry.get('parameter_source') or entry.get('source_profile') or {}
    research = [f"本次资料快照：{result.get('snapshot_id', '未记录')}",
                f"参数来源：{entry.get('source') or profile.get('source_url') or '未注明'}",
                f"参数适用人群：{profile.get('population') or '资料未注明'}"]
    records = (result.get('label_analysis') or {}).get('records', [])
    if index < len(records):
        record = records[index]
        research.append(f"标签资料：{record.get('status')} · {record.get('url') or '缺少原文链接'}")
    studies = [study for pair in result.get('pairs', []) if name in pair.get('drugs', [])
               for study in pair.get('evidence', [])]
    if studies:
        basic.append(f'本次找到 {len(studies)} 条涉及该物质的联用研究记录。其观察结果受原研究条件限制。')
        professional.append('AUC 是浓度随时间曲线下的面积。研究中报告的 AUC 比率描述原研究条件下两种情景的暴露之比。')
    for study in studies:
        research.extend([study.get('source_location') or '原文位置缺失',
                         f"研究条件：{study.get('context') or '未注明'}",
                         f"不确定性：{study.get('uncertainty') or '未报告'}",
                         (study.get('source') or {}).get('url') or '缺少来源链接'])
    if entry.get('gaps'):
        research.append('本次记录的缺口：' + '、'.join(entry['gaps']))
    return basic, professional, research


def open_reading_guide(parent, result):
    win = tk.Toplevel(parent)
    win.title('解读本次结果')
    selector = ttk.Combobox(win, state='readonly', values=[e['name'] for e in result['entries']])
    selector.pack(fill='x')
    selector.current(0)
    tabs = ttk.Notebook(win)
    tabs.pack(fill='both', expand=True)
    views = []
    for label in ('基础含义与单位', '专业参数与机制', '研究来源与限制'):
        view = ScrolledText(tabs, width=78, height=18, wrap='word')
        tabs.add(view.frame, text=label)
        views.append(view)

    def refresh(_event=None):
        for view, lines in zip(views, reading_notes(result, selector.current())):
            view.configure(state='normal')
            view.delete('1.0', 'end')
            view.insert('end', '\n\n'.join(lines))
            view.configure(state='disabled')

    selector.bind('<<ComboboxSelected>>', refresh)
    refresh()
