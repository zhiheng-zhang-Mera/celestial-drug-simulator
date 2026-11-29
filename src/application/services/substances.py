"""Application-facing operations for substances."""
from src.external import pharmacopoeia
from src.external.delivery import describe
from src.external.drug_library import analyze_labels as lookup_labels, profile_for, resolve_name
from src.external.pharmacopoeia import load_entries, search, source_label, search_url
from src.infrastructure.persistence.repositories import substance_catalog as substance_catalog_store


def substance_catalog_ensure_sources(session):
    return session.write(substance_catalog_store.ensure_sources)


def substance_catalog_insert_source(session, parameters):
    return session.insert(substance_catalog_store.insert_source, parameters)


def substance_catalog_sources(session):
    return session.rows(substance_catalog_store.sources)


def refresh_mayo(query):
    record = pharmacopoeia.MayoClient().update(query)
    return dict(record, delivery=describe('Mayo', record))


def analyze_labels(items, online=True):
    result = lookup_labels(items, online=online)
    for record in result['records']:
        status = record.get('status')
        provider = 'openFDA' if status in ('online', 'cache') else ('local catalog' if status == 'seed' else None)
        record['delivery'] = describe(provider, record, cached=status == 'cache')
    return result
