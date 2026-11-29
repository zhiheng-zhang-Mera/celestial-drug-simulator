"""Compatibility entry point for src.exposure_explorer."""
import sys

from src.frontend.results import exposure_explorer as implementation

sys.modules[__name__] = implementation
