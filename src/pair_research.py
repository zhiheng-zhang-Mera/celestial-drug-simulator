"""Compatibility entry point for src.pair_research."""
import sys

from src.backend.interactions import pair_research as implementation

sys.modules[__name__] = implementation
