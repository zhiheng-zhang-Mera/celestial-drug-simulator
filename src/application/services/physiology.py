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
