"""Compatibility entry point for src.exposure."""
import sys

from src.backend.pharmacokinetics import exposure as implementation

sys.modules[__name__] = implementation
