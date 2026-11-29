"""Compatibility entry point for src.observations."""
import sys

from src.backend import observations as implementation

sys.modules[__name__] = implementation
