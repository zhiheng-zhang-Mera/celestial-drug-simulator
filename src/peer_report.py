"""Compatibility entry point for src.peer_report."""
import sys

from src.backend.reports import peer_report as implementation

sys.modules[__name__] = implementation
