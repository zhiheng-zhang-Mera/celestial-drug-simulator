"""Explicit exposure events retain their recorded, planned or hypothetical origin."""
import math
from datetime import datetime, timedelta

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


def calendar_bounds(start_text, end_text, course, events, interval, count):
    """Anchor elapsed hours to explicit UTC offsets with inclusive end time."""
    def timestamp(raw):
        if not raw:
            return None
        try:
            value = datetime.fromisoformat(raw)
        except ValueError as exc:
            raise ValueError('日期时间须包含日期、时间和 UTC 偏移。') from exc
        if value.utcoffset() is None:
            raise ValueError('起止时间须填写 UTC 偏移，如 +08:00。')
        return value

    start, end = timestamp(start_text), timestamp(end_text)
    if end and (not start or end < start):
        raise ValueError('截止时间需要有效的起始时间，且不能早于起始时间。')
    if course == '长期开放' and (end or count):
        raise ValueError('长期开放方案请留空截止日期和固定总次数。')
    if start:
        for event in events:
            instant = start + timedelta(hours=event['time_h'])
            if end and instant > end:
                raise ValueError('给药事件超出疗程截止时间。')
            event['recorded_time'] = instant.isoformat()
        if end and not events and count and interval:
            if start + timedelta(hours=(count - 1) * interval) > end:
                raise ValueError('按间隔和次数计算的末次给药晚于截止时间。')
