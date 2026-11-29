"""Compatibility entry point for src.exposure_v0_1."""
import sys

from src.backend import exposure_v0_1 as implementation

sys.modules[__name__] = implementation
