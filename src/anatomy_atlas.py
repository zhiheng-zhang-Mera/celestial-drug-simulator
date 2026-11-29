"""Compatibility entry point for src.anatomy_atlas."""
import sys

from src.backend.anatomy import anatomy_atlas as implementation

sys.modules[__name__] = implementation
