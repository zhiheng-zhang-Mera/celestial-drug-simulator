"""Compatibility entry point for src.literature."""
import sys

from src.frontend import literature as implementation

sys.modules[__name__] = implementation
