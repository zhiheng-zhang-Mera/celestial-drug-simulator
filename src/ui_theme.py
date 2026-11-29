"""Compatibility entry point for src.ui_theme."""
import sys

from src.frontend import theme as implementation

sys.modules[__name__] = implementation
