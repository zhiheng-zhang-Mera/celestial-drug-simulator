"""Adapters for identifier-bearing local exports. Preserve each original row."""
import csv
import io
import json


def pubchem(stream):
    table = json.load(stream).get('PropertyTable', {}).get('Properties', [])
    for record in table:
        accession = str(record['CID'])
        yield accession, record.get('Title') or record.get('IUPACName') or accession, '化学实体', '', record, ''


def uniprot(stream):
    reader = csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig'), delimiter='\t')
    if 'Entry' not in (reader.fieldnames or []):
        raise ValueError('需要含 Entry 列的 UniProt TSV 导出。')
    for row in reader:
        key = row['Entry']
        yield key, row.get('Protein names') or key, '蛋白质', '', row, ''
        for gene in (row.get('Gene Names (primary)') or '').split():
            yield key, row.get('Protein names') or key, '编码基因', gene, row, ''


def reactome(stream):
    for row in csv.reader(io.TextIOWrapper(stream, encoding='utf-8-sig'), delimiter='\t'):
        if len(row) == 3 and row[0].startswith('R-HSA-') and row[2] == 'Homo sapiens':
            yield row[0], row[1], '通路', '', {'物种': row[2]}, ''


def kegg(stream):
    for line in io.TextIOWrapper(stream, encoding='utf-8-sig'):
        key, sep, name = line.rstrip().partition('\t')
        if sep and key.removeprefix('path:').startswith('hsa'):
            yield key.removeprefix('path:'), name, '通路', '', {'原始ID': key}, ''


def chebi(stream):
    entry = {}
    def record():
        if entry.get('id', '').startswith('CHEBI:') and entry.get('name'):
            return (entry['id'], entry['name'], '化学实体', '', dict(entry), '')
    for line in io.TextIOWrapper(stream, encoding='utf-8-sig'):
        line = line.strip()
        if line.startswith('['):
            if record():
                yield record()
            entry = {}
        else:
            key, sep, value = line.partition(': ')
            if sep and key in ('id', 'name', 'formula', 'is_obsolete', 'def'):
                entry[key] = value
    if record():
        yield record()


def rhea(stream):
    reader = csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig'), delimiter='\t')
    if 'RHEA_ID' not in (reader.fieldnames or []):
        raise ValueError('需要含 RHEA_ID 的 Rhea TSV。')
    for row in reader:
        key = row['RHEA_ID']
        yield key, row.get('EQUATION') or key, '反应', row.get('MASTER_ID') or '', row, ''
