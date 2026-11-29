"""Exposure scope after validation of the input regimen."""
from src.backend.pharmacokinetics.time_course import windows


def assess(entry, regimen):
    reasons = []
    if entry['kind'] not in ('synthetic', 'custom') or entry.get('model_mode') == 'evidence':
        reasons.append('资料描述模式')
    if entry['route'] != 'iv_bolus':
        reasons.append('途径不属于静脉推注')
    if entry.get('administration_events'):
        reasons.append('显式事件表超出固定间隔模型')
    if entry.get('course') == '长期开放':
        reasons.append('开放疗程缺少有限模拟边界')
    if regimen is None and not reasons:
        reasons.append('缺少可计算的给药方案')
    warnings = ['模型未覆盖个体生理、组织分布及反馈。']
    if entry.get('interaction_text') or entry.get('relation_text') or entry.get('tissue_text'):
        warnings.append('研究者登记的机制关系仅供定性复核，未进入浓度方程。')
    horizon = None
    if not reasons:
        horizon = (regimen.count - 1) * regimen.interval_h + 5 * regimen.half_life_h
        for label, _, end in windows(entry.get('window_text', '')):
            if end > horizon:
                warnings.append(f'窗口「{label}」超出本物质的模型观察范围 {horizon:g} h。')
    profile = entry.get('parameter_source') or entry.get('source_profile') or {}
    return dict(eligible=not reasons, excluded_by=reasons, warnings=warnings, horizon_h=horizon,
                parameter_evidence=entry.get('source') or profile.get('source_url') or '未提供可核验来源',
                population=profile.get('population') or '人群适用性未确立',
                interpretation='仅限给定参数的假设曲线' if not reasons else '仅保留描述与证据')
