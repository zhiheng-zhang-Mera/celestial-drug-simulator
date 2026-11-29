"""Read-only substance identity and formulation profiles."""
from src.infrastructure.filesystem.paths import INSTALL_ROOT
from copy import deepcopy
import json
from pathlib import Path

ROOT = INSTALL_ROOT
_LIBRARY = json.loads((ROOT / 'data' / 'drugs' / 'drug_profiles.json').read_text(encoding='utf-8'))
_PROFILES = _LIBRARY['profiles']


def resolve_name(name):
    """Resolve only explicit exact aliases, never esters, combinations or substrings."""
    if not isinstance(name, str):
        return None
    normalized = name.strip().casefold()
    matches = [compound_id for compound_id, profile in _PROFILES.items()
               if normalized in {n.casefold() for n in [*profile['aliases'], profile['name'], compound_id]}]
    return matches[0] if len(matches) == 1 else None


def profile_for(compound_id, route='oral'):
    """Curated display defaults only; unknown identities return None."""
    if not isinstance(compound_id, str) or compound_id not in _PROFILES:
        return None
    result = deepcopy(_PROFILES[compound_id])
    result['compound_id'] = compound_id
    if route != result['route']:
        result.update(route=route, formulation='未建立此给药途径的剂型参数', half_life_h=None,
                      population='此给药途径资料不足', facts=[], source_url='', source_section='',
                      parameter_note='给药途径不匹配：此途径没有已整理的参数，不能沿用口服参数。')
    return result
