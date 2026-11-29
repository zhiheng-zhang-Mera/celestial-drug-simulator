"""Application-facing operations for physiology."""
from src.backend.anatomy.anatomy_atlas import convex_hull, load_atlas, skin_groups
from src.backend.anatomy.anatomy_mesh import PARTS, SHELL, clamp_zoom, mesh, rotate
from src.backend.anatomy.regions import REGIONS, region_details
from src.backend.anatomy.web_anatomy import fallback_view, make_state, read_selection
from src.backend.physiology.context import normalize_context
from src.backend.physiology.observations import FIELDS, STATES, normalize_observations
from src.backend.populations.pgx import estimate
from src.infrastructure.persistence.repositories import subject_profiles as subject_profiles_store
from src.infrastructure.filesystem.paths import INSTALL_ROOT


def subject_profiles_delete_profile(session, parameters):
    return session.write(subject_profiles_store.delete_profile, parameters)


def subject_profiles_ensure_profiles(session):
    return session.write(subject_profiles_store.ensure_profiles)


def subject_profiles_insert_profile(session, parameters):
    return session.insert(subject_profiles_store.insert_profile, parameters)


def subject_profiles_profiles(session):
    return session.rows(subject_profiles_store.profiles)


def subject_profiles_update_profile(session, parameters):
    return session.write(subject_profiles_store.update_profile, parameters)


def estimate_with_snapshot(inputs):
    from src.external.source_registry import load_snapshot
    return estimate(inputs, load_snapshot())


def save_profile(session, identity, alias, raw, edited):
    if identity is None:
        return subject_profiles_insert_profile(session, (alias, raw, edited))
    subject_profiles_update_profile(session, (raw, edited, identity))
    return identity
