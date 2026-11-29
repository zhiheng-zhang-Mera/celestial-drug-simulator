"""Describe the exposure calculation actually included in a report."""
from src.backend.pharmacokinetics.exposure import MODEL_ID, KERNEL_VERSION

PARAMETERS = {
    'dose_mg': '单次剂量（mg）', 'volume_l': '表观容积（L）', 'half_life_h': '半衰期（h）',
    'interval_h': '给药间隔（h）', 'count': '给药次数',
}


def model_description(entries, curves):
    computed = {curve['name'] for curve in curves}
    records = []
    for entry in entries:
        inputs = {}
        for key, label in PARAMETERS.items():
            value = entry.get(key)
            origin = '方案输入，取得方式未注明'
            if value is None:
                origin = '未提供'
            elif key == 'half_life_h' and entry.get('parameter_source', {}).get(key) == value:
                origin = '来源档案所列值'
            elif entry.get('kind') == 'synthetic':
                origin = '用户设定的模型参数'
            inputs[label] = {'值': value, '取得方式': origin}
        records.append({'物质': entry['name'], '给药途径': entry['route'],
                        '本次使用': '已计算暴露曲线' if entry['name'] in computed else '未计算暴露曲线',
                        '参数': inputs, '输入来源说明': entry.get('source') or '未注明',
                        '限制标记': entry.get('gaps', [])})
    return {'模型': '单室静脉推注模型', '模型标识': MODEL_ID, '内核版本': KERNEL_VERSION,
            '用途': '研究固定间隔重复推注下，给定参数与模型浓度时间过程之间的关系。',
            '适用条件': '有限次数、等量、固定间隔、静脉推注，参数由方案给定。',
            '假设': ['瞬时分布于单室', '表观容积与半衰期固定', '一级消除', '每次给药的浓度贡献线性相加'],
            '输出': '给药后采样浓度（mg/L）及相对时间（h）',
            '范围之外': ['其他给药途径与不规则事件', '联用暴露修正', '个体生理或基因修正', '组织分布及临床效应'],
            '验证边界': '合成研究模型；本次运行未开展外部数据验证或个体校准。',
            '本次条目': records}

def reassessment(report, catalog_id):
    model = report.get('model_description') or {}
    notices = []
    if report.get('snapshot_id') != catalog_id:
        notices.append('目录快照已变化')
    if not model.get('模型标识') or not model.get('内核版本'):
        notices.append('旧报告缺少完整模型标识')
    elif (model['模型标识'], model['内核版本']) != (MODEL_ID, KERNEL_VERSION):
        notices.append('当前模型与历史内核不同')
    if not report.get('parameter_set'):
        notices.append('缺少独立参数集记录')
    return '；'.join(notices) + '，需复核' if notices else '目录及模型版本一致；参数依据和外部来源仍需核对'
