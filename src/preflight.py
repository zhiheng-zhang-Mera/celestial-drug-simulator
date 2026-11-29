"""Compatibility entry point for src.preflight."""
import sys

from src.backend.simulation import preflight as implementation

sys.modules[__name__] = implementation
