"""Identity and integrity contract for public pharmacogenomic evidence snapshots."""
from datetime import datetime, timezone
from hashlib import sha256
import json

URLS = {
    'diplotypes': 'https://api.cpicpgx.org/v1/diplotype?genesymbol=eq.CYP2D6&diplotype=in.(*1/*1,*1/*4,*4/*4)&select=genesymbol,diplotype,function1,function2,totalactivityscore,generesult',
    'pair': 'https://api.cpicpgx.org/v1/pair?genesymbol=eq.CYP2D6&drugid=eq.RxNorm:38400',
}

def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()

def validate_snapshot(snapshot):
    try:
        if not isinstance(snapshot, dict) or snapshot.get('schema') != 1: raise ValueError('无效快照版本。')
        timestamp = datetime.fromisoformat(snapshot['retrieved_at'])
        age = (datetime.now(timezone.utc) - timestamp).total_seconds()
        if not 0 <= age <= 30 * 86400: raise ValueError('来源快照过期或时间无效，请刷新。')
        for key, url in URLS.items():
            record = snapshot[key]
            if not isinstance(record, dict): raise ValueError('来源记录无效。')
            if record['status'] != 'FETCHED' or record['url'] != url or record['data_sha256'] != digest(record['data']):
                raise ValueError('来源失败或完整性校验失败。')
            rows = record['data']
            if not isinstance(rows, list) or not rows or any(not isinstance(row, dict) for row in rows):
                raise ValueError('来源行结构无效。')
        diplotypes = snapshot['diplotypes']['data']
        required = ('genesymbol', 'diplotype', 'function1', 'function2', 'totalactivityscore', 'generesult')
        if any(any(not isinstance(row.get(key), str) or not row[key] for key in required) for row in diplotypes):
            raise ValueError('双倍型来源字段缺失。')
        pair = snapshot['pair']['data']
        if len(pair) != 1 or pair[0]['genesymbol'] != 'CYP2D6' or pair[0]['drugid'] != 'RxNorm:38400' or pair[0]['removed'] is not False or pair[0]['usedforrecommendation'] is not True:
            raise ValueError('CPIC 基因药物机制关系不匹配。')
    except (KeyError, TypeError, OverflowError) as exc: raise ValueError('来源快照结构无效。') from exc
