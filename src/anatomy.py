"""Compatibility entry point for src.anatomy."""
import sys

from src.backend.anatomy import regions as implementation

sys.modules[__name__] = implementation
