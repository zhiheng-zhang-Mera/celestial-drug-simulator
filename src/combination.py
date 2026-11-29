"""Compatibility entry point for src.combination."""
import sys

from src.backend import combination as implementation

sys.modules[__name__] = implementation
