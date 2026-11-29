"""Compatibility entry point for src.anatomy."""
import sys

from src.backend import anatomy as implementation

sys.modules[__name__] = implementation
