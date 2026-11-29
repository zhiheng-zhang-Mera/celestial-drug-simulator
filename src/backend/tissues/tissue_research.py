"""Keep organ-level findings attached to their own sources and scope."""
from collections import defaultdict
from src.backend.anatomy import regions as anatomy

TOPICS = ('组织暴露', '系统暴露', '局部代谢', '特异性靶点', '机制响应', '终点权衡')


def annotations(text):
    result = []
    for index, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split('|')]
        if len(parts) != 7 or not all(parts):
            raise ValueError(f'第 {index} 行组织记录需要七个完整字段；未知资料请标为未知。')
        tissue, topic, endpoint, finding, scope, source, limit = parts
        if topic not in TOPICS:
            raise ValueError(f'第 {index} 行的组织研究类别无效。')
        result.append(dict(tissue=tissue, topic=topic, endpoint=endpoint, finding=finding,
                           scope=scope, source=source, limit=limit, status='研究者摘录，待复核'))
    return result


def compare_tissues(entries):
    groups = defaultdict(list)
    for entry in entries:
        name = entry['name']
        for note in annotations(entry.get('tissue_text', '')):
            groups[name].append(note)
        if entry.get('kind') != 'catalog' or not anatomy.identity(entry):
            continue
        for region in anatomy.highlighted_regions(entry):
            detail = anatomy.region_details(entry, region)
            for item in detail.get('evidence', []):
                groups[name].append(dict(tissue=detail['name'], topic='区域来源资料',
                                         endpoint=item.get('category') or '未注明',
                                         finding=item.get('text') or '未注明',
                                         scope=item.get('section') or '适用条件待核对',
                                         source=item.get('url') or '原文未提供',
                                         status=item.get('review_status') or '未标记',
                                         limit='区域关联不能确定组织浓度或效应大小'))
    return dict(groups)


def describe(groups):
    lines = ['按物质和终点并列显示原始资料。系统暴露不能代替局部浓度；跨组织对照需核对单位、时间及研究条件。']
    for name, notes in groups.items():
        for note in sorted(notes, key=lambda r: (r['endpoint'], r['tissue'])):
            lines.append(f"{name} · {note['endpoint']} · {note['tissue']}（{note['topic']}）\n"
                         f"{note['finding']}\n条件或原文位置：{note['scope']}\n"
                         f"{note['status']} · {note['source']}\n局限：{note['limit']}")
    return '\n\n'.join(lines)
