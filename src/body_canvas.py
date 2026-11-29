"""Compatibility entry point for src.body_canvas."""
import sys

from src.frontend.physiology import body_canvas as implementation

sys.modules[__name__] = implementation
