"""Compatibility entry point for src.dose_events."""
import sys

from src.backend.simulation import dose_events as implementation

sys.modules[__name__] = implementation
