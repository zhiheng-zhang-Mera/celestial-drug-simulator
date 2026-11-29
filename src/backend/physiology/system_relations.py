"""Inspect explicitly annotated physiological relationships across a regimen."""
from collections import defaultdict

SYSTEM_STAGES = ('器官组织互作', '内源调节', '反馈', '次级响应', '延迟', '适应', '恢复', '状态转换', '共享终点')


def system_view(chains):
    edges = []
    endpoints = defaultdict(list)
    for chain in chains:
        for edge in chain['edges']:
            if edge['stage'] not in SYSTEM_STAGES:
                continue
            row = dict(edge, substance=chain['name'])
            index = len(edges)
            edges.append(row)
            endpoints[row['target']].append(index)
    shared = {}
    for target, indices in endpoints.items():
        sources = {(edges[i]['substance'], edges[i]['origin']) for i in indices}
        if len(sources) > 1:
            shared[target] = indices
    return dict(edges=edges, shared_endpoints=shared,
                scope='研究者登记的定性关系；相同终点名称仅用于对照，各项作用不作数值叠加。')


def describe_systems(view):
    lines = [view['scope']]
    for index, row in enumerate(view['edges'], 1):
        lines.extend([f"{index}. {row['substance']} · {row['stage']} · {row['origin']} → {row['target']}",
                      f"{row['relation']} · {row['evidence']}\n条件与时间：{row['conditions']}\n局限：{row['uncertainty']}",
                      '来源：' + '；'.join(row['sources'])])
    for endpoint, indices in view['shared_endpoints'].items():
        lines.append(f"共享终点「{endpoint}」涉及关系 " + '、'.join(str(i+1) for i in indices))
    return '\n\n'.join(lines)
