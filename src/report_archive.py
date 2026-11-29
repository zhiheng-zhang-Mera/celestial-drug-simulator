"""Compatibility entry point for src.report_archive."""
import sys

from src.frontend.reports import report_archive as implementation

sys.modules[__name__] = implementation
