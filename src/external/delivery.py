"""Common metadata for records returned by external source services."""
def describe(provider, record, *, cached=False, retrieved_at=None):
    status = record.get('status')
    error = record.get('error') or record.get('cache_error')
    return {
        'provider': provider,
        'status': status,
        'retrieved_at': record.get('retrieved_at') or retrieved_at,
        'url': record.get('url') or None,
        'cached': cached,
        'version': record.get('effective_time') or record.get('schema'),
        'sha256': record.get('response_sha256') or record.get('content_sha256') or record.get('data_sha256'),
        'error': error,
    }
