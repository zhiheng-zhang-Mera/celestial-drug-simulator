"""Compatibility entry point for src.context_dialog."""
import sys

from src.frontend.physiology import context_dialog as implementation

sys.modules[__name__] = implementation
