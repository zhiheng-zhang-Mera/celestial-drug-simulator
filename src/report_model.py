"""Compatibility entry point for src.report_model."""
import sys

from src.backend import report_model as implementation

sys.modules[__name__] = implementation
