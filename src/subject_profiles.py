"""Compatibility entry point for src.subject_profiles."""
import sys

from src.frontend import subject_profiles as implementation

sys.modules[__name__] = implementation
