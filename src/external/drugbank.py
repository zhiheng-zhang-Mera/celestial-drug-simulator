"""Read identity and interaction evidence from a local DrugBank XML export."""
from hashlib import sha256
from xml.etree import ElementTree as ET


def fields(node, path):
    return [item.text.strip() for item in node.findall(path) if item.text and item.text.strip()]


def drug_record(node):
    key = next((e.text for e in node.findall('drugbank-id') if e.get('primary') == 'true'), None)
    name = node.findtext('name')
    if not key or not name:
        raise ValueError('DrugBank 药物条目缺少主标识或名称。')
    brands = sorted(set(fields(node, 'products/product/name') + fields(node, 'international-brands/international-brand/name')))
    ids = {x.findtext('resource'): x.findtext('identifier') for x in node.findall('external-identifiers/external-identifier')}
    structures = {x.findtext('kind'): x.findtext('value') for x in node.findall('calculated-properties/property')
                  if x.findtext('kind') in ('InChI', 'InChIKey', 'SMILES')}
    details = {'通用名': name, '商品名': brands, '同义名': fields(node, 'synonyms/synonym'),
               '药物实体标识': key, '药物类别': fields(node, 'categories/category/category'),
               '产品制剂': [{'名称': product.findtext('name'), '剂型': product.findtext('dosage-form'),
                         '规格': product.findtext('strength'), '途径': product.findtext('route')}
                        for product in node.findall('products/product')],
               '药物状态': fields(node,'groups/group'), '代谢说明': node.findtext('metabolism'),
               '蛋白结合': node.findtext('protein-binding'), '排泄途径': node.findtext('route-of-elimination'),
               '结构': structures, '数据库标识': ids, '机制': node.findtext('mechanism-of-action')}
    yield key, name, '药物身份', '', details
    for observation in fields(node, 'food-interactions/food-interaction'):
        yield key, name, '药食交互', '', {'来源描述': observation}
    for interaction in node.findall('drug-interactions/drug-interaction'):
        other = interaction.findtext('drugbank-id')
        if other:
            yield key, name, '药物相互作用', other, {
                '对方名称': interaction.findtext('name'), '对方标识': other,
                '描述': interaction.findtext('description'), '类型': interaction.findtext('type'),
                '严重程度': interaction.findtext('severity'), '证据等级': interaction.findtext('evidence-level')}

    for section, tag, kind in (('enzymes', 'enzyme', '药物与酶'), ('targets', 'target', '药物靶点'),
                               ('transporters', 'transporter', '转运蛋白')):
        for entity in node.findall(f'{section}/{tag}'):
            protein = entity.find('polypeptide')
            accession = protein.get('id') if protein is not None else None
            yield key, name, kind, accession or entity.findtext('id') or '', {
                '名称': entity.findtext('name'), '物种': entity.findtext('organism'),
                '作用': fields(entity, 'actions/action'), '已知药理作用': entity.findtext('known-action'),
                '文献': fields(entity, 'references/articles/article/pubmed-id')}
    for reaction in node.findall('reactions/reaction'):
        substrate = reaction.find('left-element')
        product = reaction.find('right-element')
        if substrate is None or product is None:
            continue
        yield key, name, '生物转化', product.findtext('drugbank-id') or '', {
            '底物': substrate.findtext('name'), '底物标识': substrate.findtext('drugbank-id'),
            '产物': product.findtext('name'), '产物标识': product.findtext('drugbank-id'),
            '酶': [dict(名称=e.findtext('name'), UniProt=e.findtext('uniprot-id') or e.findtext('uniprot_id'))
                  for e in reaction.findall('enzymes/enzyme')], '顺序': reaction.findtext('sequence')}
    for pathway in node.findall('pathways/pathway'):
        yield key, name, '通路', pathway.findtext('smpdb-id') or '', {
            '名称': pathway.findtext('name'), '类别': pathway.findtext('category'),
            '药物': fields(pathway, 'drugs/drug/drugbank-id'), '酶': fields(pathway, 'enzymes/uniprot-id')}


class DigestReader:
    def __init__(self, stream):
        self.stream = stream
        self.digest = sha256()

    def read(self, size):
        data = self.stream.read(size)
        self.digest.update(data)
        return data


def xml_records(stream, root_name, item_name, convert):
    stack = []
    version = ''
    for event, node in ET.iterparse(stream, events=('start', 'end')):
        if event == 'start':
            node.tag = node.tag.rsplit('}', 1)[-1]
            if not stack:
                if node.tag not in (root_name, item_name):
                    raise ValueError('XML 根元素与所选数据库不匹配。')
                version = node.get('version', '')
            stack.append(node)
        else:
            if node.tag == item_name and (len(stack) == 1 or len(stack) == 2 and stack[0].tag == root_name):
                for row in convert(node):
                    yield (*row, version or node.findtext('version') or '')
                if len(stack) == 2:
                    stack[0].remove(node)
            stack.pop()
