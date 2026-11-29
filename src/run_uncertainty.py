"""Compatibility entry point for src.run_uncertainty."""
import sys

from src.backend.uncertainty import run_uncertainty as implementation

sys.modules[__name__] = implementation
