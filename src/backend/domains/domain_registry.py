"""Discover optional declarative domain descriptions against the loaded evidence catalog."""
from src.infrastructure.filesystem.paths import INSTALL_ROOT
import json
from pathlib import Path

ROOT = INSTALL_ROOT / 'data' / 'domains'
LABELS = {
    'entities': '知识实体', 'evidence_ids': '依赖证据', 'question': '研究问题', 'shared_capabilities': '复用的通用功能', 'mechanisms': '机制',
    'required_context': '所需背景', 'endpoints': '研究终点', 'limits': '限制',
    'validation': '验证情况', 'overlap': '交叉领域',
}


def discover(catalog, root=ROOT):
    studies = {row['id']: row for row in catalog['interactions']}
    modules, issues = {}, []
    for path in sorted(root.glob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
            if not isinstance(data, dict):
                raise ValueError('领域描述须为对象')
            for key in ('id', 'name', 'question', 'validation'):
                if not isinstance(data[key], str) or not data[key].strip():
                    raise ValueError(f'{key} 需要非空文字')
            data.setdefault('entities', [])
            for key in ('entities', 'shared_capabilities', 'mechanisms', 'required_context', 'endpoints',
                        'limits', 'overlap', 'evidence_ids'):
                if not isinstance(data[key], list) or not all(isinstance(v, str) and v.strip() for v in data[key]):
                    raise ValueError(f'{key} 需要文字列表')
            for field in LABELS:
                if not data[field]:
                    issues.append(f'{path.name}：待补充{LABELS[field]}')
            if data['id'] in modules:
                raise ValueError('领域标识重复')
            data['available'] = [studies[k] for k in data['evidence_ids'] if k in studies]
            data['missing'] = [k for k in data['evidence_ids'] if k not in studies]
            modules[data['id']] = data
        except (ValueError, TypeError, KeyError, OSError) as exc:
            issues.append(f'{path.name}：{exc}')
    return list(modules.values()), issues
