"""Compatibility entry point for src.model_scope."""
import sys

from src.backend import model_scope as implementation

sys.modules[__name__] = implementation
