"""Compatibility entry point for src.anatomy_mesh."""
import sys

from src.backend import anatomy_mesh as implementation

sys.modules[__name__] = implementation
