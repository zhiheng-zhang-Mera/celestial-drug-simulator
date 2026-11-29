"""Compatibility entry point for src.project_review."""
import sys

from src.frontend import project_review as implementation

sys.modules[__name__] = implementation
