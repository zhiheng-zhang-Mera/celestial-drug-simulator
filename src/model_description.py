"""Compatibility entry point for src.model_description."""
import sys

from src.backend.pharmacokinetics import model_description as implementation

sys.modules[__name__] = implementation
