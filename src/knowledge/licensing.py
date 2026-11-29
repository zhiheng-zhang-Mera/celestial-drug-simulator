"""Provider references and conservative defaults for local-only research imports."""
OFFICIAL = {
    'DrugBank':'https://go.drugbank.com/releases/latest', 'HMDB':'https://hmdb.ca/downloads',
    'SMDB':'https://serummetabolome.ca/', 'SMPDB':'https://smpdb.ca/downloads',
    'PubChem':'https://pubchem.ncbi.nlm.nih.gov/docs/downloads', 'UniProt':'https://www.uniprot.org/help/license',
    'Reactome':'https://reactome.org/license', 'Rhea':'https://www.rhea-db.org/',
    'DrugCentral':'https://drugcentral.org/download', 'CTD':'https://ctdbase.org/downloads/',
    'ClinPGx':'https://www.clinpgx.org/downloads', 'KEGG':'https://www.kegg.jp/kegg/legal.html',
    'ChEBI':'https://www.ebi.ac.uk/chebi/downloads', 'FDA':'https://open.fda.gov/terms/',
    'CPIC':'https://cpicpgx.org/', 'Manual Research':None,
}


def source_status(name, active):
    status = '本地索引可用' if active else '未导入'
    if not active and name in ('CPIC','FDA'):
        status = '沿用已有公共来源适配器；仅按需查询'
    return {'来源':name, '实际状态':status, '依据':OFFICIAL[name],
            '本机快照':active, '下载与保存':'以具体资料许可为准', '随软件分发':'未准入',
            '商业使用、修改、公开展示及署名':'按具体资料许可核对，程序不推定授权'}
