"""Pair-specific qualitative evidence and hypotheses."""
from itertools import combinations

LAYERS = ('暴露', '靶点或通路', '共享终点', '时间依赖或延迟', '代谢物')
DIRECTIONS = ('增强', '抵消', '其他', '未知')


def parse(text):
    notes = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split('|')]
        if len(parts) != 6 or not all(parts):
            raise ValueError(f'联用研究第 {number} 行需要六个完整字段。')
        partner, layer, direction, finding, source, conditions = parts
        if layer not in LAYERS or direction not in DIRECTIONS:
            raise ValueError(f'联用研究第 {number} 行的作用层面或方向无效。')
        notes.append(dict(partner=partner, layer=layer, direction=direction, finding=finding,
                          source=source, conditions=conditions, evidence='研究者登记假设，待复核'))
    return notes


def research_view(result):
    by_name = {e['name']: parse(e.get('interaction_text', '')) for e in result['entries']}
    unmatched = [dict(substance=name, **note) for name, notes in by_name.items() for note in notes
                 if note['partner'] not in by_name or note['partner'] == name]
    studies = {frozenset(p['drugs']): p['evidence'] for p in result['pairs']}
    rows = []
    for a, b in combinations(by_name, 2):
        notes = [n for n in by_name[a] if n['partner'] == b] + [n for n in by_name[b] if n['partner'] == a]
        for study in studies.get(frozenset((a, b)), []):
            notes.append(dict(layer='暴露', direction='原研究观察', finding=f"AUC 比率 {study['auc_ratio']}",
                              source=(study.get('source') or {}).get('url') or study['source_location'],
                              conditions=study['context'], evidence=study['evidence_tier']))
        rows.append(dict(pair=[a, b], findings=notes, model_coverage='未计算联用修正'))
    return dict(pairs=rows, unmatched=unmatched)


def describe(view):
    lines = []
    for pair in view['pairs']:
        lines.append(' × '.join(pair['pair']) + ' · ' + pair['model_coverage'])
        for note in pair['findings']:
            lines.append(f"{note['layer']} · {note['direction']} · {note['finding']}\n{note['evidence']} · {note['conditions']} · {note['source']}")
        if not pair['findings']:
            lines.append('本次无配对研究摘录或登记假设。标签机制线索另见交叉作用。')
    for note in view['unmatched']:
        lines.append(f"待匹配研究记录：{note['substance']} × {note['partner']}（请核对方案中的两个名称）")
    return '\n'.join(lines)
