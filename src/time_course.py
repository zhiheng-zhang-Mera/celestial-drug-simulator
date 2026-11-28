"""Compare saved exposure samples and regimen changes within elapsed-hour windows."""
import math


def windows(text):
    result = []
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = [v.strip() for v in line.split('|')]
        if len(parts) != 3 or not parts[0]:
            raise ValueError(f'第 {i} 个观察窗口需要名称、起始小时和截止小时。')
        try:
            start, end = map(float, parts[1:])
        except ValueError as exc:
            raise ValueError(f'第 {i} 个窗口的起止时间须为数值。') from exc
        if not all(map(math.isfinite, (start, end))) or not 0 <= start < end:
            raise ValueError(f'第 {i} 个窗口需要有限且递增的非负时间。')
        result.append((parts[0], start, end))
    return result


def summarize(report):
    curves = {c['name']: c['values'] for c in report['curves']}
    times = report['times_h']
    summaries = []
    for entry in report['entries']:
        name = entry['name']
        values = curves.get(name, [])
        intervals = windows(entry.get('window_text', ''))
        count, interval = entry.get('count'), entry.get('interval_h')
        events = entry.get('administration_events') or []
        scheduled = (not events and count and interval)
        if not intervals and values and scheduled:
            last = (count-1)*interval
            if last > 0:
                intervals.append(('重复给药期', 0, last))
            intervals.append(('末次给药后', last, times[-1]))
        for label, start, end in intervals:
            samples = [(t, v) for t, v in zip(times, values) if start <= t <= end]
            changes = [e for e in events if start <= e['time_h'] <= end]
            record = dict(substance=name, window=label, start_h=start, end_h=end,
                          events=changes, sample_count=len(samples), course=entry.get('course') or '未指定')
            if scheduled:
                record['regular_doses'] = sum(start <= i*interval <= end for i in range(count))
            if samples:
                record.update(first=samples[0], last=samples[-1],
                              sampled_range_mg_l=[min(v for _, v in samples), max(v for _, v in samples)],
                              extends_beyond_model=end > times[-1])
            summaries.append(record)
    return summaries


def describe(rows):
    lines = ['窗口包含两个边界；相邻窗口可能共享边界采样点。长期反馈、适应及组织恢复尚未建模。']
    for row in rows:
        lines.append(f"{row['substance']} · {row['window']} · {row['start_h']:g}–{row['end_h']:g} h · {row['course']}")
        if 'regular_doses' in row:
            lines.append(f"窗口内计划给药 {row['regular_doses']} 次")
        lines.extend(f"{e['time_h']:g} h · {e['action']} · {e['origin']}" for e in row['events'])
        if row['sample_count']:
            t0, v0 = row['first']
            t1, v1 = row['last']
            lines.append(f"首末采样浓度：{t0:g} h 时 {v0:.5g} mg/L，{t1:g} h 时 {v1:.5g} mg/L。")
            if row['extends_beyond_model']:
                lines.append('窗口超出采样范围，超出部分无模型结果。')
        else:
            lines.append('窗口内无可用暴露采样点。')
    return '\n'.join(lines)
