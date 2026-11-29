"""Account for sources of uncertainty in one saved run without assigning probabilities."""
from src.backend.pharmacokinetics.model_description import PARAMETERS


def summarize(report, preflight):
    groups = {
        '参数不确定性': [], '测量误差': [], '人群差异': [], '模型结构': [],
        '输入缺失': [], '来源冲突': [], '情景不匹配': [], '假设敏感性': [],
    }
    for row in report['entries']:
        name = row['name']
        scope = row['model_scope']
        groups['人群差异'].append(f"{name}：{scope['population']}")
        groups['模型结构'].extend(f'{name}：{s}' for s in scope['excluded_by'] + scope['warnings'])
        missing = [label for field, label in PARAMETERS.items() if row.get(field) is None]
        if missing:
            groups['输入缺失'].append(f"{name}：{'、'.join(missing)}")
        if scope['eligible']:
            groups['参数不确定性'].append(f"{name}：参数依据为「{scope['parameter_evidence']}」。未提供参数联合分布。")
            groups['假设敏感性'].append(f'{name}：在该线性模型中，其他输入固定时浓度与单次剂量成正比，与表观容积成反比。半衰期会改变消除和重复给药的累积。')
    for obs in report['context'].get('observations', []):
        groups['测量误差'].append(f"{obs['name']} · {obs['state']} · 方法：{obs['method'] or '未记录'} · 可信程度：{obs['confidence'] or '未记录'}")
    for pair in report['pairs']:
        for study in pair['evidence']:
            if study.get('uncertainty'):
                groups['参数不确定性'].append(f"{study['id']}：{study['uncertainty']}")
            for conflict in study.get('conflicts', []):
                groups['来源冲突'].append(f"{study['id']}：{conflict}")
    for item in preflight.get('source_applicability', []):
        source = item['source']
        title = source['title']
        groups['情景不匹配'].extend(f'{title}：{s}' for s in item['differences'])
        if source.get('conflict_note'):
            groups['来源冲突'].append(f"{title}：{source['conflict_note']}")
        if source.get('parameter_uncertainty'):
            groups['参数不确定性'].append(f"{title}：{source['parameter_uncertainty']}")
    return {'分项说明': {k: v or ['本次未记录具体评估。'] for k, v in groups.items()},
            '量化边界': '曲线是给定输入下的确定性计算。未估计个体预测区间、测量误差分布或临床概率。'}
