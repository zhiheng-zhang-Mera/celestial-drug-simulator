"""Compatibility entry point for src.sources."""
import sys

from src.external import sources as implementation

sys.modules[__name__] = implementation
