"""Compatibility entry point for src.sensitivity."""
import sys

from src.backend import sensitivity as implementation

sys.modules[__name__] = implementation
