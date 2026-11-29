"""Read serum measurements from HMDB-family serum MetaboCard exports."""
from src.external.hmdb import metabolite_record


def serum_record(node):
    for accession, name, kind, partner, data in metabolite_record(node):
        if kind in ('参考浓度', '异常观察浓度') and str(data.get('样本')).strip().casefold() == 'serum':
            yield accession, name, kind, partner, dict(data, 资料家族='HMDB/SMDB')
