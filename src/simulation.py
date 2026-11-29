"""Compatibility entry point for src.simulation."""
import sys

from src.backend.simulation import engine as implementation

sys.modules[__name__] = implementation
