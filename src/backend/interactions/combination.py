"""Component provenance and pair-level evidence coverage for a regimen."""
from itertools import combinations
from src.backend.evidence.substance_profiles import resolve_name


def summarize(result):
    entries = result['entries']
    components = {}
    unresolved = []
    for entry in entries:
        product = entry['name']
        if entry.get('kind') == 'catalog' and entry.get('compound_id'):
            components.setdefault(entry['compound_id'], []).append({'product': product, 'role': '独立条目'})
        ingredients = entry.get('ingredients') or []
        if not ingredients and entry.get('kind') != 'catalog':
            unresolved.append({'product': product, 'name': product})
        for ingredient in ingredients:
            name = ingredient['name']
            identity = resolve_name(name)
            source = {'product': product, 'name': name, 'label_strength': ingredient.get('label_strength', '')}
            if identity:
                components.setdefault(identity, []).append(dict(source, role='标签成分'))
            else:
                unresolved.append(source)

    labels = result.get('label_analysis', {}).get('pairs', [])
    inferred = {frozenset(pair['ids']): pair for pair in labels if pair.get('status') == 'MECHANISM_INFERENCE'}
    studies = {frozenset(pair['drugs']): pair['evidence'] for pair in result['pairs'] if pair.get('evidence')}
    pairs = []
    for left, right in combinations(entries, 2):
        names = [left['name'], right['name']]
        evidence = studies.get(frozenset(names), [])
        label = inferred.get(frozenset((left.get('compound_id'), right.get('compound_id'))))
        classes = []
        if evidence:
            classes.append('有文献观察记录')
        if label:
            classes.append('有历史标签机制线索' if label.get('stale') else '有标签机制线索')
        pairs.append({'products': names, 'coverage': classes, 'study_ids': [e.get('id') for e in evidence],
                      'label_urls': label['sources'] if label else []})
    return dict(components=components, unresolved=unresolved, pairs=pairs,
                covered_pairs=sum(bool(pair['coverage']) for pair in pairs),
                scope='覆盖统计以方案条目对为单位。标签成分关联仅用于识别重复来源，不合并剂量；整组效应未验证。')
