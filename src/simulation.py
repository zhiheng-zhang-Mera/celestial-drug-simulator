"""Compatibility entry point for src.simulation."""
import sys

from src.backend import simulation as implementation

sys.modules[__name__] = implementation
