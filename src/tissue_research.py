"""Compatibility entry point for src.tissue_research."""
import sys

from src.backend import tissue_research as implementation

sys.modules[__name__] = implementation
