"""Compatibility entry point for src.hypotheses."""
import sys

from src.frontend.research import hypotheses as implementation

sys.modules[__name__] = implementation
