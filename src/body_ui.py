"""Compatibility entry point for src.body_ui."""
import sys

from src.frontend.physiology import body_ui as implementation

sys.modules[__name__] = implementation
