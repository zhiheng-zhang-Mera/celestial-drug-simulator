"""Application-facing operations for literature."""
from src.backend.evidence.source_scope import SCOPE_FIELDS
from src.infrastructure.persistence.repositories import notes as notes_store
from src.infrastructure.persistence.repositories import source_scope as source_scope_store


def notes_append_revision(session, parameters):
    return session.insert(notes_store.append_revision, parameters)


def notes_ensure_notes(session):
    return session.write(notes_store.ensure_notes)


def notes_ensure_revisions(session):
    return session.write(notes_store.ensure_revisions)


def notes_get_note(session, parameters):
    return session.one(notes_store.get_note, parameters)


def notes_insert_note(session, parameters):
    return session.insert(notes_store.insert_note, parameters)


def notes_latest_revision(session, parameters):
    return session.one(notes_store.latest_revision, parameters)


def notes_newest_notes(session, parameters):
    return session.rows(notes_store.newest_notes, parameters)


def notes_preserve_prior(session, parameters):
    return session.insert(notes_store.preserve_prior, parameters)


def notes_revisions(session, parameters):
    return session.rows(notes_store.revisions, parameters)


def notes_update_note(session, parameters):
    return session.write(notes_store.update_note, parameters)


def source_scope_ordered_notes(session, parameters):
    return session.rows(source_scope_store.ordered_notes, parameters)

from src.infrastructure.persistence.errors import StorageConflict


def save_note(db, brief_id, active, raw):
    with db:
        if active is None:
            identity = notes_insert_note(db, (brief_id, raw))
        else:
            prior = notes_get_note(db, (active, brief_id))
            if prior is None:
                raise StorageConflict('所选文献已不存在，请重新选择。')
            latest = notes_latest_revision(db, (active,))
            if latest != prior:
                notes_preserve_prior(db, (active, prior[0]))
            notes_update_note(db, (raw, active, brief_id))
            identity = active
        if active is None or raw != prior[0]:
            notes_append_revision(db, (identity, raw))
    return identity
