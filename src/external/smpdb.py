"""Read official SMPDB pathway, metabolite and protein CSV tables."""
import csv
import io


def pathway_rows(stream):
    reader = csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig', newline=''))
    if 'SMPDB ID' not in (reader.fieldnames or []):
        raise ValueError('SMPDB CSV 缺少 SMPDB ID 列。')
    for row in reader:
        pathway = row['SMPDB ID'].strip()
        if not pathway:
            raise ValueError('通路缺少 SMPDB 标识。')
        title = row.get('Pathway Name') or row.get('Name') or pathway
        metabolite = row.get('HMDB ID') or row.get('Metabolite ID')
        protein = row.get('Uniprot ID') or row.get('UniProt ID')
        partner = metabolite or protein or ''
        data = dict(row, 通路名称=title, 成员类型='代谢物' if metabolite else '蛋白质' if protein else '通路')
        yield pathway, title, '通路成员' if partner else '通路', partner, data, row.get('Version', '')
