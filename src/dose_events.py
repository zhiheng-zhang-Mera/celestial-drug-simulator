"""Compatibility entry point for src.dose_events."""
import sys

from src.backend import dose_events as implementation

sys.modules[__name__] = implementation
