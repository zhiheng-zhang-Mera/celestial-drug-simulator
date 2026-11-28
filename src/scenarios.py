"""Immutable local scenario inputs and comparison."""
import difflib
import json


def serialize(inputs):
    return json.dumps(inputs, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS scenarios (
        id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES scenarios(id),
        title TEXT NOT NULL, notes TEXT NOT NULL, inputs TEXT NOT NULL,
        created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")


def compare(left, right, left_title, right_title):
    lines = difflib.unified_diff(serialize(left).splitlines(), serialize(right).splitlines(),
                                 fromfile=left_title, tofile=right_title, lineterm='')
    return '\n'.join(lines) or '两份情景输入一致。'
