"""Typed, directional research assertions. Unspecified mechanism remains unspecified."""
def assertions(provider, accession, kind, partner, detail):
    subject = f'{provider}:{accession}'
    if provider == 'SMPDB' and '标准关系' in detail:
        yield from detail['标准关系']
    elif kind == '研究断言':
        yield detail['subject']['id'], detail['predicate'], detail['object']['id']
    elif kind == '化学物与基因' and partner:
        yield subject, 'associated_with', 'NCBIGene:' + partner
    elif kind == '编码基因' and partner:
        yield subject, 'encoded_by', 'Gene:' + partner
    elif kind == '生物转化':
        lhs, rhs = detail.get('底物标识'), detail.get('产物标识')
        if lhs and rhs:
            left, right = 'DrugBank:' + lhs, 'DrugBank:' + rhs
            yield left, 'converts_to', right
            reaction = f'Reaction:{accession}:{lhs}:{rhs}:' + str(detail.get('顺序') or '')
            yield left, 'participates_in', reaction
            yield reaction, 'produces', right
            for catalyst in detail.get('酶', []):
                if catalyst.get('UniProt'):
                    yield reaction, 'catalyzed_by', 'UniProt:' + catalyst['UniProt']
    elif kind == '药物相互作用' and partner:
        yield subject, 'reported_interaction', 'DrugBank:' + partner
    elif kind in ('药物与酶', '转运蛋白', '药物靶点') and partner:
        prefix = 'DrugBank-bioentity:' if partner.startswith('BE') else 'UniProt:'
        target = prefix + partner
        predicates = {'substrate': 'substrate_of', 'inhibitor': 'inhibits', 'inducer': 'induces',
                      'agonist': 'agonist_of', 'antagonist': 'antagonist_of'}
        actions = detail.get('作用') or []
        known = {predicates[a.lower()] for a in actions if a.lower() in predicates}
        for predicate in sorted(known or {'associated_with'}):
            yield subject, predicate, target
    elif kind == '通路成员' and partner:
        if detail.get('HMDB ID'):
            yield 'HMDB:' + detail['HMDB ID'], 'participates_in', subject
        elif detail.get('成员类型') == '蛋白质':
            yield 'UniProt:' + partner, 'participates_in', subject
    elif kind == '通路' and partner:
        yield subject, 'participates_in', 'SMPDB:' + partner
        for enzyme in detail.get('酶', []):
            yield 'UniProt:' + enzyme, 'participates_in', 'SMPDB:' + partner
        for drug in detail.get('药物', []):
            yield 'DrugBank:' + drug, 'participates_in', 'SMPDB:' + partner
    elif kind in ('参考浓度', '异常观察浓度') and detail.get('样本'):
        yield subject, 'measured_in', 'Biofluid:' + detail['样本']
    elif kind == '代谢物身份':
        for tissue in detail.get('组织', []):
            yield subject, 'located_in', 'Tissue:' + tissue
    elif kind == '代谢物关联蛋白' and partner:
        yield subject, 'associated_with', 'UniProt:' + partner
