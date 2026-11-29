"""Compatibility entry point for src.hypotheses."""
import sys

from src.frontend import hypotheses as implementation

sys.modules[__name__] = implementation
