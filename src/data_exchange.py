"""Compatibility entry point for src.data_exchange."""
import sys

from src.frontend.reports import data_exchange as implementation

sys.modules[__name__] = implementation
