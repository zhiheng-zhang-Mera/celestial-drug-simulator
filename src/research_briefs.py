"""Compatibility entry point for src.research_briefs."""
import sys

from src.frontend.research import research_briefs as implementation

sys.modules[__name__] = implementation
