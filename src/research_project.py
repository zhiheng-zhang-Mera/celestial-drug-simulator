"""Compatibility entry point for src.research_project."""
import sys

from src.frontend.research import research_project as implementation

sys.modules[__name__] = implementation
