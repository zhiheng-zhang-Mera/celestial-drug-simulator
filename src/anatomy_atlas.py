"""Compatibility entry point for src.anatomy_atlas."""
import sys

from src.backend import anatomy_atlas as implementation

sys.modules[__name__] = implementation
