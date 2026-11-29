"""Compatibility entry point for src.scenarios."""
import sys

from src.backend.scenarios import records as implementation

sys.modules[__name__] = implementation
