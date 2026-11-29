"""Compatibility entry point for src.source_scope."""
import sys

from src.backend import source_scope as implementation

sys.modules[__name__] = implementation
