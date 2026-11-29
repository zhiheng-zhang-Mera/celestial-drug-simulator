"""Compatibility entry point for src.drug_library."""
import sys

from src.external import drug_library as implementation

sys.modules[__name__] = implementation
