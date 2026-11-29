"""Application-facing operations for research."""
from src.backend.evidence.source_scope import source_scopes
from src.infrastructure.persistence.repositories import hypotheses as hypotheses_store
from src.infrastructure.persistence.repositories import project_review as project_review_store
from src.infrastructure.persistence.repositories import research_briefs as research_briefs_store
from src.infrastructure.persistence.connection import connect
from src.infrastructure.persistence.repositories import knowledge_browser as knowledge_browser_store
from src.infrastructure.persistence.repositories import research_project as research_project_store
from src.infrastructure.persistence.repositories import source_scope as source_scope_store
