"""Compatibility entry point for src.privacy."""
import sys

from src.frontend.settings import privacy as implementation

sys.modules[__name__] = implementation
