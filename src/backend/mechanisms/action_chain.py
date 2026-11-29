"""Render the scientific record as discrete, attributed relationships."""
from src.backend.reports.report_model import individual_view
from src.backend.physiology.system_relations import SYSTEM_STAGES


STAGES = ('活性成分', '代谢产物', '作用靶点', '机制与通路', '组织或系统响应', '联合暴露终点', '潜在不良效应')
RELATIONS = ('直接作用', '间接作用', '相关性', '机制推断', '已观察结果', '未判定')


def read_annotations(text):
    edges = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = [value.strip() for value in line.split('|')]
        if len(parts) != 8 or not all(parts):
            raise ValueError(f'作用关系第 {number} 行须填写八个字段；条件或局限未知时请注明未知。')
        stage, origin, target, relation, reason, source, scope, uncertainty = parts
        if stage not in (*STAGES, *SYSTEM_STAGES) or relation not in RELATIONS:
            raise ValueError(f'作用关系第 {number} 行的环节或关系分类无效。')
        edges.append(dict(stage=stage, origin=origin, target=target, relation=relation,
                          evidence='研究者登记，待复核 · ' + reason, sources=[source],
                          conditions=scope, uncertainty=uncertainty))
    return edges


def build_chains(result):
    people = individual_view(result, result.get('label_analysis') or {})
    chains = []
    for entry, person in zip(result['entries'], people):
        name = entry['name']
        edges = read_annotations(entry.get('relation_text', ''))
        pd = person.get('pd') or {}
        profile = entry.get('source_profile') or {}
        conditions = profile.get('population') or '人群未注明'
        def add(stage, origin, target, relation, evidence, sources, scope, uncertainty):
            if target:
                edges.append(dict(stage=stage, origin=origin, target=target, relation=relation,
                                  evidence=evidence, sources=sources, conditions=scope, uncertainty=uncertainty))

        for ingredient in entry.get('ingredients', []):
            add('活性成分', name, ingredient['name'], '产品标签登记', '用户提供',
                [entry['source']] if entry.get('source') else [], ingredient.get('label_strength') or '含量未知',
                '成分身份及含量需核对原标签')
        for stage, field, relation in [('作用靶点', 'target', '药效资料所述靶点'),
                                       ('机制与通路', 'mechanism', '机制描述')]:
            add(stage, name, pd.get(field), relation, pd.get('evidence_grade_label'), pd.get('sources', []),
                conditions, pd.get('uncertainty'))
        for effect in pd.get('effects', []):
            add('组织或系统响应', name, effect, '机制相关响应', pd.get('evidence_grade_label'),
                pd.get('sources', []), conditions, pd.get('uncertainty'))
        for pair in result.get('pairs', []):
            if name not in pair['drugs']:
                continue
            for study in pair['evidence']:
                add('联合暴露终点', ' × '.join(pair['drugs']), f"AUC 比率 {study['auc_ratio']}",
                    '原研究已观察结果', study.get('evidence_tier'), [study.get('source') or {}],
                    study.get('context'), study.get('uncertainty'))
        for pair in (result.get('label_analysis') or {}).get('pairs', []):
            if entry.get('compound_id') and entry['compound_id'] in pair['ids'] and pair['status'] == 'MECHANISM_INFERENCE':
                add('联用机制', ' × '.join(pair['ids']), pair['summary'], '机制推断', pair['status'],
                    pair['sources'], '仅限所引标签条件', '未验证当前组合的临床效应')
        chains.append(dict(name=name, edges=edges, missing=[s for s in STAGES if not any(e['stage'] == s for e in edges)]))
    return chains


def describe(chain):
    lines = []
    for edge in chain['edges']:
        lines.append(f"{edge['stage']} · {edge['relation']}\n{edge['origin']} → {edge['target']}")
        lines.append(f"条件：{edge['conditions'] or '未注明'}\n证据：{edge['evidence'] or '待复核'}\n不确定性：{edge['uncertainty'] or '未报告'}")
        sources = [' '.join(str(s.get(k) or '') for k in ('label', 'section', 'url')).strip()
                   if isinstance(s, dict) else s for s in edge['sources']]
        lines.append('来源：' + ('；'.join(filter(None, sources)) or '缺失'))
    lines.append('尚缺可追溯关系：' + '、'.join(chain['missing']))
    return '\n'.join(lines)
