"""Compatibility entry point for src.result_inspector."""
import sys

from src.frontend import result_inspector as implementation

sys.modules[__name__] = implementation
