"""Compatibility entry point for src.conclusion_trace."""
import sys

from src.backend.reports import conclusion_trace as implementation

sys.modules[__name__] = implementation
