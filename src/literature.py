"""Compatibility entry point for src.literature."""
import sys

from src.frontend.literature import notes as implementation

sys.modules[__name__] = implementation
