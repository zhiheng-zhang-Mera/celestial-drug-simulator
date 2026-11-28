"""Explicit exposure events retain their recorded, planned or hypothetical origin."""
import math

ORIGINS = ('计划', '实际记录', '假设')
ACTIONS = ('给药', '负荷', '维持', '调整', '暂停', '恢复', '停止', '切换')


def parse_events(text, origin):
    if origin not in ORIGINS:
        raise ValueError('请选择时间线的资料类型。')
    events = []
    for index, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split('|', 3)]
        if len(parts) < 2 or parts[1] not in ACTIONS:
            raise ValueError(f'事件第 {index} 行需要相对小时和有效动作。')
        try:
            hour = float(parts[0])
            amount = float(parts[2]) if len(parts) > 2 and parts[2] else None
        except ValueError as exc:
            raise ValueError(f'事件第 {index} 行的小时或剂量无效。') from exc
        if not math.isfinite(hour) or hour < 0:
            raise ValueError(f'事件第 {index} 行的时间必须为有限非负数。')
        if amount is not None and (not math.isfinite(amount) or amount <= 0 or parts[1] in ('暂停', '停止')):
            raise ValueError(f'事件第 {index} 行的剂量无效；暂停和停止请留空剂量。')
        events.append(dict(time_h=hour, action=parts[1], dose_mg=amount,
                           note=parts[3] if len(parts) == 4 else '', origin=origin))
    return sorted(events, key=lambda event: event['time_h'])
