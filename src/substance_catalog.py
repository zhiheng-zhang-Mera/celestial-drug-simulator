"""Compatibility entry point for src.substance_catalog."""
import sys

from src.frontend import substance_catalog as implementation

sys.modules[__name__] = implementation
