"""Source-independent entity and assertion contract for curated research records."""
TYPES = {'Drug','Active Ingredient','Chemical Compound','Formulation','Metabolite','Protein','Enzyme',
         'Transporter','Reaction','Pathway','Target','Tissue','Biofluid','Disease','Gene','Study',
         'Biological Process','Physiological Endpoint'}
PREDICATES = {'metabolized_by','produces','inhibits','induces','substrate_of','transported_by',
              'binds_to','agonist_of','antagonist_of','participates_in','catalyzed_by','located_in','measured_in','associated_with',
              'regulates','converts_to','encoded_by','expressed_in','reported_interaction',
              'modulates','has_endpoint','has_formulation','has_ingredient'}
EVIDENCE = {'clinical','regulatory_label','in_vitro','animal','database_annotation',
            'computational','research_hypothesis','unknown'}


def entity(value):
    if not isinstance(value, dict) or value.get('type') not in TYPES:
        raise ValueError('实体需要已定义的 type。')
    for field in ('id','name'):
        if not isinstance(value.get(field), str) or not value[field].strip():
            raise ValueError(f'实体缺少 {field}。')
    if ':' not in value['id'] or any(not part.strip() for part in value['id'].split(':',1)):
        raise ValueError('实体 ID 需要命名空间，例如 HMDB:HMDB0000122。')
    return value


def assertion(record):
    subject, target = entity(record['subject']), entity(record['object'])
    if record.get('predicate') not in PREDICATES or record.get('evidence_type') not in EVIDENCE:
        raise ValueError('关系或证据类型未识别。')
    for field in ('citation','source_version','source_record'):
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(f'证据缺少 {field}。')
    if not isinstance(record.get('conditions', {}), dict):
        raise ValueError('研究条件须按字段记录。')
    return subject, target
