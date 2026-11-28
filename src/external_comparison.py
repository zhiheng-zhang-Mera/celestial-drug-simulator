"""Compare a saved exposure sample with a researcher-supplied reference."""
import math

ROLES = ('参考行为', '校准数据', '独立观察', '未参与校准的留出数据', '独立性未知')


def references(text):
    rows = []
    for index, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split('|')]
        if len(parts) != 7 or not all(parts):
            raise ValueError(f'外部比较第 {index} 行需填写全部七项。')
        goal, role, time, concentration, source, scope, limits = parts
        if role not in ROLES:
            raise ValueError(f'第 {index} 行的数据用途无效。')
        try:
            time, concentration = float(time), float(concentration)
        except ValueError as exc:
            raise ValueError(f'第 {index} 行需填写数值时间（h）和浓度（mg/L）。') from exc
        if not all(math.isfinite(v) and v >= 0 for v in (time, concentration)):
            raise ValueError(f'第 {index} 行的时间和浓度须为非负有限数值。')
        rows.append(dict(goal=goal, role=role, time_h=time, reference_mg_l=concentration,
                         source=source, conditions=scope, limitations=limits))
    return rows


def comparison_report(result):
    curves = {c['name']: c['values'] for c in result['curves']}
    rows = []
    for entry in result['entries']:
        name = entry['name']
        samples = dict(zip(result['times_h'], curves.get(name, [])))
        for ref in references(entry.get('reference_text', '')):
            row = dict(ref, substance=name)
            value = samples.get(ref['time_h'])
            if value is None:
                row['status'] = '无法比较：缺少同一相对时刻的模型采样点'
            else:
                row.update(status='已对照，待研究者复核', model_mg_l=value,
                           residual_mg_l=value-ref['reference_mg_l'])
            rows.append(row)
    return {'评价指标': '同一物质、同一相对小时的浓度差（模型减参考，mg/L）',
            '参考记录': rows, '软件与数值验证': '本次未执行',
            '独立性与适用性': '数据用途由研究者声明，采样条件、校准独立性及当前人群适用性均需另行复核。'}
