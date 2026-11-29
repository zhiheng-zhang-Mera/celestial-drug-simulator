"""Compatibility entry point for src.context."""
import sys

from src.backend.physiology import context as implementation

sys.modules[__name__] = implementation
