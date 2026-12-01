"""Celestial Drug Simulator desktop workspace with a clinical reading shell."""
import os
import sys
import tkinter as tk
from pathlib import Path

try:
    from celestial_single_instance import enforce_single_instance
    from celestial_branding import apply_window_icon
    from celestial_help import attach_help
except ModuleNotFoundError:  # direct `python src/app.py` from the repository root
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from celestial_single_instance import enforce_single_instance
    from celestial_branding import apply_window_icon
    from celestial_help import attach_help

DEFAULT_TITLE = 'Celestial Drug Simulator · 人体作用与证据'
_INSTANCE_GUARD = None

HELP_TEXTS = {
    'data-status': (
        '这里显示本地资料与在线查询的当前状态。默认使用随程序提供的本地药典与来源事实；'
        '点击「Mayo 更新」时向 Mayo 发送查询名；方案在线分析时向 openFDA 发送支持的目录成分名。两种查询均不会发送'
        '方案、生理或基因数据。状态文字只反映本机缓存/在线结果，不代表临床结论。'
    ),
    'nav': (
        '工作区可继续研究任务和查阅导出的报告。另有「人体作用」与「多药方案 / 联用机制」页面。切换只改变本机界面，不联网、'
        '不提交数据；选中物质或方案会在两个页面间共享，但不会上传到任何服务。'
    ),
}


def window_title():
    """Production title, with a development-only override for parallel UI checks."""
    return os.environ.get('CELESTIAL_DRUG_TITLE') or DEFAULT_TITLE


def build(window):
    """Construct the full window and return its main parts (used by app and tools)."""
    from src.frontend import theme as ui
    from src.frontend.physiology.body_ui import AnatomyWorkspace, apply_theme
    from src.frontend.regimen.regimen_ui import RegimenWorkspace
    from src.frontend.navigation import SegmentedNav
    from src.application.services.home import load_catalog

    window._celestial_branding = apply_window_icon(window, 'celestial-drug-simulator')
    window.title(window_title())
    window.geometry('1440x900')
    window.minsize(1024, 720)
    apply_theme(window)
    palette = ui.PAPER

    # ------------------------------------------------------------- top bar
    top = tk.Frame(window, bg=palette['bgElevated'], height=56)
    top.pack(fill='x')
    top.pack_propagate(False)
    brand_box = tk.Frame(top, bg=palette['bgElevated'])
    brand_box.pack(side='left', padx=(24, 0))
    tk.Label(brand_box, text='CELESTIAL / DRUG', font=(ui.MONO, 9, 'bold'),
             fg=palette['accent'], bg=palette['bgElevated']).pack(side='left', padx=(0, 14))
    tk.Label(brand_box, text='人体作用与证据', font=(ui.FONT, 15, 'bold'),
             fg=palette['ink'], bg=palette['bgElevated']).pack(side='left')
    tk.Label(brand_box, text='医疗模块', font=(ui.FONT, 9), fg=palette['ink3'],
             bg=palette['bgElevated']).pack(side='left', padx=(10, 0))

    center = tk.Frame(top, bg=palette['bgElevated'])
    center.pack(side='left', padx=(32, 0))
    ui.text(center, '当前物质', size=8, fg=palette['ink3'],
            bg=palette['bgElevated']).pack(side='left', padx=(0, 8))
    substance_var = tk.StringVar(value='未选择物质')
    tk.Label(center, textvariable=substance_var, font=(ui.FONT, 10, 'bold'),
             fg=palette['ink'], bg=palette['bgElevated']).pack(side='left')

    right = tk.Frame(top, bg=palette['bgElevated'])
    right.pack(side='right', padx=(0, 24))
    data_var = tk.StringVar(value='在线查询就绪 · 仅发送药名')
    tk.Label(right, text='●', font=(ui.FONT, 7), fg=palette['gain'],
             bg=palette['bgElevated']).pack(side='left')
    tk.Label(right, textvariable=data_var, font=(ui.FONT, 9), fg=palette['ink2'],
             bg=palette['bgElevated']).pack(side='left', padx=(4, 0))
    attach_help(right, 'data-status', HELP_TEXTS['data-status'],
                title='资料与在线状态').pack(side='left', padx=(8, 0))
    ui.hairline(window).pack(fill='x')

    # ------------------------------------------------------------ navigation
    nav_row = tk.Frame(window, bg=palette['bg'], padx=24, pady=14)
    nav_row.pack(fill='x')
    nav = SegmentedNav(nav_row, size=11, bg=palette['bg'])
    nav.pack(side='left')
    tk.Button(nav_row, text='研究任务', command=lambda: workspace.open_task()).pack(side='left', padx=8)
    nav.add('workspace', '工作区')
    nav.add('body', '人体作用')
    nav.add('regimen', '多药方案 / 联用机制')
    attach_help(nav_row, 'nav', HELP_TEXTS['nav'],
                title='页面切换').pack(side='left', padx=(8, 0))
    ui.text(nav_row, '本机数据 · 研究记录，不构成医学建议', size=8,
            fg=palette['ink3']).pack(side='right', pady=6)

    # ------------------------------------------------------------ status line
    # The status line is packed before the expanding view stack so it keeps its
    # height at small window sizes (pack allocates in call order).
    bottom = tk.Frame(window, bg=palette['bg'], height=30)
    bottom.pack(side='bottom', fill='x')
    bottom.pack_propagate(False)
    ui.hairline(bottom).pack(fill='x')
    baseline_var = tk.StringVar(value='基线：体重未填写 · 年龄未填写 · 基因 0 项')
    tk.Label(bottom, textvariable=baseline_var, font=(ui.FONT, 8), fg=palette['ink3'],
             bg=palette['bg'], anchor='w').pack(side='left', padx=24)
    tk.Label(bottom, text='未上传 · 不提供个人用药建议', font=(ui.FONT, 8),
             fg=palette['ink3'], bg=palette['bg']).pack(side='right', padx=24)

    # --------------------------------------------------------------- views
    stack = tk.Frame(window, bg=palette['bg'])
    stack.pack(fill='both', expand=True)
    stack.rowconfigure(0, weight=1)
    stack.columnconfigure(0, weight=1)
    body_host = tk.Frame(stack, bg=palette['bg'])
    regimen_host = tk.Frame(stack, bg=palette['bg'])
    for frame in (body_host, regimen_host):
        frame.grid(row=0, column=0, sticky='nsew')

    def show(key):
        if key == 'workspace':
            workspace.refresh()
            workspace.tkraise()
        else:
            (body_host if key == 'body' else regimen_host).tkraise()

    nav.on_change = show

    def body_state(info):
        substance_var.set(info.get('substance') or '未选择物质')
        baseline_var.set(info.get('baseline') or baseline_var.get())

    def data_state(online):
        data_var.set('在线查询就绪 · 仅发送药名' if online else '离线资料 · 使用本地缓存与来源事实')

    catalog = load_catalog()
    from src.application.services.substances import load_entries
    for entry in load_entries(include_cache=False):
        if entry.get('has_profile'):
            catalog['compounds'].setdefault(entry['identity'], {})
    regimen = RegimenWorkspace(regimen_host, nav, on_data_state=data_state)
    body = AnatomyWorkspace(body_host, catalog, regimen.selected_item, lambda: regimen.context,
                            regimen.open_context, regimen.open_sources,
                            lambda: nav.select('regimen'), on_state=body_state)
    regimen.body = body
    body.pack(fill='both', expand=True)
    regimen.pack(fill='both', expand=True)
    from src.frontend.home.workspace import Workspace
    workspace = Workspace(stack, regimen, nav.select, catalog)
    workspace.grid(row=0, column=0, sticky='nsew')
    from src import storage
    from src.frontend.navigation import DashboardMode
    from src.ui.daily_dashboard import DailyDashboard
    from src.ui.research_workbench import research_controls

    daily = DailyDashboard(stack, regimen, nav.select)
    daily.grid(row=0, column=0, sticky='nsew')
    research_controls(workspace)
    modes = SegmentedNav(top, bg=palette['bgElevated'])
    modes.pack(side='left', padx=12)
    modes.add(DashboardMode.DAILY, '日常记录')
    modes.add(DashboardMode.RESEARCH, '研究工作台')

    def landing(key):
        if key == 'workspace' and modes.current() == DashboardMode.DAILY:
            daily.refresh()
            daily.tkraise()
        else:
            show(key)

    def switch(mode):
        regimen.persist_daily = mode == DashboardMode.DAILY
        prefix = "" if regimen.persist_daily else "research_"
        regimen.rows = storage.load_state(prefix + "regimen", [])
        regimen.context = storage.load_state(prefix + "context", {})
        regimen.refresh()
        storage.save_state('mode', mode.value)
        nav.select('workspace', notify=False)
        landing('workspace')

    nav.on_change = landing
    modes.on_change = switch
    modes.select(DashboardMode(storage.load_state('mode', 'research')))
    window.bind('<Alt-m>', lambda _: modes.select(
        DashboardMode.DAILY if modes.current() == DashboardMode.RESEARCH else DashboardMode.RESEARCH))
    return dict(window=window, nav=nav, modes=modes, daily=daily, body=body, regimen=regimen,
                substance=substance_var, baseline=baseline_var, data=data_var)


def main():
    global _INSTANCE_GUARD
    if len(sys.argv) > 1:
        import argparse
        parser = argparse.ArgumentParser()
        actions = parser.add_mutually_exclusive_group()
        actions.add_argument('--log-dose', nargs=2, metavar=('COMPOUND_ID', 'TIMESTAMP'))
        actions.add_argument('--batch-simulate', metavar='CONFIG')
        parser.add_argument('--out')
        args = parser.parse_args()
        if args.log_dose:
            from src.storage import log_dose
            log_dose(*args.log_dose)
            return
        if args.batch_simulate:
            if not args.out:
                parser.error('--batch-simulate requires --out')
            from src.backend.simulation.research_batch import batch
            batch(Path(args.batch_simulate), Path(args.out))
            return
    # Host-wide single instance: the guard must be held for the whole UI lifetime.
    _INSTANCE_GUARD = enforce_single_instance(
        'celestial-drug-simulator', 'simulator', window_title())
    window = tk.Tk()
    build(window)
    window.mainloop()


if __name__ == '__main__':
    main()
