"""Single bolus, parallel irreversible first-order pathways in molar units."""
import math


def positive(value, label):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f'{label} 必须是有来源的有限正数。')
    return value


def profile(parameters, time_h):
    if parameters.get('model') != 'parallel-first-order-iv' or parameters.get('route') != 'iv_bolus':
        raise ValueError('仅支持来源明确的单次静脉推注、线性一室、一对一摩尔形成模型。')
    parent = positive(parameters.get('initial_umol'), '初始母体物质量 µmol')
    volume = positive(parameters.get('parent_volume_l'), '母体分布容积 L')
    direct = positive(parameters.get('parent_other_loss_h'), '其他消除速率 h⁻¹')
    products = parameters.get('metabolites')
    if not isinstance(products, list) or not 1 <= len(products) <= 32:
        raise ValueError('需要 1–32 个独立代谢产物。')
    branches = {}
    for product in products:
        if not isinstance(product,dict) or not isinstance(product.get('id'),str) or not product['id'].strip():
            raise ValueError('代谢产物缺少标识。')
        if product['id'] in branches:
            raise ValueError('代谢产物标识重复。')
        branches[product['id']] = (positive(product.get('formation_h'), '形成速率'),
                                   positive(product.get('loss_h'), '代谢物消除速率'),
                                   positive(product.get('volume_l'), '代谢物分布容积'))
    rate = direct + sum(row[0] for row in branches.values())
    if not math.isfinite(rate):
        raise ValueError('总消除速率超出范围。')
    t = positive(time_h, '时间 h')
    concentration = {}
    for key,(formation,loss,v) in branches.items():
        delta = abs(rate-loss)
        factor = t if delta == 0 else -math.expm1(-delta*t)/delta
        concentration[key] = parent * (formation * factor) * math.exp(-min(rate,loss)*t)/v
    result = {'母体':parent*math.exp(-rate*t)/volume, **concentration}
    if '母体' in branches or not all(math.isfinite(x) for x in result.values()):
        raise ValueError('标识冲突或计算超出范围。')
    return {'时间 h':t,'浓度 µmol/L':result,'模型':parameters['model'],
            '限制':'仅按原研究条件计算；未建模吸收、反馈、饱和、重复给药或临床结局。'}
