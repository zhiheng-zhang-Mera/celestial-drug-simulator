"""Compatibility entry point for src.report_archive."""
import sys

from src.frontend import report_archive as implementation

sys.modules[__name__] = implementation
