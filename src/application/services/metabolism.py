"""Import and inspect source records without admitting them as model parameters."""
import json
from pathlib import Path
from src.external.hmdb import metabolite_record
from src.external.drugbank import DigestReader, drug_record, xml_records
from src.infrastructure.persistence.metabolism_index import identity_links, replace, search
from src.shared.substance_profiles import resolve_name

SOURCES = {'DrugBank': ('drugbank', 'drug', drug_record), 'HMDB': ('hmdb', 'metabolite', metabolite_record)}
KINDS = ('药物身份', '药物相互作用', '药物与酶', '药物靶点', '转运蛋白', '生物转化', '通路', '代谢物身份', '参考浓度', '异常观察浓度', '代谢物关联蛋白')


def import_xml(request):
    provider, filename = request
    path = Path(filename)
    with path.open('rb') as stream:
        reader = DigestReader(stream)
        rows = xml_records(reader, *SOURCES[provider])
        return replace(provider, path.name, rows, reader.digest)


def find(query, kind='', offset=0):
    rows = search(query, kind, offset)
    records = []
    for provider, accession, name, relation, partner, raw, version, filename, digest, imported in rows[:50]:
        details = json.loads(raw)
        records.append({'来源': provider, '标识': accession, '名称': name, '资料类别': relation,
                        '关联标识': partner, '资料': details,
                        '本地目录名称匹配': resolve_name(name) if provider == 'DrugBank' else None,
                        '来源版本': version or '文件未注明', '导入文件': filename,
                        '文件 SHA-256': digest, '导入时间': imported})
    return records, len(rows) > 50


def inspect_record(record):
    provider, accession = record['来源'], record['标识']
    result = dict(record)
    result['来源页面'] = ('https://go.drugbank.com/drugs/' if provider == 'DrugBank'
                          else 'https://hmdb.ca/metabolites/') + accession
    details = record['资料']
    drug_id = accession if provider == 'DrugBank' else details.get('DrugBank')
    if provider == 'HMDB' and not drug_id:
        # Resolve a measurement through the identity record from the same HMDB card.
        from src.infrastructure.persistence.metabolism_index import drugbank_link
        drug_id = drugbank_link(accession)
    if not drug_id:
        result['交叉核验'] = '来源未提供 DrugBank 交叉标识。'
        return result
    cards = []
    keys = set()
    for source, key, name, raw, version, filename, digest in identity_links(drug_id):
        identity = json.loads(raw)
        structure = (identity.get('结构') or {}).get('InChIKey') or identity.get('InChIKey')
        if structure:
            keys.add(structure)
        cards.append({'数据库': source, '标识': key, '名称': name, 'InChIKey': structure,
                      '版本': version or None, '文件': filename, 'SHA-256': digest})
    both = len({card['数据库'] for card in cards}) > 1
    result['身份核验依据'] = cards
    result['交叉核验'] = ('结构标识冲突，需人工复核' if len(keys) > 1 else
                       '跨库标识关联，结构标识相同' if both and all(c['InChIKey'] for c in cards) else
                       '跨库标识关联，结构证据不完整' if both else '缺少另一数据库的对应身份记录')
    return result
