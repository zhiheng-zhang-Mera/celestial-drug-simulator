"""Compatibility entry point for src.subject_profiles."""
import sys

from src.frontend.physiology import subject_profiles as implementation

sys.modules[__name__] = implementation
