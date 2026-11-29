"""Import and inspect source records without admitting them as model parameters."""
import json
from pathlib import Path
from src.external.hmdb import metabolite_record
from src.external.drugbank import DigestReader, drug_record, xml_records
from src.infrastructure.persistence.metabolism_index import replace, search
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

