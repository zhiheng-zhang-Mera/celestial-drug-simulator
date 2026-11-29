"""Compatibility entry point for src.time_course."""
import sys

from src.backend.pharmacokinetics import time_course as implementation

sys.modules[__name__] = implementation
