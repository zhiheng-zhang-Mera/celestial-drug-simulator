"""Structured optional observations in local research context."""
from datetime import date

FIELDS = {
    'name': '指标或状态', 'state': '记录状态', 'value': '数值或描述',
    'unit': '单位', 'date': '记录日期 YYYY-MM-DD', 'source': '资料来源',
    'method': '测量或推断方法', 'confidence': '可信程度与理由', 'relevance': '与研究问题的关系',
}
STATES = ('测量或观察', '推断', '未提供', '未知', '不适用', '未检测', '已确认不存在')


def normalize_observations(rows):
    if not isinstance(rows, list):
        raise ValueError('生理观察须为记录列表。')
    result = []
    for row in rows:
        if not isinstance(row, dict) or set(row) - FIELDS.keys():
            raise ValueError('生理观察字段无效。')
        if any(not isinstance(value, str) for value in row.values()):
            raise ValueError('测量值、单位及来源应使用原始记录文字。')
        clean = {key: row.get(key, '').strip() for key in FIELDS}
        if not clean['name'] or clean['state'] not in STATES:
            raise ValueError('请填写指标并选择记录状态。')
        if clean['state'] in STATES[:2] and not clean['value']:
            raise ValueError('测量或推断记录需要数值或描述。')
        if clean['state'] in STATES[2:] and clean['value']:
            raise ValueError('缺失或不存在的记录请留空数值，依据可填入来源。')
        if clean['date']:
            try:
                date.fromisoformat(clean['date'])
            except ValueError as exc:
                raise ValueError('请使用有效记录日期 YYYY-MM-DD。') from exc
        result.append(clean)
    return result
