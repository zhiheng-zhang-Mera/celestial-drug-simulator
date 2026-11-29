"""Compatibility entry point for src.substance_catalog."""
import sys

from src.frontend.substances import substance_catalog as implementation

sys.modules[__name__] = implementation
