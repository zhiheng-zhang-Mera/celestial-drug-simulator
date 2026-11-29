"""Compatibility entry point for src.pharmacopoeia."""
import sys

from src.external import pharmacopoeia as implementation

sys.modules[__name__] = implementation
