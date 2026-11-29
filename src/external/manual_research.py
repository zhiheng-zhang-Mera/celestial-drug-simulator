"""Import explicitly attributed JSON Lines without reclassifying researcher hypotheses."""
import json
from src.knowledge.model import assertion


def research_rows(stream):
    for number, line in enumerate(stream, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            subject, target = assertion(record)
        except (TypeError, ValueError, KeyError) as exc:
            raise ValueError(f'研究记录第 {number} 行：{exc}') from exc
        yield subject['id'], subject['name'], '研究断言', target['id'], record, record['source_version']
