"""Compatibility entry point for src.scenarios."""
import sys

from src.backend import scenarios as implementation

sys.modules[__name__] = implementation
