"""Immutable local scenario inputs and comparison."""
from src.infrastructure.persistence.repositories import records as records_store
import difflib
import json


def serialize(inputs):
    return json.dumps(inputs, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)


def prepare(db):
    records_store.ensure_scenarios(db)


def compare(left, right, left_title, right_title):
    lines = difflib.unified_diff(serialize(left).splitlines(), serialize(right).splitlines(),
                                 fromfile=left_title, tofile=right_title, lineterm='')
    return '\n'.join(lines) or '两份情景输入一致。'
