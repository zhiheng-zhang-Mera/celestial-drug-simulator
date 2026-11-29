"""Compatibility entry point for src.result_help."""
import sys

from src.frontend.results import result_help as implementation

sys.modules[__name__] = implementation
