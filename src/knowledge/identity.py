"""Entity descriptors, explicit cross-identifiers and original study identifiers."""
import re
from uuid import NAMESPACE_URL, uuid5


def descriptor(provider, accession, name, kind, detail):
    if kind == '研究断言':
        raw = detail['subject']
        namespace_id, entity_type = raw['id'], raw['type']
    else:
        namespace_id = provider + ':' + accession
        entity_type = {'DrugBank':'Drug','DrugCentral':'Drug','HMDB':'Metabolite','SMDB':'Metabolite',
                       'PubChem':'Chemical Compound','ChEBI':'Chemical Compound','UniProt':'Protein',
                       'SMPDB':'Pathway','Reactome':'Pathway','KEGG':'Pathway','Rhea':'Reaction',
                       'CTD':'Chemical Compound','ClinPGx':'Study'}.get(provider,'Unknown')
    return {'内部ID': str(uuid5(NAMESPACE_URL, entity_type + '/' + namespace_id)),
            '实体类型': entity_type, '名称': name, '来源实体': namespace_id,
            '身份状态': 'PROVISIONAL', '别名': detail.get('同义名') or [],
            '类型边界': '药品、化学结构与制剂保持独立；外部交叉标识需要复核。'}


def references(provider, accession, kind, detail):
    refs = {provider + ':' + accession}
    if kind == '代谢物身份':
        for db in ('PubChem','ChEBI','DrugBank'):
            value = detail.get(db)
            if value:
                value = str(value).removeprefix('CHEBI:') if db == 'ChEBI' else str(value)
                refs.add(db + ':' + value)
    if kind == '药物身份':
        for db,value in (detail.get('数据库标识') or {}).items():
            if db in ('PubChem Compound','ChEBI','Human Metabolome Database') and value:
                source = {'PubChem Compound':'PubChem','ChEBI':'ChEBI','Human Metabolome Database':'HMDB'}[db]
                refs.add(source + ':' + str(value).removeprefix('CHEBI:'))
    if provider == 'ChEBI':
        refs.add('ChEBI:' + accession.removeprefix('CHEBI:'))
    if provider == 'Manual Research':
        refs.add(detail['subject']['id'])
    return refs


def studies(detail):
    raw = detail.get('PubMed') or detail.get('PubMedIDs') or detail.get('PMIDs') or []
    if isinstance(raw,str):
        raw = re.split(r'[;|, ]+',raw)
    ids = {str(v) for v in raw if str(v).isdigit()}
    if not ids and isinstance(detail.get('文献'),list):
        ids.update(v for v in detail['文献'] if isinstance(v,str) and v.isdigit())
    return ids
