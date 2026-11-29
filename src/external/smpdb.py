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


def biopax_rows(stream):
    """Read BioPAX Level 3 IDs, step membership, conversions and catalysis from one pathway file."""
    from xml.etree.ElementTree import iterparse
    rdf = '{http://www.w3.org/1999/02/22-rdf-syntax-ns#}'
    bp = '{http://www.biopax.org/release/biopax-level3.owl#}'
    import hashlib
    from pathlib import Path
    scope = hashlib.sha256(Path(stream.name).name.encode()).hexdigest()[:16]
    def local(value):
        return 'SMPDB-RDF:' + scope + ':' + value.removeprefix('#')
    for _, node in iterparse(stream, events=('end',)):
        identity = node.get(rdf+'ID') or node.get(rdf+'about')
        if not identity:
            continue
        name = node.findtext(bp+'displayName') or node.findtext(bp+'standardName') or identity
        kind = node.tag.removeprefix(bp)
        edges = []
        def refs(tag):
            return [local(child.get(rdf+'resource')) for child in node.findall(bp+tag) if child.get(rdf+'resource')]
        subject = local(identity)
        if kind in ('BiochemicalReaction','Transport','TransportWithBiochemicalReaction'):
            direction = node.findtext(bp+'conversionDirection')
            left, right = refs('left'), refs('right')
            if direction == 'RIGHT-TO-LEFT':
                left,right = right,left
            for member in left + right:
                edges.append((member,'participates_in',subject))
            if direction in ('LEFT-TO-RIGHT','RIGHT-TO-LEFT','REVERSIBLE'):
                for target in right:
                    edges.append((subject,'produces',target))
                for before in left:
                    for after in right:
                        edges.append((before,'converts_to',after))
                        if direction == 'REVERSIBLE':
                            edges.append((after,'converts_to',before))
            yield subject,name,'反应','',{'方向':direction,'左侧':refs('left'),'右侧':refs('right'),'标准关系':edges},''
        elif kind in ('Catalysis','Pathway','PathwayStep','BiochemicalPathwayStep'):
            if kind == 'Catalysis':
                edges.extend((reaction,'catalyzed_by',enzyme) for reaction in refs('controlled') for enzyme in refs('controller'))
            elif kind == 'Pathway':
                edges.extend((member,'participates_in',subject) for member in refs('pathwayComponent')+refs('pathwayOrder'))
            else:
                edges.extend((member,'participates_in',subject) for member in refs('stepProcess')+refs('stepConversion'))
                edges.extend((subject,'next_step',step) for step in refs('nextStep'))
            yield subject,name,'通路结构','',{'类型':kind,'标准关系':edges},''
        elif kind in ('SmallMolecule','Protein','Complex','PhysicalEntity'):
            edges.extend((subject,'located_in',location) for location in refs('cellularLocation'))
            yield subject,name,'通路实体','',{'类型':kind,'标准关系':edges,'实体引用':refs('entityReference')},''
        node.clear()
