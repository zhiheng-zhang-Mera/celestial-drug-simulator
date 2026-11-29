"""Compatibility entry point for src.sources."""
import sys

from src.external import source_registry as implementation

sys.modules[__name__] = implementation
