"""Local one-at-a-time sensitivity for the finite synthetic exposure model."""
import math
from dataclasses import replace

from src.backend.pharmacokinetics.exposure import concentration

FACTORS = ('dose_mg', 'volume_l', 'half_life_h', 'interval_h')


def sensitivity(entry, regimen):
    # Hold elapsed time fixed even when the alternative schedule moves its final dose.
    time = (regimen.count - 1) * regimen.interval_h + regimen.half_life_h
    baseline = concentration(regimen, time)
    ranked = []
    for field in FACTORS:
        cases = []
        for scale in (0.9, 1.1):
            value = getattr(regimen, field) * scale
            try:
                alternative = replace(regimen, **{field: value})
                horizon = (alternative.count - 1) * alternative.interval_h + 5 * alternative.half_life_h
                if horizon > 8760 or time > horizon:
                    raise ValueError('超出替代情景观察范围')
                output = concentration(alternative, time)
                if not math.isfinite(output):
                    raise ValueError('超出数值范围')
                cases.append(dict(scale=scale, value=value, concentration_mg_l=output,
                                  absolute_change_mg_l=abs(output-baseline)))
            except (ValueError, OverflowError) as exc:
                cases.append(dict(scale=scale, unavailable=str(exc)))
        deltas = [case['absolute_change_mg_l'] for case in cases if 'absolute_change_mg_l' in case]
        ranked.append(dict(parameter=field, alternatives=cases,
                           max_absolute_change_mg_l=max(deltas) if len(deltas) == 2 else None))
    ranked.sort(key=lambda row: row['max_absolute_change_mg_l'] if row['max_absolute_change_mg_l'] is not None else -1,
                reverse=True)
    return dict(substance=entry['name'], time_h=time, baseline_mg_l=baseline, factors=ranked,
                source=entry.get('source') or '参数依据未注明，需复核',
                interpretation='以基线末次给药后一个半衰期为固定终点。各次仅改变一个参数 ±10%，按浓度最大绝对变化排序；该扰动范围是研究假设。')
