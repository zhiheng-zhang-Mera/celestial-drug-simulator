"""Compatibility entry point for src.sensitivity."""
import sys

from src.backend.sensitivity import analysis as implementation

sys.modules[__name__] = implementation
