"""Compatibility entry point for src.data_exchange."""
import sys

from src.frontend import data_exchange as implementation

sys.modules[__name__] = implementation
