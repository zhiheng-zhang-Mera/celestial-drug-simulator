"""Compatibility entry point for src.navigation."""
import sys

from src.frontend import navigation as implementation

sys.modules[__name__] = implementation
