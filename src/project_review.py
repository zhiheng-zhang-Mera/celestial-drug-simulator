"""Compatibility entry point for src.project_review."""
import sys

from src.frontend.research import project_review as implementation

sys.modules[__name__] = implementation
