"""Build and validate regimen inputs for the research simulation."""
from src.backend.simulation.engine import inspect_inputs
from src.backend.simulation.dose_events import parse_events, calendar_bounds
from src.backend.mechanisms.action_chain import read_annotations
from src.backend.interactions import pair_research
from src.backend.pharmacokinetics import time_course
from src.backend.validation import external_comparison
from src.backend.tissues import tissue_research


PRODUCT_FIELDS = {
    'product_name': '商品名 / 复方产品名', 'chemical_form': '盐型、异构体、前药或代谢物',
    'product_identifier': '产品或化合物标识', 'preparation': '剂型、浓度及释放特征',
    'ingredient_text': '标签成分（名称|含量及单位，多项用；分隔）',
}


def editor_item(values, route, custom=False, advanced=False, category='medicine'):
    from src.application.services.substances import resolve_name, profile_for
    name = values.get('name', '').strip()
    details = {key: str(values.get(key) or '').strip() for key in PRODUCT_FIELDS}
    components = []
    for line in details['ingredient_text'].split('；'):
        if not line.strip():
            continue
        ingredient, _, strength = line.partition('|')
        if not ingredient.strip():
            raise ValueError('成分行缺少名称；未知成分请标记为“未知”。')
        components.append({'name': ingredient.strip(), 'label_strength': strength.strip()})
    specified_product = components or details['chemical_form'] or details['product_name']
    identity = resolve_name(name) if not (custom or advanced or specified_product) else None
    profile = profile_for(identity, route) if identity else None

    def number(key, integer=False):
        raw = values.get(key, '')
        value = '' if raw is None else str(raw).strip()
        return (int(value) if integer else float(value)) if value else None

    item = dict(name=name, kind='catalog' if identity else 'custom', compound_id=identity or '',
                category=category, route=route, source=values.get('source', '').strip(),
                dose_mg=number('dose_mg'), interval_h=number('interval_h'), count=number('count', True),
                model_mode='evidence', volume_l=None, half_life_h=(profile or {}).get('half_life_h'))
    item.update(details)
    item['ingredients'] = components
    item['identity_status'] = ('目录精确匹配' if identity else
                               '合成假设' if advanced else '本地记录 · 身份待核对')
    if advanced:
        item.update(kind='synthetic', model_mode='synthetic', volume_l=number('volume_l'),
                    half_life_h=number('half_life_h'))
    if profile:
        item['parameter_source'] = profile
    item['relation_text'] = values.get('relation_text', '')
    read_annotations(item['relation_text'])
    item['interaction_text'] = values.get('interaction_text', '')
    pair_research.parse(item['interaction_text'])
    item['window_text'] = values.get('window_text', '')
    time_course.windows(item['window_text'])
    item['reference_text'] = values.get('reference_text', '')
    external_comparison.references(item['reference_text'])
    item['tissue_text'] = values.get('tissue_text', '')
    tissue_research.annotations(item['tissue_text'])
    origin = values.get('schedule_origin', '假设')
    text = values.get('event_text', '')
    events = parse_events(text, origin)
    start = values.get('start_at', '').strip()
    end = values.get('end_at', '').strip()
    course = values.get('course', '') or '未指定'
    calendar_bounds(start, end, course, events, item['interval_h'], item['count'])
    item.update(start_at=start, end_at=end, course=course)
    item.update(schedule_origin=origin, event_text=text, administration_events=events)
    validate_rows([item])
    return item


def validate_rows(rows, context=None):
    return inspect_inputs(rows, context)
