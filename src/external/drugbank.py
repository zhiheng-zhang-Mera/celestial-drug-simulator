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
               '活性成分记录': key, '药物类别': fields(node, 'categories/category/category'),
               '产品成分标签': fields(node, 'products/product/ingredients'),
               '结构': structures, '数据库标识': ids, '机制': node.findtext('mechanism-of-action')}
    yield key, name, '药物身份', '', details
    for interaction in node.findall('drug-interactions/drug-interaction'):
        other = interaction.findtext('drugbank-id')
        if other:
            yield key, name, '药物相互作用', other, {
                '对方名称': interaction.findtext('name'), '对方标识': other,
                '描述': interaction.findtext('description'), '类型': interaction.findtext('type'),
                '严重程度': interaction.findtext('severity'), '证据等级': interaction.findtext('evidence-level')}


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

