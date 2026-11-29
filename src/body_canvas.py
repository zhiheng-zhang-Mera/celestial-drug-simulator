"""Compatibility entry point for src.body_canvas."""
import sys

from src.frontend import body_canvas as implementation

sys.modules[__name__] = implementation
