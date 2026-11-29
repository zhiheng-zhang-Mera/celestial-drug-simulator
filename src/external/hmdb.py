"""Read HMDB metabolite cards, retaining specimen and study conditions."""
def values(node, path):
    return [e.text.strip() for e in node.findall(path) if e.text and e.text.strip()]


def metabolite_record(node):
    accession, name = node.findtext('accession'), node.findtext('name')
    if not accession or not name:
        raise ValueError('HMDB 代谢物条目缺少主标识或名称。')
    dbid = node.findtext('drugbank_id') or ''
    identity = {'DrugBank': dbid, 'InChIKey': node.findtext('inchikey'),
                '化学式': node.findtext('chemical_formula'), '平均分子量': node.findtext('average_molecular_weight'),
                'InChI': node.findtext('inchi'), 'ChEBI': node.findtext('chebi_id'),
                'PubChem': node.findtext('pubchem_compound_id'), '同义名': values(node, 'synonyms/synonym'), 'SMILES': node.findtext('smiles'),
                '组织': values(node, 'biological_properties/tissue_locations/tissue'),
                '样本': values(node, 'biological_properties/biospecimen_locations/biospecimen'),
                '细胞位置': values(node, 'biological_properties/cellular_locations/cellular'),
                '本体术语': values(node, 'ontology//term')}
    origins = {'endogenous':'Endogenous','drug metabolite':'Drug-derived','food':'Dietary',
               'microbial metabolite':'Microbiome-derived','environmental pollutant':'Environmental'}
    identity['来源分类'] = sorted({origins[term.strip().lower()] for term in identity['本体术语']
                                  if term.strip().lower() in origins}) or ['Unclassified']
    yield accession, name, '代谢物身份', dbid, identity
    for series, kind in [('normal_concentrations', '参考浓度'), ('abnormal_concentrations', '异常观察浓度')]:
        for obs in node.findall(series + '/concentration'):
            yield accession, name, kind, '', {
                '样本': obs.findtext('biospecimen'), '原始浓度': obs.findtext('concentration_value'),
                '单位': obs.findtext('concentration_units'), '年龄': obs.findtext('subject_age'),
                '性别': obs.findtext('subject_sex'), '状态': obs.findtext('subject_condition'),
                '检测方法': obs.findtext('method'), '样本量': obs.findtext('sample_size'),
                '空腹状态': obs.findtext('fasting_status'), '测量时间': obs.findtext('measurement_time'),
                '备注': obs.findtext('comment'), '文献': values(obs, 'references/reference/reference_text'),
                'PubMed': values(obs, 'references/reference/pubmed_id')}
    for pathway in node.findall('biological_properties/pathways/pathway'):
        yield accession, name, '通路', pathway.findtext('smpdb_id') or '', {
            '名称': pathway.findtext('name'), 'SMPDB': pathway.findtext('smpdb_id'),
            'KEGG': pathway.findtext('kegg_map_id'), '代谢物组织记录': identity['组织']}
    for protein in node.findall('protein_associations/protein'):
        yield accession, name, '代谢物关联蛋白', protein.findtext('uniprot_id') or '', {
            '名称': protein.findtext('name'), '基因': protein.findtext('gene_name'),
            '角色': protein.findtext('protein_type'), 'HMDB 蛋白标识': protein.findtext('protein_accession')}
