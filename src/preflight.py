"""Compatibility entry point for src.preflight."""
import sys

from src.backend import preflight as implementation

sys.modules[__name__] = implementation
