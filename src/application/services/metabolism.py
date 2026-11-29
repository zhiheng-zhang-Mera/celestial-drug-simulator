"""Import and inspect source records without admitting them as model parameters."""
import json
from pathlib import Path
from src.backend.simulation.engine import load_catalog
from hashlib import file_digest, sha256
from src.external.manual_research import research_rows
from src.external import reference_tables
from src.external.smdb import serum_record
from src.external.smpdb import biopax_rows, pathway_rows
from src.external.hmdb import metabolite_record
from src.external.drugbank import DigestReader, drug_record, xml_records
from src.infrastructure.persistence.metabolism_index import cross_sources, grant_for, record_review, review_history, activate, identity_links, neighbors, replace, search, versions
from src.knowledge.identity import descriptor, studies
from src.shared.substance_profiles import resolve_name

SOURCES = {'DrugBank': ('drugbank', 'drug', drug_record), 'HMDB': ('hmdb', 'metabolite', metabolite_record),
           'SMDB': ('hmdb', 'metabolite', serum_record), 'SMPDB': None}
TABLES = {'DrugCentral': (reference_tables.drugcentral, '*.tsv'), 'CTD': (reference_tables.ctd, '*.tsv'),
          'ClinPGx': (reference_tables.clinpgx, '*.tsv'), 'Manual Research': (research_rows, '*.jsonl'), 'SMPDB': (pathway_rows, '*.csv *.owl *.rdf *.xml'), 'PubChem': (reference_tables.pubchem, '*.json'),
          'UniProt': (reference_tables.uniprot, '*.tsv'), 'Rhea': (reference_tables.rhea, '*.tsv'),
          'Reactome': (reference_tables.reactome, '*.txt'), 'KEGG': (reference_tables.kegg, '*.txt'),
          'ChEBI': (reference_tables.chebi, '*.obo')}
SOURCES.update(dict.fromkeys(TABLES))
SOURCE_URL = {'DrugCentral': 'https://drugcentral.org/drugcard/', 'ClinPGx': 'https://www.clinpgx.org/clinicalAnnotation/',
              'CTD': 'https://ctdbase.org/detail.go?type=chem&acc=', 'DrugBank': 'https://go.drugbank.com/drugs/', 'HMDB': 'https://hmdb.ca/metabolites/',
              'SMDB': 'https://serummetabolome.ca/metabolites/', 'SMPDB': 'https://smpdb.ca/view/',
              'PubChem': 'https://pubchem.ncbi.nlm.nih.gov/compound/', 'UniProt': 'https://www.uniprot.org/uniprotkb/',
              'Reactome': 'https://reactome.org/content/detail/', 'KEGG': 'https://www.kegg.jp/entry/',
              'Rhea': 'https://www.rhea-db.org/rhea/', 'ChEBI': 'https://www.ebi.ac.uk/chebi/'}
KINDS = ('药物身份', '药物相互作用', '药物与酶', '药物靶点', '转运蛋白', '生物转化', '通路', '代谢物身份', '参考浓度', '异常观察浓度', '代谢物关联蛋白', '通路成员', '化学实体', '蛋白质', '通路实体','通路结构','编码基因', '反应', '研究断言', '药食交互', '化学物与基因', '药物基因组注释')


def table_rows(provider, path, stream):
    if provider == 'SMPDB' and path.suffix.lower() in ('.owl','.rdf','.xml'):
        # The official BioPAX archive contains many independent pathway documents.
        return biopax_rows(stream)
    return TABLES[provider][0](stream)


def import_xml(request):
    provider, filename, mode, basis = request
    if isinstance(filename, (tuple,list)):
        paths = sorted(map(Path, filename))
        if not paths or provider not in TABLES:
            raise ValueError('此来源不支持多文件快照。')
        if len(paths) == 1:
            return import_xml((provider, str(paths[0]), mode, basis))
        digest = sha256()
        def combined():
            for path in paths:
                with path.open('rb') as stream:
                    part = file_digest(stream, 'sha256')
                    digest.update(part.digest())
                    stream.seek(0)
                    for accession, name, kind, partner, data, version in table_rows(provider, path, stream):
                        yield accession, name, kind, partner, dict(data, 来源文件=path.name,
                                                                 来源文件哈希=part.hexdigest()), version
        return replace(provider, ' + '.join(p.name for p in paths), combined(), digest, mode, basis)
    path = Path(filename)
    with path.open('rb') as stream:
        if provider in TABLES:
            digest = file_digest(stream, 'sha256')
            stream.seek(0)
            return replace(provider, path.name, table_rows(provider, path, stream), digest, mode, basis)
        reader = DigestReader(stream)
        rows = xml_records(reader, *SOURCES[provider])
        return replace(provider, path.name, rows, reader.digest, mode, basis)


VIEWS = {'知识浏览': (), '通路与反应': ('通路','通路实体','通路结构','通路成员','反应','生物转化','研究断言'),
         '交互研究': ('药物相互作用','药物与酶','药物靶点','转运蛋白','药食交互','研究断言'),
         '代谢物参照': ('代谢物身份','参考浓度','异常观察浓度','代谢物关联蛋白'),
         '研究假设': ('研究断言',)}


def source_inventory():
    from src.knowledge.licensing import OFFICIAL, source_status
    active = {p: {'文件':f,'哈希':h,'导入时间':t,'许可登记':grant_for(p,h)} for p,h,f,t,current in versions() if current}
    return [source_status(name,active.get(name)) for name in OFFICIAL]


def find(query, kind='', offset=0, view='知识浏览'):
    rows = search(query, kind, offset, VIEWS[view], view == '研究假设')
    records = []
    for provider, accession, name, relation, partner, raw, version, filename, digest, imported in rows[:50]:
        details = json.loads(raw)
        records.append({'来源': provider, '标识': accession, '名称': name, '资料类别': relation,
                        '关联标识': partner, '资料': details,
                        '本地目录名称匹配': resolve_name(name) if provider == 'DrugBank' else None,
                        '来源版本': version or '文件未注明', '导入文件': filename,
                        '文件 SHA-256': digest, '导入时间': imported})
    return records, len(rows) > 50


def inspect_record(record, direction='双向', depth=2):
    provider, accession = record['来源'], record['标识']
    result = dict(record)
    result['授权登记'] = grant_for(provider, record['文件 SHA-256']) or '旧版快照未登记'
    result['复核历史'] = review_history(*review_identity(record))
    result['来源页面'] = SOURCE_URL[provider] + accession if provider in SOURCE_URL else record['资料'].get('citation')
    result[f'{direction}关系网络（深度 {depth}，最多80条）'] = neighbors(accession if provider == 'Manual Research' or accession.startswith('SMPDB-RDF:') else f'{provider}:{accession}', depth, direction=direction)
    details = record['资料']
    result['标准实体'] = descriptor(provider, accession, record['名称'], record['资料类别'], details)
    result['证据追踪'] = cross_sources(provider, accession, studies(details))
    if record['资料类别'] == '药物相互作用':
        catalog = load_catalog()
        sources = {source['id']: source for source in catalog['sources']}
        def local_id(name):
            match = resolve_name(name)
            if match:
                return match
            normalized = str(name or '').strip().casefold()
            return normalized if normalized in catalog['compounds'] else None
        pair = {local_id(record['名称']), local_id(details.get('对方名称'))}
        matches = [entry for entry in catalog['interactions'] if None not in pair and
                   {entry['perpetrator'], entry['victim']} == pair]
        result['本地标签药物对参照'] = [
            {'研究': entry, '来源': sources.get(entry['source_id']), '快照': catalog['snapshot_id']}
            for entry in matches]
        result['药物对核对范围'] = ('同一药物对的原研究，需对照方向、人群、途径及终点。'
                              if matches else '本地标签目录未找到可精确匹配的研究。')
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

def review_identity(record):
    raw = [record[k] for k in ('标识','资料类别','关联标识','资料')]
    key = sha256(json.dumps(raw, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return record['来源'], record['文件 SHA-256'], key


def review(record, state, reason, reviewer):
    record_review(*review_identity(record), state, reason, reviewer)

def joint_profile(record, time_h):
    from src.backend.pharmacokinetics.metabolite_profile import profile
    if record['来源'] != 'Manual Research' or record['资料类别'] != '研究断言':
        raise ValueError('请选择含完整研究参数的人工来源记录。')
    evidence = record['资料']
    conditions = evidence.get('conditions', {})
    history = review_history(*review_identity(record))
    if (not history or history[0][0] != 'VERIFIED' or evidence['evidence_type'] != 'clinical'
            or evidence['predicate'] != 'converts_to'):
        raise ValueError('定量入口要求已人工复核的人体研究转化记录。')
    for field in ('population','formulation','route','parameter_citations','model_validation','uncertainty'):
        if not conditions.get(field):
            raise ValueError(f'缺少原研究条件或验证信息：{field}')
    parameters = conditions.get('kinetics', {})
    if not isinstance(parameters, dict):
        raise ValueError('动力学参数须按字段记录。')
    if conditions['route'] != 'iv_bolus' or parameters.get('parent_id') != evidence['subject']['id']:
        raise ValueError('途径或母体身份不匹配。')
    products = parameters.get('metabolites', [])
    if not isinstance(products, list) or evidence['object']['id'] not in [p.get('id') for p in products if isinstance(p,dict)]:
        raise ValueError('参数与来源代谢物不匹配。')
    citations = conditions['parameter_citations']
    if not isinstance(citations,dict):
        raise ValueError('每个使用的参数必须登记文献位置。')
    required = ['initial_umol','parent_volume_l','parent_other_loss_h']
    required.extend(f"{p['id']}.{field}" for p in products if isinstance(p,dict) and 'id' in p
                    for field in ('formation_h','loss_h','volume_l'))
    if any(not isinstance(citations.get(key), str) or not citations[key].strip() for key in required):
        raise ValueError('母体或代谢物参数缺少逐项出处。')
    return dict(profile(parameters,time_h), 证据=evidence['citation'], 条件=conditions,
                快照=record['文件 SHA-256'], 复核=history[0])
