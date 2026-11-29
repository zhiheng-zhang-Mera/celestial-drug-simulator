"""Compare directional annotations; mechanism overlap is hypothesis-level evidence."""
from itertools import combinations


def compare_candidates(matches):
    results = []
    for (left, a), (right, b) in combinations(matches.items(), 2):
        if not a.get('名称候选') or not b.get('名称候选'):
            continue
        x, y = a['关系索引'], b['关系索引']
        clues = []
        for first, second, source, affected in ((x, y, left, right), (y, x, right, left)):
            substrates = {target for predicate, target in second if predicate == 'substrate_of'}
            antagonists = {target for predicate, target in second if predicate == 'antagonist_of'}
            for predicate, target in first:
                if predicate == 'agonist_of' and target in antagonists:
                    clues.append(dict(机制='同靶点激动与拮抗', 共享蛋白=target, 激动方=source, 拮抗方=affected))
                if predicate in ('inhibits', 'induces') and target in substrates:
                    clues.append(dict(机制=predicate, 共享蛋白=target, 作用方=source, 可能受影响方=affected))
        shared = {(p, t) for p, t in x if p in ('substrate_of', 'agonist_of', 'antagonist_of')} & set(map(tuple, y))
        for predicate, target in sorted(shared):
            clues.append(dict(机制='共同作用关系', 关系=predicate, 共享蛋白=target))
        direct = b['名称候选'] in a.get('方案内直接配对', []) or a['名称候选'] in b.get('方案内直接配对', [])
        results.append({'双方': [left,right], '数据库直接配对记录': direct, '机制线索': clues,
                        '证据范围': '候选身份；数据库配对与机制推断均需核查原始研究。',
                        '检索截断': a['截断'] or b['截断'], '定量准入': False})
    return results
